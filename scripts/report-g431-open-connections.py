import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('--state', default='reports/g431-current-native-state.json')
parser.add_argument('--inventory', default='reports/pcb-pad-audit.json')
parser.add_argument('--out', default='reports/g431-current-open-connections.json')
arguments = parser.parse_args()
state = json.loads(Path(arguments.state).read_text())['value']
inventory = json.loads(Path(arguments.inventory).read_text())['value']['parts']
identities = {pin['id']: dict(net=pin['net'], reference=part['ref'] + '.' + pin['number'])
              for part in inventory for pin in part['pins']}
identities.update({item['id']: dict(net=item['net'], reference=item['id'])
                   for item in state['lines'] + state['vias']})
groups = defaultdict(list)
unmapped = []
for violation in state['drc']['violations']:
    if violation['errorType'] != 'No Connection':
        continue
    identity = identities.get(violation['obj1'])
    if identity is None:
        unmapped.append(violation)
        continue
    groups[identity['net']].append(dict(reference=identity['reference'],
                                       type=violation['obj1Type'], positionMil=violation['position']))
sources = [Path(arguments.state), Path(arguments.inventory), Path(__file__)]
result = dict(unconnectedRecordCount=sum(map(len, groups.values())), nets=dict(groups),
              unmapped=unmapped, fabricationReleased=False,
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources})
Path(arguments.out).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(records=result['unconnectedRecordCount'],
                      nets={name: len(items) for name, items in groups.items()}, unmapped=len(unmapped)), indent=2))
raise SystemExit(bool(unmapped))
