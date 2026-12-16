import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


def router_log_metrics(text):
    passes = re.findall(r'Auto-routing pass #[0-9]+.*\(([0-9]+) unrouted and ([0-9]+) violations\)', text)
    stages = re.findall(r'Auto-routing stage completed(?: with timeout)?:.*?\(([0-9]+) unrouted and ([0-9]+) violations\)', text)
    refinements = re.findall(r'(?:Via nudge|Step slide):[^\n]*incomplete connections [0-9]+ -> ([0-9]+), clearance violations [0-9]+ -> ([0-9]+)', text)
    counts = (refinements or stages or passes)
    fixed = re.findall(r'^\s*- ([0-9]+) unfixable violation', text, re.MULTILINE)
    movable = re.findall(r'^\s*- ([0-9]+) potentially fixable violation', text, re.MULTILINE)
    return dict(lastLoggedUnrouted=int(counts[-1][0]) if counts else None,
                lastLoggedViolations=int(counts[-1][1]) if counts else None,
                countSource='refinement' if refinements else 'completed_stage' if stages else 'pass' if passes else None,
                initialFixedClearanceViolations=int(fixed[0]) if fixed else 0,
                initialMovableClearanceViolations=int(movable[0]) if movable else 0,
                optimizerStageObserved='Optimization stage started' in text)


parser = argparse.ArgumentParser()
parser.add_argument('dsn')
parser.add_argument('destination')
parser.add_argument('--optimize-only', action='store_true')
parser.add_argument('--seconds', type=int, default=240)
parser.add_argument('--via-cost', type=int, default=100)
parser.add_argument('--passes', type=int, default=30)
parser.add_argument('--priority-net-class',action='append',default=[])
parser.add_argument('--priority-net-classes-file')
parser.add_argument('--ignore-net-class',action='append',default=[])
parser.add_argument('--dry-run',action='store_true')
parser.add_argument('--router', default=str(Path.home() / '.local/share/easyeda-mcp/routers/freerouting-2.6.0/freerouting-cli'))
arguments = parser.parse_args()
if arguments.seconds < 30 or arguments.via_cost < 1:
    parser.error('seconds must be >= 30 and via-cost must be positive')
destination = Path(arguments.destination)
destination.mkdir(parents=True, exist_ok=True)
session = destination / 'route.ses'
if session.exists():
    raise SystemExit('Choose a new destination to preserve the existing candidate')
source = Path(arguments.dsn)
if arguments.priority_net_class:
    dsn_text=source.read_text()
    classes={name.strip('"') for name in re.findall(r'\(class\s+("[^"]+"|\S+)\s+',dsn_text)}
    missing=set(arguments.priority_net_class)-classes
    if missing:
        parser.error(f'priority net classes absent from DSN: {sorted(missing)}')
hours, remainder = divmod(arguments.seconds, 3600)
minutes, seconds = divmod(remainder, 60)
settings = {
    'autorouter.enabled': not arguments.optimize_only,
    'autorouter.max_passes': arguments.passes,
    'autorouter.via_in_pad': False,
    'autorouter.via_touching_pad': False,
    'autorouter.start_necked': False,
    'autorouter.fallback_strategies': 'none',
    'automatic_neckdown': False,
    'fanout.enabled': False,
    'optimizer.enabled': True,
    'optimizer.max_passes': 2,
    'optimizer.max_threads': 1,
    'optimizer.via_nudge_enabled': True,
    'optimizer.step_slide_enabled': True,
    'scoring.via_costs': arguments.via_cost,
    'max_threads': 1,
    'job_timeout': f'{hours:02}:{minutes:02}:{seconds:02}'
}
if arguments.priority_net_class:
    settings['autorouter.priority_net_classes']=arguments.priority_net_class
if arguments.priority_net_classes_file:
    priority_file=Path(arguments.priority_net_classes_file)
    priority_data=json.loads(priority_file.read_text())
    classes=priority_data.get('priorityNetClasses')
    if not isinstance(classes,list) or not all(isinstance(name,str) for name in classes):
        parser.error('priority classes file must contain a priorityNetClasses array')
    settings['autorouter.priority_net_classes']=classes
else:
    priority_file=None
if arguments.ignore_net_class:
    settings['autorouter.ignore_net_classes']=arguments.ignore_net_class
setting_paths = {
    'autorouter.enabled': 'router.autorouter.enabled',
    'autorouter.max_passes': 'router.autorouter.max_passes',
    'autorouter.via_in_pad': 'router.autorouter.via_in_pad',
    'autorouter.via_touching_pad': 'router.autorouter.via_touching_pad',
    'autorouter.start_necked': 'router.autorouter.start_necked',
    'autorouter.fallback_strategies': 'router.autorouter.fallback_strategies',
    'automatic_neckdown': 'router.automatic_neckdown',
    'fanout.enabled': 'router.fanout.enabled',
    'optimizer.enabled': 'router.optimizer.enabled',
    'optimizer.max_passes': 'router.optimizer.max_passes',
    'optimizer.max_threads': 'router.optimizer.max_threads',
    'optimizer.via_nudge_enabled': 'router.optimizer.via_nudge_enabled',
    'optimizer.step_slide_enabled': 'router.optimizer.step_slide_enabled',
    'scoring.via_costs': 'router.scoring.via_costs',
    'max_threads': 'router.max_threads',
    'job_timeout': 'router.job_timeout',
    'autorouter.priority_net_classes': 'router.autorouter.priority_net_classes',
    'autorouter.ignore_net_classes': 'router.autorouter.ignore_net_classes',
}
unknown_settings=set(settings)-setting_paths.keys()
if unknown_settings:
    raise SystemExit(f'Unmapped router settings: {sorted(unknown_settings)}')
command = [arguments.router, '-de', str(source.resolve()), '-do', str(session.resolve())]
command += [f'--{setting_paths[name]}={",".join(value) if isinstance(value,list) else str(value).lower() if isinstance(value,bool) else value}' for name, value in settings.items()]
command += ['--gui.enabled=false', '--usage_and_diagnostic_data.disable_analytics=true', '--profile.allow_telemetry=false']
receipt = {
    'input': str(source),
    'inputSha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'routerSha256': hashlib.sha256(Path(arguments.router).read_bytes()).hexdigest(),
    'command': command,
    'settings': settings,
    'priorityClassesFile':str(priority_file) if priority_file else None,
    'nativeImportPerformed': False,
    'fabricationReleased': False
}
receipt_path = destination / 'run.json'
if arguments.dry_run:
    receipt['dryRun']=True
    print(json.dumps(receipt,indent=2))
    raise SystemExit(0)
ledger_path=Path('reports/revc-router-run-ledger.jsonl')
ledger_entry=dict(candidate=str(destination),status='RUNNING',inputSha256=receipt['inputSha256'],
                  startedAt=__import__('datetime').datetime.now().astimezone().isoformat(),sesExists=False)
with ledger_path.open('a') as ledger:
    ledger.write(json.dumps(ledger_entry)+'\n')
receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
with (destination / 'router.log').open('w') as log:
    try:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=arguments.seconds + 60)
        receipt['exitCode'] = result.returncode
    except subprocess.TimeoutExpired:
        receipt['externalTimeout'] = True
        receipt['exitCode'] = 124
if session.exists():
    receipt['sessionSha256'] = hashlib.sha256(session.read_bytes()).hexdigest()
log_text = (destination / 'router.log').read_text()
job_states = re.findall(r'finished with state: ([A-Z_]+)', log_text)
receipt['jobState'] = job_states[-1] if job_states else 'UNKNOWN'
if receipt.get('externalTimeout') or receipt.get('exitCode')==124 or receipt['jobState']=='TIMED_OUT':
    receipt['terminalStatus']='TIMED_OUT'
elif receipt.get('exitCode')==0 and receipt['jobState']=='COMPLETED':
    receipt['terminalStatus']='COMPLETED'
elif receipt.get('exitCode') in {143,-15}:
    receipt['terminalStatus']='STOPPED'
else:
    receipt['terminalStatus']='STOPPED' if receipt.get('exitCode') else 'RUNNING'
receipt.update(router_log_metrics(log_text))
receipt['candidateRequiresNativeValidation'] = True
receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
ledger_entry.update(status=receipt['terminalStatus'],finishedAt=__import__('datetime').datetime.now().astimezone().isoformat(),
                    exitCode=receipt.get('exitCode'),jobState=receipt['jobState'],
                    lastLoggedUnrouted=receipt['lastLoggedUnrouted'],lastLoggedViolations=receipt['lastLoggedViolations'],
                    sesExists=session.exists(),sesSha256=receipt.get('sessionSha256'))
with ledger_path.open('a') as ledger:
    ledger.write(json.dumps(ledger_entry)+'\n')
print(json.dumps(receipt, indent=2))
raise SystemExit(receipt['exitCode'])
