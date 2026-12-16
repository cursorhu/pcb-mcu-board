import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

from revc_floorplan_geometry import MIL, LineString, Point
from shapely.ops import unary_union


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('work', type=Path)
    parser.add_argument('report', type=Path)
    args = parser.parse_args()

    def read(name):
        return json.loads((args.work / name).read_text())

    def native(name):
        result = read(name)
        if not result['ok']:
            raise ValueError(f'Native invocation failed: {name}')
        return result['value']

    def by_id(items):
        return {item['id']: item for item in items}

    before, after = native('state.json'), native('final-native-state.json')
    old_parts, new_parts = (by_id(native(name)['comps']) for name in ('model.json', 'final-native-model.json'))
    plan = read('transaction.json')
    old_paths, new_paths = (read(name) for name in ('baseline-gpio.json', 'final-native-paths.json'))
    returned = read('final-native-return.json')
    erc, connectivity = (native(name) for name in ('final-native-erc.json', 'final-native-connectivity.json'))
    changed = {part['id'] for part in plan['poses'].values()} | {part['id'] for part in old_parts.values()
                                                            if part['des'] in {'U1','R8','SW3'}}
    moved_ok = all(math.dist((new_parts[pose['id']]['x'],new_parts[pose['id']]['y']), (pose['x'],pose['y'])) < .01 and
                   abs((new_parts[pose['id']]['rot'] - pose['rot'] + 180) % 360 - 180) < .001
                   for pose in plan['poses'].values())
    def copper(state, kind):
        grouped = defaultdict(list)
        for item in state[kind]:
            if kind == 'lines':
                key = (item['net'], item['layer'], item['width'])
                grouped[key].append(LineString([(item['x1']*MIL,item['y1']*MIL),(item['x2']*MIL,item['y2']*MIL)]))
            else:
                grouped[item['net']].append(Point(item['x']*MIL,item['y']*MIL))
        return {key:unary_union(shapes) for key,shapes in grouped.items()}

    expected = {kind:[item for item in before[kind] if item['id'] not in set(plan[deleted])] + plan[kind]
                for kind,deleted in [('lines','deleteLines'),('vias','deleteVias')]}
    parity = {}
    for kind in expected:
        planned, realized = copper(expected, kind), copper(after, kind)
        parity[kind] = planned.keys() == realized.keys() and all(
            shape.hausdorff_distance(realized[key]) < .003 for key,shape in planned.items())
    scope = {'NRST','BOOT0','SYS_EN','USB_ACTIVE','DUT_EN','USER_BTN','+3V3','GND'}
    control_paths = read('final-lengths.json')
    checks = dict(
        nativeDrc=after['drc']['state'] == 'passed' and not after['drc']['totalCount'] and not after['drc']['failedItems'],
        nativeErc=erc['passed'] and not erc['violations'],
        nativeRatlines=connectivity['ratlineState'] == 'active' and not connectivity['ratlines'],
        unrelatedParts={key:part for key,part in old_parts.items() if key not in changed} ==
                       {key:part for key,part in new_parts.items() if key not in changed},
        placements=moved_ok and len(new_parts) == 98,
        routedCopperMatchesPlan=all(parity.values()),
        unrelatedCopper=all(by_id(item for item in before[kind] if item['net'] not in scope) ==
                            by_id(item for item in after[kind] if item['net'] not in scope) for kind in expected),
        stackupAndPours=before['stackup'] == after['stackup'] and before['pours'] == after['pours'],
        gpioPaths=len(new_paths['paths']) == 54 and not new_paths['unconnected'] and old_paths['paths'] == new_paths['paths'],
        groundPlane=returned['inner1GroundPlane']['mainRegionShare'] >= .999 and
                    returned['inner1GroundPlane']['onlyGroundPours'] and not returned['inner1GroundPlane']['nonGroundTrackCount'],
        usbReturn=returned['usbMainCorridorHasReference'] and returned['returnDistancePass'],
        fabricationGeometry=all(read(name)['passed'] for name in ('final-native-geometry.json', 'final-native-vias.json', 'final-buck-audit.json')),
        dutEnShortened=control_paths['DUT_EN']['after']['lengthMm'] <= 35,
    )
    board = Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
    report = dict(revision='RevC', nativeChecksPassed=all(checks.values()), checks=checks,
                  sourceBoardSha256=hashlib.sha256(board.read_bytes()).hexdigest(), controls=control_paths,
                  gpioCount=len(new_paths['paths']), gpioMaxDetour=max(path['detour'] for path in new_paths['paths'].values()),
                  inner1GroundPlane=returned['inner1GroundPlane'], vias=len(after['vias']),
                  scope='Native PCB reopening, electrical rules and CAD geometry; not hardware validation.')
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(checks))
    return not report['nativeChecksPassed']


if __name__ == '__main__':
    raise SystemExit(main())
