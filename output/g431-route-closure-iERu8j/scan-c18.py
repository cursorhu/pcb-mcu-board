import importlib.util
import json
import os
import runpy
import sys
from pathlib import Path

import numpy as np
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

work = Path(sys.argv[1])
layer = int(sys.argv[2])
state = json.loads((work / 'c18-v3-state.json').read_text())['value']
model = json.loads((work / 'c18-v3-model.json').read_text())['value']['comps']
original = json.loads(Path('reports/g431-u2-up-model.json').read_text())['value']['comps']
module_path = Path('scripts/audit-g431-perimeter.py')
namespace = runpy.run_path(str(module_path))
body_shape, pad_shape, occupied_layers = (namespace[name] for name in ('body_shape', 'pad_shape', 'occupied_layers'))
part = next(part for part in (model if layer == 1 else original) if part['des'] == 'C18')
search = box(-20, -4.0, -9.0, 7.4)
occupied = unary_union([shape for other in model if other['des'] != 'C18' and layer in occupied_layers(other)
                        and (shape := body_shape(other, other)).distance(search) < 2.0]).buffer(.15)
objects = [(pin['net'], shape) for other in model if other['des'] != 'C18' for pin in other['pins'] if pin['layer'] in [layer, 12]
           and (shape := pad_shape(pin)).distance(search) < 2.0]
objects += [(line['net'], shape) for line in state['lines'] if line['layer'] == layer
            and (shape := LineString([(line['x1'] * .0254, line['y1'] * .0254), (line['x2'] * .0254, line['y2'] * .0254)]).buffer(line['width'] * .0254 / 2)).distance(search) < 2.0]
objects += [(via['net'], shape) for via in state['vias']
            if (shape := Point(via['x'] * .0254, via['y'] * .0254).buffer(.3048)).distance(search) < 2.0]
nets = {pin['net'] for pin in part['pins']}
blocked = {net: unary_union([shape for name, shape in objects if name != net]).buffer(.163) for net in nets}
existing = {net: unary_union([shape for name, shape in objects if name == net]) for net in nets}
via_guard = unary_union([shape for via in state['vias']
                         if (shape := Point(via['x'] * .0254, via['y'] * .0254).buffer(.366)).distance(search) < 2.0])
local_pad = {pin['net']: translate(pad_shape(pin), -part['x'] * .0254, -part['y'] * .0254) for pin in part['pins']}
local_body = translate(body_shape(part, part), -part['x'] * .0254, -part['y'] * .0254)
results = []
for heading in (0, 90, 180, 270):
    pads = {net: rotate(shape, heading - part['rot'], origin=(0, 0)) for net, shape in local_pad.items()}
    body = rotate(local_body, heading - part['rot'], origin=(0, 0))
    for horizontal in np.arange(-19.5, -9.2, .05):
        for vertical in np.arange(-3.5, 7.25, .05):
            if occupied.intersects(translate(body, horizontal, vertical)):
                continue
            moved = {net: translate(shape, horizontal, vertical) for net, shape in pads.items()}
            if any(blocked[net].intersects(shape) or via_guard.intersects(shape) for net, shape in moved.items()):
                continue
            distance = {net: existing[net].distance(shape) for net, shape in moved.items()}
            input_distance = Point(-13.65, 2.25).distance(moved['VBUS_USB'])
            score = distance['VBUS_USB'] * 1.8 + distance['GND'] * .8 + input_distance * .2
            results.append((score, round(horizontal, 3), round(vertical, 3), heading, distance))
for item in sorted(results)[:50]:
    print(item)
