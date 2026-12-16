import argparse
import hashlib
import json
import subprocess
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('session')
parser.add_argument('analysis')
parser.add_argument('dsn')
parser.add_argument('destination')
parser.add_argument('--rounds', type=int, default=2)
parser.add_argument('--iterations', type=int, default=25)
parser.add_argument('--pitch', type=float, default=.05)
parser.add_argument('--release-seed-signals', action='store_true')
parser.add_argument('--native-rules-state', default='reports/revc-completion-fanout-state.json')
parser.add_argument('--power-spec', default='design/revc-power-pours.json')
parser.add_argument('--net', action='append', default=[])
parser.add_argument('--try-all-clusters', action='store_true')
arguments = parser.parse_args()
destination = Path(arguments.destination)
destination.mkdir(parents=True, exist_ok=False)
current_session = Path(arguments.session)
current_analysis = Path(arguments.analysis)
records = []


def metrics(path):
    report = json.loads(path.read_text())
    return report['metrics']['routing']


for round_number in range(arguments.rounds):
    report = json.loads(current_analysis.read_text())
    nets = list(dict.fromkeys(issue['nets'][0] for issue in report['issues']
                             if issue['kind'] == 'unrouted' and issue['nets'][0] != 'GND'
                             and (not arguments.net or issue['nets'][0] in arguments.net)))
    changed = False
    for net in nets:
        active = json.loads(current_analysis.read_text())
        if net not in {issue['nets'][0] for issue in active['issues'] if issue['kind'] == 'unrouted'}:
            continue
        trial = destination / f'{round_number + 1:02d}-{net}'
        trial.mkdir()
        command = ['python3', 'scripts/complete-revc-session.py', str(current_session),
                   str(current_analysis), str(trial / 'route.ses'), '--pitch', str(arguments.pitch),
                   '--iterations', str(arguments.iterations), '--net', net, '--negotiate',
                   '--protect-repairs', '--native-rules-state', arguments.native_rules_state,
                   '--power-spec', arguments.power_spec]
        if arguments.release_seed_signals:
            command.append('--release-seed-signals')
        if arguments.try_all_clusters:
            command.append('--try-all-clusters')
        previous = metrics(current_analysis)
        with (trial / 'completion.log').open('w') as log:
            try:
                result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=180)
            except subprocess.TimeoutExpired:
                records.append(dict(net=net, round=round_number + 1, accepted=False, status='TIMEOUT'))
                print(net, 'TIMEOUT', flush=True)
                continue
        if result.returncode:
            raise SystemExit(f'Completion failed: {trial}')
        subprocess.run(['bash', 'scripts/free-router.sh', 'analyze', '--board',
                        'output/pcb-work/work/board.json', '--tracks', str(trial / 'route.ses'),
                        '--floorplan', 'output/pcb-work/floorplan.json', '--dsn', arguments.dsn,
                        '--out', str(trial / 'analysis'), '--no-render', '--no-whatif', '--json'],
                       stdout=subprocess.DEVNULL, check=True)
        candidate = metrics(trial / 'analysis/report.json')
        audit_results = {}
        for name, script in [('geometry', 'audit-revc-session-geometry.py'),
                             ('vias', 'audit-revc-session-vias.py')]:
            audit_path = trial / f'{name}.json'
            audit_command = ['python3', f'scripts/{script}', str(trial / 'route.ses'), '--out', str(audit_path)]
            if name == 'geometry':
                audit_command += ['--native-rules-state', arguments.native_rules_state]
            subprocess.run(audit_command, stdout=subprocess.DEVNULL, check=False)
            audit_results[name] = json.loads(audit_path.read_text())['passed']
        accepted = (all(audit_results.values()) and
                    (candidate['unrouted'], candidate['total_mm']) < (previous['unrouted'], previous['total_mm']))
        records.append(dict(net=net, round=round_number + 1, accepted=accepted,
                            previous=previous, candidate=candidate, audits=audit_results, trial=str(trial)))
        print(net, previous['unrouted'], '->', candidate['unrouted'], 'ACCEPT' if accepted else 'reject', flush=True)
        if accepted:
            current_session = trial / 'route.ses'
            current_analysis = trial / 'analysis/report.json'
            changed = True
        receipt = dict(session=str(current_session), analysis=str(current_analysis),
                       sha256=hashlib.sha256(current_session.read_bytes()).hexdigest(), records=records,
                       nativeImportPerformed=False, fabricationReleased=False)
        (destination / 'best.json').write_text(json.dumps(receipt, indent=2) + '\n')
    if not changed:
        break
