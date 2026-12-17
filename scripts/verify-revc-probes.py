import argparse
import csv
import hashlib
import importlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from revc_floorplan_geometry import LineString, MIL
from shapely.ops import unary_union


def read(path):
    return json.loads(path.read_text())


def native(path):
    result = read(path)
    if not result.get('ok'):
        raise SystemExit(f'Native invocation failed: {path}')
    return result['value']


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def track(line):
    return LineString([(line[f'x{end}'] * MIL, line[f'y{end}'] * MIL) for end in (1, 2)])


def wire_groups(lines):
    groups = defaultdict(list)
    for line in lines:
        groups[line['net'], line['layer'], round(line['width'], 3)].append(track(line))
    return {key: unary_union(value) for key, value in groups.items()}


parser = argparse.ArgumentParser()
for name in ('baseline', 'planned', 'current', 'directory'):
    parser.add_argument(name, type=Path)
parser.add_argument('--balanced-state', type=Path)
parser.add_argument('--front-service', action='store_true')
parser.add_argument('--module-alignment-model', type=Path)
parser.add_argument('--substitution', type=Path)
args = parser.parse_args()
if args.front_service and not args.balanced_state:
    parser.error('--front-service requires the verified routed state')
if args.module_alignment_model and not args.front_service:
    parser.error('--module-alignment-model requires --front-service')
route_path = importlib.import_module('audit-revc-gpio-paths').route_path
spec = read(Path('design/revc-bus-debug.json'))
baseline, planned, current = (native(path / filename) for path, filename in (
    (args.baseline, 'final-native-state.json'), (args.planned, 'planned-state.json'),
    (args.current, 'final-native-state.json')))
if args.balanced_state:
    planned = native(args.balanced_state)
groups_before, groups_after = [wire_groups(state['lines']) for state in (planned, current)]
require(groups_before.keys() == groups_after.keys() and all(
    geometry.difference(groups_after[key].buffer(.003)).is_empty and
    groups_after[key].difference(geometry.buffer(.003)).is_empty for key, geometry in groups_before.items()),
    'Copper geometry changed outside verified plan')
key_via = lambda via: (via['net'], round(via['x'] * MIL, 3), round(via['y'] * MIL, 3), via['diameter'], via['drill'])
require(Counter(map(key_via, planned['vias'])) == Counter(map(key_via, current['vias'])), 'Via geometry changed outside plan')
for key in ('pours', 'stackup', 'regions', 'rules', 'netRules'):
    require(baseline[key] == current[key], f'Unrelated PCB {key} changed')
old_parts, parts = ({part['des']: part for part in native(path / 'final-native-model.json')['comps']}
                    for path in (args.baseline, args.current))
if args.substitution:
    reference = read(args.substitution)['reference']
    for inventory in (old_parts, parts):
        inventory[reference].pop('id')
modified = {'JP1','SW2','R32','R36'} if args.balanced_state else set()
if args.front_service:
    modified.update({'J1','SW1'})
if args.module_alignment_model:
    modified.update({'C8', 'C9', 'C13', 'R29'})
require(parts.keys() - old_parts.keys() == spec['headers'].keys() and
        all(parts.get(ref) == part for ref, part in old_parts.items() if ref not in modified), 'Original placement or PCB pad changed')
planned_parts = {part['des']:part for part in native(args.module_alignment_model or args.planned / 'model.json')['comps']}
paths, pinout = {}, []
for ref, header in spec['headers'].items():
    part, expected = parts[ref], planned_parts[ref]
    require(part['layer'] == expected['layer'] == 1 and part['rot'] == expected['rot'], f'Wrong {ref} side or angle')
    pins = {pin['n']: pin for pin in part['pins']}
    require({number:pin['net'] for number, pin in pins.items()} == header['pins'], f'Wrong {ref} pinout')
    for plan_pin in expected['pins']:
        pin = pins[plan_pin['n']]
        require(pin['layer'] == plan_pin['layer'] == 12 and math.dist((pin['x'], pin['y']),
                (plan_pin['x'], plan_pin['y'])) * MIL < .004, f'Wrong {ref}.{pin["n"]} location')
        pinout.append([ref, pin['n'], pin['net'], spec['logicVoltageV'] if pin['n'] != '2' else 0,
                       round(pin['x'] * MIL, 2), round(pin['y'] * MIL, 2)])
    for net, endpoints in header['logicEndpoints'].items():
        destinations = {f'{item["des"]}.{pin["n"]}':pin for item in parts.values() for pin in item['pins'] if pin['net'] == net}
        probe = next(name for name in destinations if name.startswith(ref + '.'))
        native_tracks = [line for line in current['lines'] if line['net'] == net]
        tracks = [(*track(line).coords, line['layer'], line['width'] * MIL / 2) for line in native_tracks]
        vias = [((via['x'] * MIL, via['y'] * MIL), via['diameter'] * MIL / 2) for via in current['vias'] if via['net'] == net]
        old_mm = sum(track(line).length for line in baseline['lines'] if line['net'] == net)
        paths[net] = dict(probe=probe, endpoints=endpoints, addedCopperMm=round(sum(track(line).length for line in native_tracks) - old_mm, 3),
                          addedVias=len(vias) - sum(via['net'] == net for via in baseline['vias']))
        for first, last in [(endpoints[0], endpoints[1]), (endpoints[0], probe), (endpoints[1], probe)]:
            other_pins = [pin for name, pin in destinations.items() if name not in (first, last)]
            require(route_path(tracks, vias, [destinations[first], destinations[last], *other_pins]), f'Open: {first} to {last}')

connectivity = native(args.current / 'final-native-connectivity.json')
require(not connectivity['ratlines'] and connectivity['ratlineState'] == 'active', 'Unconnected pads or inactive ratline check')
erc = native(args.current / 'final-native-erc.json')
require(erc['passed'] and not erc['violations'] and current['drc']['state'] == 'passed' and
        not current['drc']['totalCount'] and not current['drc']['failedItems'], 'Native ERC or DRC failed')
require(all(read(args.current / filename)['passed'] for filename in ('final-native-geometry.json', 'final-native-vias.json',
                                                                     'final-buck-audit.json')), 'PCB geometry audit failed')
returns = read(args.current / 'final-native-return.json')
plane = returns['inner1GroundPlane']
require(plane['onlyGroundPours'] and not plane['nonGroundTrackCount'] and plane['mainRegionShare'] >= .999 and
        returns['usbMainCorridorHasReference'] and returns['returnDistancePass'], 'Inner1 or USB return audit failed')
board = Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
report = dict(nativeChecksPassed=True, sourceBoardSha256=hashlib.sha256(board.read_bytes()).hexdigest(),
              unchangedMainRoutes=True, erc=0, drc=0, ratlines=0, components=len(parts), pads=len(connectivity['pins']),
              vias=len(current['vias']), paths=paths, inner1GroundPlane=plane, fabricationReleased=False)
with (args.directory / 'MCU_RevC_CAN_LIN_Debug_Pinout.csv').open('w', newline='') as stream:
    writer = csv.writer(stream)
    writer.writerow(['Header', 'Pin', 'Net', 'Logic Domain (V)', 'X (mm, top view)', 'Y (mm, top view)'])
    writer.writerows(pinout)
(args.directory / 'MCU_RevC_CAN_LIN_Debug_Audit.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report))
