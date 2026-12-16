import argparse
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('state')
parser.add_argument('baseline')
parser.add_argument('candidate')
parser.add_argument('destination')
parser.add_argument('--net', action='append', required=True)
parser.add_argument('--max-nets', type=int, default=15)
parser.add_argument('--dsn', default='output/pcb-work/work/analyze.dsn')
parser.add_argument('--prepare-local-repair', action='store_true')
args = parser.parse_args()
destination = Path(args.destination)
destination.mkdir(parents=True, exist_ok=False)
protected = {'GND', '+3V3', '+5V_SYS', '+5V_DUT', 'USB_3V3', 'VBUS_USB', 'VDDA_3V3',
             'VREF_3V3', 'LIN_VSUP', 'LIN_12V_IN', 'USB_DP', 'USB_DM', 'HSE_CLK', 'HSE_SRC',
             'BUCK_SW', 'BUCK_PG', 'CAN_H', 'CAN_L', 'CAN_RX', 'LIN_BUS'}
if protected.intersection(args.net):
    parser.error('Critical nets require a dedicated copper transaction')


def run(command, log, check=True):
    with log.open('w') as output:
        return subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, check=check)


def open_nets(path):
    report = json.loads(path.read_text())
    return Counter(issue['nets'][0] for issue in report['issues'] if issue['kind'] == 'unrouted')


def analyze(session, folder):
    run(['bash', 'scripts/free-router.sh', 'analyze', '--board', 'output/pcb-work/work/board.json',
         '--tracks', str(session), '--floorplan', 'output/pcb-work/floorplan.json', '--dsn', args.dsn,
         '--out', str(folder / 'analysis'), '--no-render', '--no-whatif', '--json'], folder / 'analysis.log')
    return open_nets(folder / 'analysis/report.json')


baseline = open_nets(Path(args.baseline))
candidate = analyze(args.candidate, destination)
eligible = {net for net in baseline.keys() | candidate.keys() if candidate[net] > baseline[net]}
scope = set(args.net)
receipt = dict(baseline=dict(baseline), candidate=dict(candidate), steps=[], passed=False, nativeImportPerformed=False)
while len(scope) <= args.max_nets:
    folder = destination / f'{len(receipt["steps"]) + 1:02d}'
    folder.mkdir()
    route = folder / 'route.ses'
    replace = [value for net in sorted(scope) for value in ('--replace-net', net)]
    run(['python3', 'scripts/native-revc-session.py', args.state, args.candidate, str(route),
         '--replace-session', args.candidate, *replace], folder / 'overlay.log')
    run(['python3', 'scripts/audit-revc-session-geometry.py', str(route), '--native-rules-state', args.state,
         '--out', str(folder / 'geometry.json')], folder / 'geometry.log', check=False)
    geometry = json.loads((folder / 'geometry.json').read_text())
    step = dict(nets=sorted(scope), session=str(route), geometryPassed=geometry['passed'])
    receipt['steps'].append(step)
    if geometry['passed']:
        run(['python3', 'scripts/audit-revc-session-vias.py', str(route), '--out', str(folder / 'vias.json')],
            folder / 'vias.log', check=False)
        step['viasPassed'] = json.loads((folder / 'vias.json').read_text())['passed']
        actual = analyze(route, folder)
        step['unrouted'] = dict(actual)
        receipt['passed'] = bool(step['viasPassed'] and not (actual - baseline) and baseline - actual)
        if receipt['passed']:
            selection = folder / 'scoped.ses'
            select = [value for net in sorted(scope) for value in ('--select-net', net)]
            run(['python3', 'scripts/native-revc-session.py', args.state, args.candidate, str(selection),
                 '--replace-session', args.candidate, *replace, *select], folder / 'scoped.log')
            payload = dict(nets=sorted(scope), name='scoped.ses', text=selection.read_text())
            (folder / 'native-import.json').write_text(json.dumps(payload) + '\n')
        break
    conflicts = set()
    cuts = {'wire': set(), 'via': set()}
    for issue in geometry['issues']:
        pair = {issue.get('net'), issue.get('otherNet')}
        if (issue['check'] not in {'foreign_copper_clearance', 'via_drill_spacing'} or
                None in pair or len(pair & scope) != 1 or len(pair) != 2):
            break
        conflicts.update(pair - scope)
        side = 'second' if issue['net'] in scope else 'first'
        kind = issue.get(side + 'Kind', 'via')
        if kind in cuts:
            cuts[kind].add(issue[side])
        else:
            break
    else:
        if args.prepare_local_repair and conflicts and not conflicts & protected:
            root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
            sys.path.insert(0, str(root / 'free-router'))
            from free_router.critical import _pcb, _splice, _tree

            raw = route.read_text()
            route_network = _pcb(_tree(raw)).kids('routes')[0].kids('network_out')[0]
            edits = []
            for kind, removed in cuts.items():
                items = [item for net in route_network.kids('net') for item in net.kids(kind)]
                edits.extend((items[index].s, items[index].e, '') for index in removed)
            prep = folder / 'local-repair.ses'
            prep.write_text(_splice(raw, edits))
            repair = folder / 'repair'
            repair.mkdir()
            step['localRepair'] = dict(seed=str(prep), displaced=sorted(conflicts),
                                       cuts={kind: len(indices) for kind, indices in cuts.items()},
                                       unrouted=dict(analyze(prep, repair)))
            break
        if conflicts and not conflicts & (protected | eligible):
            scope.update(conflicts)
            continue
    step['blockingScopeChange'] = sorted(conflicts)
    break
(destination / 'result.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
raise SystemExit(not receipt['passed'])
