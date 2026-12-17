import argparse
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path


parser = argparse.ArgumentParser()
for key in ('baseline_path', 'schematic_path', 'erc_path', 'state_path', 'connectivity_path', 'model_path', 'directory'):
    parser.add_argument(key, type=Path)
parser.add_argument('--controls', action='store_true', help='Permit only the RevC USER button deletion and U1.69 NC change')
parser.add_argument('--headers', type=Path, help='Verify the enumerated RevC replacement and connector pin migration')
parser.add_argument('--bus-debug', type=Path, help='Verify the final CAN and LIN logic probes')
parser.add_argument('--module-alignment', action='store_true', help='Include the native placement and routing delta audit')
parser.add_argument('--substitution', type=Path, help='Permit one audited part and supplier code replacement without pin or footprint changes')
args = parser.parse_args()
baseline_path, schematic_path, erc_path, state_path, connectivity_path, model_path, directory = (
    args.baseline_path, args.schematic_path, args.erc_path, args.state_path, args.connectivity_path, args.model_path, args.directory)
project = Path('output/easyeda-pro/mcu-peripheral-test-board')


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, reason):
    if not condition:
        raise SystemExit(reason)


def schematic(path):
    keys = ('Unique ID', 'Manufacturer Part', 'Supplier Part', 'Footprint')
    return {part['props']['Designator']: ({key: part['props'][key] for key in keys},
            {number: pin['net'] or '' for number, pin in part['pinInfoMap'].items()})
            for part in read(path)['components'].values()}


def native(path):
    reply = read(path)
    require(reply.get('ok'), f'Native invocation failed: {path}')
    return reply['value']


baseline, current = schematic(baseline_path), schematic(schematic_path)
require(len(baseline) == (98 if args.headers and not args.controls else 100), 'Unexpected baseline schematic inventory')
if args.controls:
    require(baseline['U1'][1]['69'] == 'USER_BTN' and baseline['SW3'][1] ==
            {'1':'USER_BTN', '2':'USER_BTN', '3':'GND', '4':'GND'} and baseline['R8'][1] ==
            {'1':'+3V3', '2':'USER_BTN'}, 'Unexpected original USER button circuit')
    del baseline['SW3'], baseline['R8']
    baseline['U1'][1]['69'] = ''
if args.headers:
    header_spec = read(args.headers)
    require(set(header_spec['addedPins']) == {'J11', 'J12'} and 'J13' in baseline and 'J13' not in current,
            'Unexpected header inventory')
    del baseline['J13']
    for ref, new_pins in header_spec['addedPins'].items():
        props, old_pins = baseline[ref]
        actual = current[ref][0]
        require(actual['Footprint'] != props['Footprint'] and actual['Footprint'] == current['J11'][0]['Footprint'],
                'Expected two identical replacement footprints')
        baseline[ref] = (dict(props, **{'Manufacturer Part':header_spec['mpn'], 'Supplier Part':header_spec['part'],
                                        'Footprint':actual['Footprint']}),
                         {**{str(int(number)+header_spec['retainedPinOffset']):net for number,net in old_pins.items()}, **new_pins})
if args.bus_debug:
    debug_spec = read(args.bus_debug)
    for ref, header in debug_spec['headers'].items():
        require(ref not in baseline and ref in current, f'Missing added probe {ref}')
        props, pins = current[ref]
        require(props['Manufacturer Part'] == debug_spec['mpn'] and props['Supplier Part'] == debug_spec['lcsc'] and
                pins == header['pins'], f'{ref} uses the wrong part or pinout')
        baseline[ref] = current[ref]
if args.substitution:
    replacement = read(args.substitution)
    ref = replacement['reference']
    props, by_pin = baseline[ref]
    require(props['Unique ID'] == replacement['uniqueId'] and props['Manufacturer Part'] == replacement['before']['mpn'] and
            props['Supplier Part'] == replacement['before']['lcsc'] and
            props['Footprint'] == replacement['projectFootprint'] and by_pin == replacement['pins'],
            f'Unexpected starting part, footprint, or pinout for {ref}')
    props.update({'Manufacturer Part': replacement['after']['mpn'], 'Supplier Part': replacement['after']['lcsc']})
require(baseline == current, 'Schematic inventory, linkage, or pin net differs')
erc, state, connectivity, model = map(native, [erc_path, state_path, connectivity_path, model_path])
require(erc['passed'] and not erc['violations'], 'Native ERC is not clean')
require(state['drc']['state'] == 'passed' and state['drc']['totalCount'] == 0 and not state['drc']['failedItems'],
        'Native DRC is not clean')
require(not connectivity['ratlines'], 'Native PCB has unrouted connections')
pins = Counter((pad['reference'], pad['pin'], pad['net'] or '') for pad in connectivity['pins'])
require(sum(pins.values()) == (460 if args.headers else 456 if args.controls else 462) + (6 if args.bus_debug else 0), 'Unexpected PCB pad count')
require(all(current.get(ref, ({}, {}))[1].get(number, '') == net for ref, number, net in pins), 'PCB pad assignment differs')
require(all((ref, number, net) in pins for ref, (_, by_pin) in current.items() for number, net in by_pin.items() if net),
        'Connected schematic pin is missing on PCB')
parts = {part['des']: part for part in model['comps']}
require(all(parts.get(ref, {}).get('fp') == data[0]['Footprint'] for ref, data in current.items()), 'PCB footprint differs')
require(parts.keys() == current.keys(), 'PCB component inventory differs from schematic')
audit_path = directory / 'MCU_RevC_REVIEW_ONLY_Audit.json'
require(read(audit_path)['programmaticChecksPassed'], 'Manufacturing audit failed')
with zipfile.ZipFile(directory / 'MCU_RevC_Schematics.zip') as drawings:
    require(len(drawings.namelist()) == 6 and drawings.testzip() is None, 'Schematic preview archive is invalid')
manifest_path = directory / 'MCU_RevC_Manifest.json'
archive_path = directory / 'MCU_RevC_58x46_Review.zip'
artifacts = [directory / f'MCU_RevC_REVIEW_ONLY_{suffix}' for suffix in ('CAM.zip', 'BOM_UTF8.csv', 'CPL_UTF8.csv')]
artifacts += [directory / 'MCU_RevC_Schematics.zip', directory / 'MCU_RevC_Silkscreen.svg', audit_path]
if args.substitution:
    substitution_audit = directory / 'MCU_RevC_BOM_Substitution.json'
    qualification = read(substitution_audit)
    require(qualification['passed'] and qualification['substitution'] == replacement and
            qualification['sourceBoardSha256'] == sha(project / 'pcb/MCU Peripheral Board RevA.epcb2') and
            all(sha(directory / file) == digest for file, digest in qualification['artifacts'].items()),
            'BOM substitution audit failed or is stale')
    artifacts.append(substitution_audit)
gpio_audit = directory / 'MCU_RevC_GPIO_Routing.json'
if gpio_audit.exists():
    gpio = read(gpio_audit)
    require(gpio['nativeChecksPassed'] and gpio['sourceBoardSha256'] == read(audit_path)['nativeBoardSha256'] and
            gpio['sourceBoardSha256'] == sha(project / 'pcb/MCU Peripheral Board RevA.epcb2'), 'GPIO routing audit failed or is stale')
    artifacts.append(gpio_audit)
if args.controls and not args.headers:
    controls_audit = directory / 'MCU_RevC_Control_Routing.json'
    controls = read(controls_audit)
    require(controls['nativeChecksPassed'] and controls['sourceBoardSha256'] == sha(project / 'pcb/MCU Peripheral Board RevA.epcb2'),
            'Control routing audit failed or is stale')
    artifacts.append(controls_audit)
if args.headers:
    header_audit = directory / 'MCU_RevC_Header_Routing.json'
    header_checks = read(header_audit)
    require(header_checks['nativeChecksPassed'] and header_checks['sourceBoardSha256'] == sha(project / 'pcb/MCU Peripheral Board RevA.epcb2'),
            'Header routing audit failed or is stale')
    artifacts.extend([header_audit, directory / 'MCU_RevC_J11_J12_Pinout.csv'])
if args.bus_debug:
    debug_audit = directory / 'MCU_RevC_CAN_LIN_Debug_Audit.json'
    checks = read(debug_audit)
    require(checks['nativeChecksPassed'] and checks['sourceBoardSha256'] == sha(project / 'pcb/MCU Peripheral Board RevA.epcb2'),
            'CAN/LIN debug audit failed or is stale')
    artifacts.extend([debug_audit, directory / 'MCU_RevC_CAN_LIN_Debug_Pinout.csv'])
if args.module_alignment:
    alignment_audit = directory / 'MCU_RevC_Module_Alignment.json'
    checks = read(alignment_audit)
    require(checks['nativeChecksPassed'] and checks['sourceBoardSha256'] == sha(project / 'pcb/MCU Peripheral Board RevA.epcb2'),
            'Module alignment audit failed or is stale')
    artifacts.append(alignment_audit)
board = read(Path('design/board-geometry.json'))
manifest = {
    'revision': 'RevC', 'status': 'REVIEW_ONLY', 'fabricationReleased': False,
    'boardMm': [board['width'], board['height']], 'components': len(parts), 'pcbPads': sum(pins.values()),
    'schematicPinNetChanges': int(args.controls), 'erc': 0, 'drc': 0, 'ratlines': 0, 'viaCount': len(state['vias']),
    'canHeader': current['J5'][0], 'linHeader': current['J7'][0],
    'nativeSha256': {str(file.relative_to(project)): sha(file) for file in sorted(project.glob('*.eprj3')) +
                     sorted(project.glob('sch/*/*.esch2')) + sorted(project.glob('pcb/*.epcb2'))},
    'artifacts': {file.name: sha(file) for file in artifacts},
}
if args.controls:
    manifest['removedComponents'] = ['R8', 'SW3']
    manifest['newNoConnectPins'] = ['U1.69']
if args.headers:
    manifest['removedComponents'] = [*manifest.get('removedComponents', []), 'J13']
    manifest['expansionHeaders'] = header_spec
    manifest['schematicPinNetChanges'] = 'J11/J12 mapping and J13 merge as listed, all other pins unchanged from the dual-button baseline'
if args.bus_debug:
    manifest['busDebugHeaders'] = debug_spec
if args.substitution:
    manifest['bomSubstitution'] = replacement
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as archive:
    for file in [manifest_path, *artifacts]:
        archive.write(file, file.name)
with zipfile.ZipFile(archive_path) as archive:
    require(archive.testzip() is None, 'Review archive CRC check failed')
print(json.dumps(dict(archive=str(archive_path), sha256=sha(archive_path), erc=0, drc=0, ratlines=0)))
