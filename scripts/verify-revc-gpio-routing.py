import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('work', type=Path)
    parser.add_argument('report', type=Path)
    parser.add_argument('--board', type=Path, default=Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2'))
    args = parser.parse_args()

    def read(filename):
        return json.loads((args.work / filename).read_text())

    def native(filename):
        result = read(filename)
        if not result['ok']:
            parser.error(f'Native invocation failed: {filename}')
        return result['value']

    def by_id(items):
        return {item['id']: item for item in items}

    before, after = (native(filename) for filename in ('seed-state.json', 'final-native-state.json'))
    before_model, after_model = (native(filename) for filename in ('model.json', 'final-native-model.json'))
    old_paths, new_paths = (read(filename) for filename in ('before-paths.json', 'final-native-paths.json'))
    old_return, new_return = (read(filename) for filename in ('baseline-return.json', 'final-native-return.json'))
    scope = set(native('native-apply-receipt.json')['nets'])
    old, new = old_paths['paths'], new_paths['paths']
    erc = native('final-native-erc.json')
    connectivity = native('final-native-connectivity.json')

    def extent(paths):
        return dict(pathMm=round(sum(path['pathMm'] for path in paths.values()), 3),
                    layerMm={layer: round(sum(path['pathLayersMm'].get(layer, 0) for path in paths.values()), 3)
                             for layer in ('TopLayer', 'Inner1', 'Inner2', 'BottomLayer')},
                    inner2TrackMm=round(sum(path['totalInner2CopperMm'] for path in paths.values()), 3),
                    gpioVias=sum(path['totalVias'] for path in paths.values()),
                    maxDetour=max(path['detour'] for path in paths.values()))

    checks = dict(
        nativeDrc=after['drc']['state'] == 'passed' and not after['drc']['totalCount'] and not after['drc']['failedItems'],
        nativeErc=erc['passed'] and not erc['violations'],
        nativeRatlines=connectivity['ratlineState'] == 'active' and not connectivity['ratlines'],
        placementAndPadsUnchanged=by_id(before_model['comps']) == by_id(after_model['comps']),
        unrelatedCopperUnchanged=all(by_id(item for item in before[kind] if item['net'] not in scope) ==
                                     by_id(item for item in after[kind] if item['net'] not in scope) for kind in ('lines', 'vias')),
        nativeStackupAndPoursUnchanged=before['stackup'] == after['stackup'] and before['pours'] == after['pours'],
        viaProcess=all(abs(via['diameter'] - 24) < .001 and abs(via['drill'] - 12) < .001 for via in after['vias']),
        pathsConnected=not new_paths['unconnected'] and len(new) == 54 and set(old) == set(new),
        groundPlane=new_return['inner1GroundPlane']['onlyGroundPours'] and not new_return['inner1GroundPlane']['nonGroundTrackCount'] and
        new_return['inner1GroundPlane']['mainRegionShare'] >= .999,
        usbReturn=new_return['usbMainCorridorHasReference'] and new_return['returnDistancePass'] and
        new_return['mainCorridorUncoveredMm2'] <= old_return['mainCorridorUncoveredMm2'] + .001,
        manufacturingGeometry=all(read(name)['passed'] for name in ('final-native-geometry.json', 'final-native-vias.json', 'final-buck-audit.json')),
    )
    summaries = {}
    if checks['pathsConnected']:
        summaries = dict(before=extent(old), after=extent(new))
        checks.update(detoursLimited=summaries['after']['maxDetour'] < 1.90,
                      routesShorter=summaries['after']['pathMm'] < summaries['before']['pathMm'],
                      bottomUseIncreased=summaries['after']['layerMm']['BottomLayer'] > summaries['before']['layerMm']['BottomLayer'],
                      inner2SignalsReduced=summaries['after']['inner2TrackMm'] < summaries['before']['inner2TrackMm'])
    power_nets = set(json.loads(Path('design/revc-inner2-power-policy.json').read_text())['approvedNets'])
    residual_signals = sorted({line['net'] for line in after['lines'] if line['layer'] == 16 and line['net'] not in power_nets | {'GND'}})
    report = dict(revision='RevC', nativeChecksPassed=all(checks.values()), checks=checks,
                  sourceBoardSha256=hashlib.sha256(args.board.read_bytes()).hexdigest(), changedNets=sorted(scope),
                  viaCount=dict(before=len(before['vias']), after=len(after['vias'])), summary=summaries,
                  inner1GroundPlane=dict(before=old_return['inner1GroundPlane'], after=new_return['inner1GroundPlane']),
                  remainingInner2SignalNets=residual_signals, paths={net: dict(before=old[net], after=new[net]) for net in sorted(new)},
                  scope='PCB trace path between pad centers, excluding via barrel height; not impedance or hardware validation.')
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(nativeChecksPassed=report['nativeChecksPassed'], failed=[name for name, passed in checks.items() if not passed],
                          summary=summaries, viaCount=report['viaCount'], residualInner2Nets=len(residual_signals))))
    return not report['nativeChecksPassed']


if __name__ == '__main__':
    raise SystemExit(main())
