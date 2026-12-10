import argparse
import importlib.util
import json
import os
import re
import sys
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('base_dsn')
parser.add_argument('session')
parser.add_argument('destination')
arguments = parser.parse_args()
tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0, str(tool_root / 'free-router'))
from free_router.critical import inject_wiring, read_copper

module_spec = importlib.util.spec_from_file_location('dsn_prep', tool_root / 'easyeda-all-in-one-mcp/pcb-flow/dsn_prep.py')
prep = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(prep)
source = Path(arguments.base_dsn).read_text()
copper = read_copper(Path(arguments.session).read_text())
fixed_nets = set(json.loads(Path(arguments.base_dsn).with_suffix('.json').read_text())['protectedNets'])
replaced_nets = {'LIN_VSUP'}
rerouted_nets = {'CAN_H'}
fixed = {key:[item for item in items if item['net'] in fixed_nets - replaced_nets - rerouted_nets] for key,items in copper.items()}
movable = {key:[item for item in items if item['net'] not in fixed_nets | replaced_nets | rerouted_nets] for key,items in copper.items()}
native_items = []
start = source.index('(wiring')
end = prep.block_end(source, start)
wiring = source[start:end+1]
for match in re.finditer(r'\((?:wire|via)\b', wiring):
    item = wiring[match.start():prep.block_end(wiring, match.start())+1]
    net = re.search(r'\(net\s+([^\s)]+)',item)[1].strip('"')
    if net in replaced_nets:
        native_items.append(item)
clean = source[:start] + source[end+1:]
result = inject_wiring(inject_wiring(clean,fixed,'protect'),movable,'normal')
index = result.index('(wiring')
result = result[:index+7] + '\n' + '\n'.join(native_items) + result[index+7:]
destination = Path(arguments.destination)
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_text(result)
print(json.dumps({'session':arguments.session,'replacedNets':sorted(replaced_nets),'reroutedNets':sorted(rerouted_nets),
                  'fixedWires':len(fixed['wires']),'movableWires':len(movable['wires']),'nativeReplacementPrimitives':len(native_items)},indent=2))
