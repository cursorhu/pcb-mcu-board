import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


project = Path('output/easyeda-pro/mcu-peripheral-test-board')
paths = [*sorted(project.rglob('*.eprj3')), *sorted(project.rglob('*.esch2')), *sorted(project.rglob('*.epcb2'))]
paths += [Path(path) for path in ['reports/schematic-erc-raw.json', 'reports/pcb-pad-audit.json',
          'reports/pcb-state-routed.json', 'reports/pcb-assembly-inventory.json', 'output/review/native-netlist.json',
          'reports/pcb-source-validation.json', 'reports/pcb-source-compat-validation.json', 'reports/manufacturing-export.json']]
for path in paths:
    if not path.is_file():
        raise SystemExit(f'Missing checkpoint input: {path}')
for path in ['reports/schematic-erc-raw.json', 'reports/pcb-pad-audit.json', 'reports/pcb-state-routed.json']:
    if not json.loads(Path(path).read_text()).get('ok'):
        raise SystemExit(f'Native invocation failed: {path}')
result = {'recordedAt': datetime.now(timezone.utc).isoformat(),
          'scope': 'Source and raw-result identity captured after refresh-review native execution and manufacture export',
          'files': {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}}
Path('reports/native-checkpoint.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'nativeCheckpointFiles': len(paths)}))
