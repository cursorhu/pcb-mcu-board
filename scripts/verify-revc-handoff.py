import hashlib
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path


baseline_path, schematic_path, erc_path, state_path, connectivity_path, model_path, directory = map(Path, sys.argv[1:])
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
require(baseline == current and len(current) == 100, 'Schematic inventory, linkage, or pin net differs')
erc, state, connectivity, model = map(native, [erc_path, state_path, connectivity_path, model_path])
require(erc['passed'] and not erc['violations'], 'Native ERC is not clean')
require(state['drc']['state'] == 'passed' and state['drc']['totalCount'] == 0 and not state['drc']['failedItems'],
        'Native DRC is not clean')
require(not connectivity['ratlines'], 'Native PCB has unrouted connections')
pins = Counter((pad['reference'], pad['pin'], pad['net'] or '') for pad in connectivity['pins'])
require(sum(pins.values()) == 462, 'Unexpected PCB pad count')
require(all(current.get(ref, ({}, {}))[1].get(number, '') == net for ref, number, net in pins), 'PCB pad assignment differs')
require(all((ref, number, net) in pins for ref, (_, by_pin) in current.items() for number, net in by_pin.items() if net),
        'Connected schematic pin is missing on PCB')
parts = {part['des']: part for part in model['comps']}
require(all(parts.get(ref, {}).get('fp') == data[0]['Footprint'] for ref, data in current.items()), 'PCB footprint differs')
audit_path = directory / 'MCU_RevC_REVIEW_ONLY_Audit.json'
require(read(audit_path)['programmaticChecksPassed'], 'Manufacturing audit failed')
with zipfile.ZipFile(directory / 'MCU_RevC_Schematics.zip') as drawings:
    require(len(drawings.namelist()) == 6 and drawings.testzip() is None, 'Schematic preview archive is invalid')
manifest_path = directory / 'MCU_RevC_Manifest.json'
archive_path = directory / 'MCU_RevC_58x46_Review.zip'
artifacts = [directory / f'MCU_RevC_REVIEW_ONLY_{suffix}' for suffix in ('CAM.zip', 'BOM_UTF8.csv', 'CPL_UTF8.csv')]
artifacts += [directory / 'MCU_RevC_Schematics.zip', directory / 'MCU_RevC_Silkscreen.svg', audit_path]
board = read(Path('design/board-geometry.json'))
manifest = {
    'revision': 'RevC', 'status': 'REVIEW_ONLY', 'fabricationReleased': False,
    'boardMm': [board['width'], board['height']], 'components': len(parts), 'pcbPads': sum(pins.values()),
    'schematicPinNetChanges': 0, 'erc': 0, 'drc': 0, 'ratlines': 0, 'viaCount': len(state['vias']),
    'canHeader': current['J5'][0], 'linHeader': current['J7'][0],
    'nativeSha256': {str(file.relative_to(project)): sha(file) for file in sorted(project.glob('*.eprj3')) +
                     sorted(project.glob('sch/*/*.esch2')) + sorted(project.glob('pcb/*.epcb2'))},
    'artifacts': {file.name: sha(file) for file in artifacts},
}
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as archive:
    for file in [manifest_path, *artifacts]:
        archive.write(file, file.name)
with zipfile.ZipFile(archive_path) as archive:
    require(archive.testzip() is None, 'Review archive CRC check failed')
print(json.dumps(dict(archive=str(archive_path), sha256=sha(archive_path), erc=0, drc=0, ratlines=0)))
