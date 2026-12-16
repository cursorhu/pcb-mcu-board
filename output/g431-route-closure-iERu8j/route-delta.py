import argparse
import json
import os
import sys
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('state')
parser.add_argument('session')
parser.add_argument('output')
parser.add_argument('nets', nargs='+')
args = parser.parse_args()
tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0, str(tool_root / 'free-router'))
from free_router.critical import read_copper

state = json.loads(Path(args.state).read_text())['value']
candidate = read_copper(Path(args.session).read_text())
scope = set(args.nets)
layers = {'TopLayer': 1, 'BottomLayer': 2, 'Inner1': 15, 'Inner2': 16}
offset = (24, 19.5)
snap = lambda point: tuple(round(value, 4) for value in point)
native_point = lambda horizontal, vertical: snap((horizontal * .0254, vertical * .0254))
session_point = lambda horizontal, vertical: snap((horizontal * .0254 - offset[0], vertical * .0254 - offset[1]))


def wire_key(net, layer, width, start, end):
    return (net, layer, width, *sorted([start, end]))


old_lines = {wire_key(item['net'], item['layer'], item['width'], native_point(item['x1'], item['y1']),
                      native_point(item['x2'], item['y2'])): item['id'] for item in state['lines'] if item['net'] in scope}
old_vias = {(item['net'], native_point(item['x'], item['y'])): item['id'] for item in state['vias'] if item['net'] in scope}
lines = {wire_key(item['net'], layers[item['layer']], item['width'], session_point(*start), session_point(*end))
         for item in candidate['wires'] if item['net'] in scope for start, end in zip(item['pts'], item['pts'][1:])}
vias = {(item['net'], session_point(item['x'], item['y'])) for item in candidate['vias'] if item['net'] in scope}
adds = dict(unit='mm', routes=[], vias=[])
for net, layer, width, start, end in sorted(lines - old_lines.keys()):
    adds['routes'].append(dict(name=f'{net}-{len(adds["routes"])}', net=net, layer=layer, widthMil=width, path=[start, end]))
for net, (horizontal, vertical) in sorted(vias - old_vias.keys()):
    adds['vias'].append(dict(name=f'{net}-via-{len(adds["vias"])}', net=net, xMm=horizontal, yMm=vertical, diameterMil=24, drillMil=12))
deletes = dict(deleteLines=[dict(id=old_lines[key], net=key[0]) for key in sorted(old_lines.keys() - lines)],
               deleteVias=[dict(id=old_vias[key], net=key[0]) for key in sorted(old_vias.keys() - vias)])
Path(args.output + '-add.json').write_text(json.dumps(adds, indent=2) + '\n')
Path(args.output + '-delete.json').write_text(json.dumps(deletes, indent=2) + '\n')
print({key: len(value) for key, value in (adds | deletes).items() if isinstance(value, list)})
