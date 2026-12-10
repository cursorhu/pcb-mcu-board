import argparse
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('export')
parser.add_argument('destination')
parser.add_argument('--movable-signals', action='store_true')
arguments = parser.parse_args()
tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
module_path = tool_root / 'easyeda-all-in-one-mcp/pcb-flow/dsn_prep.py'
module_spec = importlib.util.spec_from_file_location('dsn_prep', module_path)
prep = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(prep)
export = json.loads(Path(arguments.export).read_text())
if not export.get('ok'):
    raise SystemExit('Native DSN export failed')
source = export['value']['text']
start = source.find('(wiring')
end = prep.block_end(source, start) if start >= 0 else -1
if end < 0:
    raise SystemExit('Existing copper block is required')
wiring = source[start:end + 1]
protected_nets = set(json.loads(Path('design/router-routine.json').read_text())['skipNets'])
protected_nets.update(item['net'] for item in json.loads(Path('reports/pcb-critical-routes.json').read_text())['value']['made'])
protected_nets.update(['GND', '+3V3', '+5V_SYS', '+5V_DUT', 'VBUS_USB', 'LIN_VSUP', 'LIN_12V_IN'])
movable_count = 0
if arguments.movable_signals:
    edits = []
    for match in re.finditer(r'\((?:wire|via)\b', wiring):
        item_end = prep.block_end(wiring, match.start())
        item = wiring[match.start():item_end + 1]
        net_match = re.search(r'\(net\s+([^\s)]+)', item)
        if not net_match:
            raise SystemExit('Copper primitive has no net')
        if net_match[1].strip('"') not in protected_nets:
            revised, count = re.subn(r'\(type protect\)', '(type normal)', item)
            if count != 1:
                raise SystemExit('Unexpected copper fixed-state encoding')
            edits.append((match.start(), item_end + 1, revised))
    for item_start, item_end, revised in reversed(edits):
        wiring = wiring[:item_start] + revised + wiring[item_end:]
    movable_count = len(edits)
destination = Path(arguments.destination)
destination.parent.mkdir(parents=True, exist_ok=True)
raw_path = destination.with_name('native-raw.dsn')
raw_path.write_text(source)
floorplan = json.loads(Path('output/pcb-work/floorplan.json').read_text())
for net in ['+3V3', '+5V_SYS', '+5V_DUT', 'VBUS_USB', 'LIN_VSUP', 'LIN_12V_IN']:
    floorplan['net_rules'][net]['width'] = 8
floorplan_path = destination.with_name('routing-rules.json')
floorplan_path.write_text(json.dumps(floorplan, indent=2) + '\n')
prep.main(str(raw_path), str(destination), str(floorplan_path), 'solid')
prepared = destination.read_text()
assert '(wiring' not in prepared
assert '(layer Inner1\n      (type power)' in prepared or '(layer Inner1 (type power)' in prepared
assert '(layer Inner2\n      (type power)' in prepared or '(layer Inner2 (type power)' in prepared
last = prepared.rfind(')')
prepared = prepared[:last] + '\n  ' + wiring + '\n' + prepared[last:]
destination.write_text(prepared)
receipt = {
    'sourceExport': arguments.export,
    'sourceSha256': hashlib.sha256(source.encode()).hexdigest(),
    'preparedSha256': hashlib.sha256(prepared.encode()).hexdigest(),
    'preservedWiringSha256': hashlib.sha256(wiring.encode()).hexdigest(),
    'movableSignalPrimitiveCount': movable_count,
    'protectedNets': sorted(protected_nets),
    'signalLayers': ['TopLayer', 'BottomLayer'],
    'groundPlaneLayers': ['Inner1', 'Inner2'],
    'preparedDsn': str(destination)
}
destination.with_suffix('.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
