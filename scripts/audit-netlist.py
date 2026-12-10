import json
from collections import Counter
from pathlib import Path


specification = json.loads(Path('design/board-design.json').read_text())
netlist = json.loads(Path('output/review/native-netlist.json').read_text())
actual = {part['props']['Designator']: part for part in netlist['components'].values()}
expected = {part['ref']: part for sheet in specification['pages'] for part in sheet['components']}
issues = []
for reference in sorted(set(actual) | set(expected)):
    if reference not in actual or reference not in expected:
        issues.append({'reference': reference, 'issue': 'inventory'})
        continue
    intended = expected[reference]
    installed = actual[reference]
    connections = {number: pin['net'] or None for number, pin in installed['pinInfoMap'].items()}
    if reference.startswith(('R', 'C', 'L')) and len(connections) == 2:
        matched = Counter(connections.values()) == Counter(intended['nets'].values())
    else:
        matched = all(connections.get(number) == net for number, net in intended['nets'].items())
        matched = matched and all(number in intended['nets'] or net is None for number, net in connections.items())
    if not matched:
        issues.append({'reference': reference, 'expected': intended['nets'], 'actual': connections})
result = {'components': len(actual), 'expectedComponents': len(expected), 'issues': issues, 'passed': not issues}
Path('reports/netlist-audit.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
raise SystemExit(bool(issues))
