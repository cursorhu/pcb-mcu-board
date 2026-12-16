import argparse
import hashlib
import json
import os
import sys
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('state')
parser.add_argument('template')
parser.add_argument('destination')
parser.add_argument('--replace-session')
parser.add_argument('--replace-net', action='append', default=[])
parser.add_argument('--select-net', action='append', default=[])
parser.add_argument('--copper-type', choices=['protect', 'normal'], default='protect')
arguments = parser.parse_args()
tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0, str(tool_root / 'free-router'))
from free_router.critical import _pcb, _splice, _tree, read_copper

state_result = json.loads(Path(arguments.state).read_text())
if not state_result.get('ok'):
    raise SystemExit('Native state invocation failed')
state = state_result['value']
if state.get('arcs'):
    raise SystemExit('Native copper arcs require explicit conversion')
if bool(arguments.replace_session) != bool(arguments.replace_net):
    parser.error('replace-session and replace-net must be supplied together')
layer_names = {1: 'TopLayer', 2: 'BottomLayer', 15: 'Inner1', 16: 'Inner2'}
copper = dict(wires=[], vias=[])
board_geometry=json.loads(Path('design/board-geometry.json').read_text())
offset_x,offset_y=board_geometry['width']/2/.0254,board_geometry['height']/2/.0254
for line in state['lines']:
    if line['net'] in arguments.replace_net:
        continue
    copper['wires'].append(dict(net=line['net'], layer=layer_names[line['layer']], width=line['width'],
                                pts=[(line['x1'] + offset_x, line['y1'] + offset_y),
                                     (line['x2'] + offset_x, line['y2'] + offset_y)], type='protect' if arguments.copper_type == 'protect' else None))
for via in state['vias']:
    if via['net'] in arguments.replace_net:
        continue
    if abs(via['diameter'] - 24) > .01 or abs(via['drill'] - 12) > .01:
        raise SystemExit('Unqualified native via dimensions')
    copper['vias'].append(dict(net=via['net'], padstack='via0', x=via['x'] + offset_x,
                               y=via['y'] + offset_y, type='protect' if arguments.copper_type == 'protect' else None))
if arguments.replace_session:
    replacement = read_copper(Path(arguments.replace_session).read_text())
    for kind, items in replacement.items():
        copper[kind].extend(item for item in items if item['net'] in arguments.replace_net)
nets = sorted({item['net'] for items in copper.values() for item in items})
if arguments.select_net:
    if set(arguments.select_net) - set(nets):
        raise SystemExit('Requested net has no copper')
    nets = sorted(set(arguments.select_net))
lines = ['(network_out']
for net in nets:
    lines.append(f'      (net {json.dumps(net)}')
    for wire in copper['wires']:
        if wire['net'] != net:
            continue
        points = ' '.join(f'{round(horizontal * 1000)} {round(vertical * 1000)}' for horizontal, vertical in wire['pts'])
        fixed = f' (type {wire["type"]})' if wire.get('type') else ''
        lines.append(f'        (wire (path {wire["layer"]} {round(wire["width"] * 1000)} {points}){fixed})')
    for via in copper['vias']:
        if via['net'] != net:
            continue
        fixed = f' (type {via["type"]})' if via.get('type') else ''
        lines.append(f'        (via via0 {round(via["x"] * 1000)} {round(via["y"] * 1000)}{fixed})')
    lines.append('      )')
lines.append('    )')
template = Path(arguments.template).read_text()
network = _pcb(_tree(template)).kids('routes')[0].kids('network_out')[0]
result = _splice(template, [(network.s, network.e, '\n'.join(lines))])
destination = Path(arguments.destination)
destination.parent.mkdir(parents=True, exist_ok=True)
if destination.exists():
    raise SystemExit('Choose a new destination')
destination.write_text(result)
sources = [Path(arguments.state), Path(arguments.template), Path(__file__)]
if arguments.replace_session:
    sources.append(Path(arguments.replace_session))
report = dict(options=vars(arguments), selectedNets=nets, nativeImportPerformed=False, fabricationReleased=False,
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources},
              sha256=hashlib.sha256(result.encode()).hexdigest())
destination.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
