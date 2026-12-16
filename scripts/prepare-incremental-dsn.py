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
parser.add_argument('--critical-report', default='reports/pcb-critical-routes.json')
parser.add_argument('--release-existing-signals', action='store_true')
parser.add_argument('--protect-net', action='append', default=[])
parser.add_argument('--native-rules-state')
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
protected_nets.update(['GND', '+3V3', '+5V_SYS', '+5V_DUT', 'VBUS_USB', 'LIN_VSUP', 'LIN_12V_IN',
                       'CAN_H', 'CAN_L', 'LIN_BUS', 'BUCK_PG', 'CAN_RX'])
protected_nets.update(arguments.protect_net)
movable_count = 0
movable_by_net = {}
if arguments.movable_signals:
    edits = []
    critical_nets = set() if arguments.release_existing_signals else set(
        json.loads(Path(arguments.critical_report).read_text())['value'].get('criticalNets', []))
    for match in re.finditer(r'\((?:wire|via)\b', wiring):
        item_end = prep.block_end(wiring, match.start())
        item = wiring[match.start():item_end + 1]
        net_match = re.search(r'\(net\s+([^\s)]+)', item)
        if not net_match:
            raise SystemExit('Copper primitive has no net')
        net = net_match[1].strip('"')
        movable = net not in protected_nets and net not in critical_nets
        revised, count = re.subn(r'\(type (?:normal|protect)\)', '(type normal)' if movable else '(type protect)', item)
        if count != 1:
            raise SystemExit('Unexpected copper fixed-state encoding')
        edits.append((match.start(), item_end + 1, revised))
        if movable:
            movable_by_net[net] = movable_by_net.get(net, 0) + 1
    for item_start, item_end, revised in reversed(edits):
        wiring = wiring[:item_start] + revised + wiring[item_end:]
    movable_count = sum(movable_by_net.values())
destination = Path(arguments.destination)
destination.parent.mkdir(parents=True, exist_ok=True)
raw_path = destination.with_name('native-raw.dsn')
raw_path.write_text(source)
floorplan = json.loads(Path('output/pcb-work/floorplan.json').read_text())
for net in ['+3V3', '+5V_SYS', '+5V_DUT', 'VBUS_USB', 'LIN_VSUP', 'LIN_12V_IN']:
    floorplan['net_rules'][net]['width'] = 8
width_adjustments = []
if arguments.native_rules_state:
    native_result = json.loads(Path(arguments.native_rules_state).read_text())
    if not native_result.get('ok'):
        raise SystemExit('Native routing rule export failed')
    native = native_result['value']
    track_rules = native['rules']['config']['Physics']['Track']
    fabrication_rules = json.loads(Path('design/fabrication-rules.json').read_text())
    for net_rule in native['netRules']:
        rule_name = net_rule.get('Track')
        if net_rule['type'] != 'net' or rule_name in [None, 'default']:
            continue
        if rule_name not in track_rules:
            raise SystemExit(f'Unknown native width rule: {rule_name}')
        layer_rules = track_rules[rule_name]['form']['data'].values()
        minimum_mm = max(fabrication_rules['minimumTrackWidthMm'], *(layer['minValue'] for layer in layer_rules))
        rule = floorplan['net_rules'].setdefault(net_rule['name'], {})
        rule.setdefault('clearance', fabrication_rules['minimumCopperClearanceMm'] / .0254)
        previous = rule.get('width', floorplan.get('default_width', 6))
        rule['width'] = max(previous, minimum_mm / .0254)
        if rule['width'] > previous + .0001:
            width_adjustments.append(dict(net=net_rule['name'], previousMil=previous,
                                          requiredMil=rule['width'], nativeRule=rule_name))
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
    'nativeRulesState': arguments.native_rules_state,
    'nativeRulesStateSha256': hashlib.sha256(Path(arguments.native_rules_state).read_bytes()).hexdigest() if arguments.native_rules_state else None,
    'nativeWidthAdjustments': width_adjustments,
    'preparedSha256': hashlib.sha256(prepared.encode()).hexdigest(),
    'preservedWiringSha256': hashlib.sha256(wiring.encode()).hexdigest(),
    'movableSignalPrimitiveCount': movable_count,
    'movableByNet': movable_by_net,
    'protectedNets': sorted(protected_nets),
    'releaseExistingSignals': arguments.release_existing_signals,
    'signalLayers': ['TopLayer', 'BottomLayer'],
    'groundPlaneLayers': ['Inner1', 'Inner2'],
    'preparedDsn': str(destination)
}
destination.with_suffix('.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
