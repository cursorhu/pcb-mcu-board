import json
import sys
from pathlib import Path


work = Path(__file__).parent
state = json.loads((work / 'phase2-seed-state.json').read_text())
value = state['value']
ground_x, ground_y, pa2_x, pa2_y = map(float, sys.argv[1:])
ground = (ground_x, ground_y)
pa2 = (pa2_x, pa2_y)
old_via = next(via for via in value['vias'] if via['id'] == 'a8fc074d79fad08d')
old_via.update(x=pa2_x / .0254, y=pa2_y / .0254)
removed = {'e05c6d3a987c9ec4', 'b73ec9339070d00f', 'b28572ab3e42e346', 'a6340750f3e7d549'}
value['lines'] = [line for line in value['lines'] if line['id'] not in removed]
inward = (8.66185974, -3.2973390999999994)
inner_end = (9.75151974, 12.6462409)
right_x = max(ground_x + .552, pa2_x)
top_y = ground_y + .73
escape_dx = min(ground_x - 9.0156044, -2.9445513 - ground_y)
value['vias'].append(dict(id='u1.23-gnd-escape', net='GND', x=ground_x / .0254, y=ground_y / .0254, diameter=24, drill=12))


def add(net, layer, path):
    for start, end in zip(path, path[1:]):
        if start != end:
            value['lines'].append(dict(id=f'{net}-{len(value["lines"])}', net=net, layer=layer, width=6,
                                       x1=start[0] / .0254, y1=start[1] / .0254, x2=end[0] / .0254, y2=end[1] / .0254))


add('GND', 1, [(9.0156044, -2.9445513), (9.0156044 + escape_dx, -2.9445513 - escape_dx), ground])
add('GPIO_PA2', 1, [inward, (inward[0] + inward[1] - pa2_y, pa2_y), pa2])
add('GPIO_PA2', 16, [pa2, (right_x, pa2_y + right_x - pa2_x), (right_x, top_y),
                    (inner_end[0], top_y + right_x - inner_end[0]), inner_end])
(work / 'u1-23-ground-seed-state.json').write_text(json.dumps(state))
