import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from revc_floorplan_geometry import MIL


def read(path):
    return json.loads(path.read_text())


def native(directory, name):
    result = read(directory/f'final-native-{name}.json')
    if not result['ok']:
        raise ValueError(f'Failed native read: {directory}/{name}')
    return result['value']


def length_by_net(state):
    result = Counter()
    for line in state['lines']:
        result[line['net']] += math.hypot(line['x2']-line['x1'], line['y2']-line['y1'])*MIL
    return result


def pose(part):
    return [round(part['x']*MIL, 3), round(part['y']*MIL, 3), round(part['rot'] % 360, 4)]


def main():
    parser = argparse.ArgumentParser()
    for name in ('baseline', 'current', 'intent', 'paths', 'report'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--substitution', type=Path)
    args = parser.parse_args()
    before, after = (native(directory, 'state') for directory in (args.baseline, args.current))
    old, current = ({part['des']: part for part in native(directory, 'model')['comps']}
                    for directory in (args.baseline, args.current))
    if args.substitution:
        reference = read(args.substitution)['reference']
        for inventory in (old, current):
            inventory[reference].pop('id')
    intent = read(args.intent)
    targets = {step['ref']: step for step in intent['placements']}
    positions = {ref: dict(before=pose(old[ref]), after=pose(current[ref]), layer=current[ref]['layer']) for ref in targets}
    budgets = Counter()
    for ref, step in targets.items():
        for net in {pin['net'] for pin in current[ref]['pins']}:
            budgets[net] += step['budgetMm']
    original_lengths, final_lengths = map(length_by_net, (before, after))
    change = {net: round(final_lengths[net]-original_lengths[net], 3)
              for net in original_lengths.keys() | final_lengths.keys() if abs(final_lengths[net]-original_lengths[net]) > .003}
    route_report = read(args.paths)
    critical_paths = route_report['routesAfter']
    erc, connections = (native(args.current, kind) for kind in ('erc', 'connectivity'))
    target_strings = {label['id']: label for label in native(args.current, 'layout')['strings']}
    checks = dict(
        placements=all(item['after'] in targets[ref]['preferences'] and item['layer'] == old[ref]['layer'] for ref,item in positions.items()),
        unrelatedPlacements=all(old[ref] == current[ref] for ref in old.keys() - targets.keys()) and old.keys() == current.keys(),
        netAndFootprint=all(old[ref]['fp'] == current[ref]['fp'] and
                           {pin['n']: pin['net'] for pin in old[ref]['pins']} == {pin['n']: pin['net'] for pin in current[ref]['pins']}
                           for ref in targets),
        silk=all(label['text'] == target_strings[label['id']]['text'] and
                 math.dist((label['xMm'],label['yMm']), (target_strings[label['id']]['x']*MIL,target_strings[label['id']]['y']*MIL)) < .004
                 for label in intent['finalSilk']['labels']) and not (set(intent['finalSilk']['obsolete']) & target_strings.keys()),
        noViaChanges=before['vias'] == after['vias'],
        noLargeDetours=all(net in budgets and delta <= budgets[net]+.02 for net, delta in change.items()),
        nativeDrc=after['drc']['state'] == 'passed' and not after['drc']['totalCount'] and not after['drc']['failedItems'],
        nativeErc=erc['passed'] and not erc['violations'],
        nativeRatlines=connections['ratlineState'] == 'active' and not connections['ratlines'],
        headerAndCriticalRoutes=route_report['nativeChecksPassed'],
    )
    project = Path('output/easyeda-pro/mcu-peripheral-test-board')
    board = project/'pcb/MCU Peripheral Board RevA.epcb2'
    paths = {name: critical_paths[name] for name in ('SPI_SCK', 'SPI_MOSI', 'RESET', 'SWD_RESET')}
    report = dict(nativeChecksPassed=all(checks.values()), checks=checks, positions=positions,
                  measuredNetCopperDeltaMm=change, criticalPaths=paths,
                  sourceBoardSha256=hashlib.sha256(board.read_bytes()).hexdigest(), fabricationReleased=False)
    args.report.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(checks))
    return not report['nativeChecksPassed']


if __name__ == '__main__':
    raise SystemExit(main())
