import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

from revc_floorplan_geometry import LAYER, MIL


def main():
    parser = argparse.ArgumentParser()
    for name in ('state', 'model', 'baseline', 'candidate', 'before-paths', 'after-paths', 'out'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    tools = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
    sys.path.insert(0, str(tools / 'free-router'))
    from free_router.critical import read_copper

    def read(path):
        return json.loads(path.read_text())

    baseline, candidate = (read_copper(path.read_text()) for path in (args.baseline, args.candidate))
    paths_before, paths_after = (read(path) for path in (args.before_paths, args.after_paths))
    if paths_after['unconnected'] or set(paths_before['paths']) != set(paths_after['paths']):
        parser.error('Candidate must connect every baseline GPIO')
    if max(path['detour'] for path in paths_after['paths'].values()) > 1.90:
        parser.error('Candidate still has an excessive GPIO detour')
    if any(paths_after['paths'][net]['pins'] != path['pins'] for net, path in paths_before['paths'].items()):
        parser.error('GPIO endpoints changed')
    layers = {name: number for number, name in LAYER.items()}

    def primitives(copper):
        wires, vias = defaultdict(Counter), defaultdict(Counter)
        for wire in copper['wires']:
            for start, end in pairwise(wire['pts']):
                if start != end:
                    wires[wire['net']][(layers[wire['layer']], wire['width'], *sorted((tuple(start), tuple(end))))] += 1
        for via in copper['vias']:
            if via['padstack'] != 'via0':
                parser.error('Unqualified SES via')
            vias[via['net']][(via['x'], via['y'])] += 1
        return wires, vias

    old_wires, old_vias = primitives(baseline)
    new_wires, new_vias = primitives(candidate)
    nets = sorted(net for net in paths_after['paths'] if old_wires[net] != new_wires[net] or old_vias[net] != new_vias[net])
    outside_scope = set(old_wires) | set(old_vias) | set(new_wires) | set(new_vias)
    for net in outside_scope - set(nets):
        if old_wires[net] != new_wires[net] or old_vias[net] != new_vias[net]:
            parser.error(f'Non-GPIO candidate copper changed: {net}')

    board = read(Path('design/board-geometry.json'))
    offset_x, offset_y = board['width'] / (2 * MIL), board['height'] / (2 * MIL)
    native = read(args.state)['value']
    components = read(args.model)['value']['comps']
    payload = dict(nets=nets, lines=[], vias=[],
                   baselineLines=[[line[key] for key in ('id', 'net', 'layer', 'x1', 'y1', 'x2', 'y2', 'width')] for line in native['lines']],
                   baselineVias=[[via[key] for key in ('id', 'net', 'x', 'y', 'diameter', 'drill')] for via in native['vias']],
                   baselineParts=[[part[key] for key in ('des', 'id', 'x', 'y', 'rot', 'layer')] for part in components])
    for net in nets:
        for layer, width, start, end in new_wires[net].elements():
            if layer == 15:
                parser.error(f'Inner1 ground plane would be routed by {net}')
            payload['lines'].append(dict(net=net, layer=layer, width=width,
                                         x1=start[0] - offset_x, y1=start[1] - offset_y,
                                         x2=end[0] - offset_x, y2=end[1] - offset_y))
        for x_coord, y_coord in new_vias[net].elements():
            payload['vias'].append(dict(net=net, x=x_coord - offset_x, y=y_coord - offset_y))
    args.out.write_text(json.dumps(payload) + '\n')
    print(json.dumps(dict(nets=nets, newTracks=len(payload['lines']), newVias=len(payload['vias']))))


if __name__ == '__main__':
    main()
