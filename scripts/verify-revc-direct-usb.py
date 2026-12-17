import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def parts(path):
    return {part['props']['Designator']: part for part in read(path)['components'].values()}


def nets(part):
    return {pin: item['net'] for pin, item in part['pinInfoMap'].items()}


def copper(state, selected):
    tracks = Counter((row['net'], row['layer'], round(row['width'], 4),
                      tuple(sorted((round(row[f'x{end}'], 4), round(row[f'y{end}'], 4)) for end in (1, 2))))
                     for row in state['lines'] if row['net'] in selected)
    vias = Counter((row['net'], *(round(row[key], 4) for key in ('x', 'y', 'diameter', 'drill')))
                   for row in state['vias'] if row['net'] in selected)
    return tracks, vias


parser = argparse.ArgumentParser(description='Audit RevC fixed USB enable and debug header update')
parser.add_argument('baseline', type=Path)
parser.add_argument('candidate', type=Path)
parser.add_argument('board', type=Path)
parser.add_argument('report', type=Path)
args = parser.parse_args()
before = parts(args.baseline / 'netlist.json')
after = parts(args.candidate / 'netlist.json')
state = read(args.candidate / 'state.json')['value']
erc = read(args.candidate / 'erc.json')['value']
connectivity = read(args.candidate / 'connectivity.json')['value']
model = {part['des']: part for part in read(args.candidate / 'model.json')['value']['comps']}
old_model = {part['des']: part for part in read(args.baseline / 'board-model.json')['value']['comps']}
layout = read(args.candidate / 'layout.json')['value']
checks = {}

checks['onlyJp1Removed'] = set(before) - set(after) == {'JP1'} and len(after) == 98 and set(after) == set(model)
checks['expectedSchematicNetAndPartChangesOnly'] = checks['onlyJp1Removed'] and all(
    nets(part) == {pin: 'USB_ACTIVE' if net == 'SYS_EN' else net for pin, net in nets(before[ref]).items()}
    and (part['props']['Manufacturer Part'], part['props']['Supplier Part'], part['props']['Footprint']) ==
    tuple((after['J1'] if ref in ('J14', 'J15') else before[ref])['props'][key]
          for key in ('Manufacturer Part', 'Supplier Part', 'Footprint'))
    for ref, part in after.items())
expected_enable = {('U2', '11'), ('U5', '3'), ('R14', '1'), ('R16', '1')}
actual_enable = {(ref, pin) for ref, part in after.items() for pin, net in nets(part).items() if net == 'USB_ACTIVE'}
checks['directUsbEnable'] = actual_enable == expected_enable and all(
    nets(after[ref]).get('2') == 'GND' for ref in ('R14', 'R16')) and not any(
    row['net'] == 'SYS_EN' for kind in ('lines', 'vias') for row in state[kind])

actual = defaultdict(set)
for pin in connectivity['pins']:
    if pin['net'] and pin['pin']:
        actual[pin['reference'], pin['pin']].add(pin['net'])
expected = {(ref, pin): {net} for ref, part in after.items() for pin, net in nets(part).items() if net}
mismatches = {f'{ref}.{pin}': {'expected': sorted(expected.get((ref, pin), set())),
                              'actual': sorted(actual.get((ref, pin), set()))}
              for ref, pin in sorted(set(actual) | set(expected)) if actual.get((ref, pin)) != expected.get((ref, pin))}
checks['pcbMatchesSchematic'] = not mismatches
checks['nativeClosure'] = (erc['passed'] and not erc['violations'] and state['drc']['state'] == 'passed'
                           and not state['drc']['totalCount'] and not state['drc']['failedItems']
                           and not connectivity['ratlines'] and len(connectivity['pins']) == 449)

pinout = {}
for header, socket, bus in [('J14', 'J5', 'CAN'), ('J15', 'J7', 'LIN')]:
    first, second, third = sorted(model[header]['pins'], key=lambda pin: pin['n'])
    pinout[header] = {pin['n']: pin['net'] for pin in (first, second, third)}
    checks[f'{header}PitchParallelLeftAndPinout'] = (
        first['pad'][0] == 'RECT' and all(pin['layer'] == 12 for pin in (first, second, third))
        and all(math.isclose(pin['x'], first['x'], abs_tol=.01) for pin in (second, third))
        and abs(first['y'] - second['y'] - 100) < .01 and abs(second['y'] - third['y'] - 100) < .01
        and abs((model[header]['rot'] - model[socket]['rot']) % 180) < .01
        and model[header]['x'] < model[socket]['x']
        and pinout[header] == {'1': f'{bus}_TX', '2': 'GND', '3': f'{bus}_RX'})
checks['linMasterBelowSocket'] = (model['JP3']['y'] < min(pin['y'] for pin in model['J7']['pins'])
                                 and abs(model['JP3']['x'] - model['J7']['x']) < 50
                                 and abs(model['JP3']['rot'] % 180) < .01)
checks['bootAtOldJp1AlignedWithReset'] = (
    math.dist((model['SW2']['x'], model['SW2']['y']), (old_model['JP1']['x'], old_model['JP1']['y'])) < 20
    and model['SW1']['x'] == model['SW2']['x'] and model['SW1']['rot'] == model['SW2']['rot'])
protected = {'USB_DP', 'USB_DM', 'USB_CC1', 'USB_CC2', 'VBUS_USB', 'BUCK_SW', 'BUCK_VOS', 'BUCK_PG'}
protected.update(row['net'] for row in state['lines'] if row['net'].startswith('GPIO_'))
checks['protectedCopperUnchanged'] = (copper(read(args.baseline / 'pcb-state.json')['value'], protected) ==
                                       copper(state, protected))
checks['physicalBusesOuterOnlyAndInner1GroundOnly'] = all(
    (row['layer'] != 15 or row['net'] == 'GND') and
    (row['net'] not in {'CAN_H', 'CAN_L', 'LIN_BUS'} or row['layer'] in {1, 2}) for row in state['lines'])
texts = Counter((item['layer'], item['text']) for item in layout['strings'])
checks['interfaceLegendsAndVectorLogo'] = (texts[3, '1 TX  2 G  3 RX'] == 2
    and all(texts[3, name] == 1 for name in ('CAN DBG', 'LIN DBG', 'LIN MASTER', 'CAN TERM', 'BOOT', 'RESET'))
    and sum(fill['layer'] == 4 and not fill['net'] for fill in layout['fills']) == 9
    and not any('design' in text.lower() and 'cursor' in text.lower() for layer, text in texts if layer == 4))

report = dict(checks=checks, passed=all(checks.values()), components=len(after), pads=len(connectivity['pins']),
              vias=len(state['vias']), drc=state['drc']['totalCount'], erc=len(erc['violations']),
              ratlines=len(connectivity['ratlines']), pinout=pinout, netMismatches=mismatches,
              pcbSha256=hashlib.sha256(args.board.read_bytes()).hexdigest(), fabricationReleased=False)
args.report.write_text(json.dumps(report, indent=2) + '\n')
raise SystemExit(not report['passed'])
