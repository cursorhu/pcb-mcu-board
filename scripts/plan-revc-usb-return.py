import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from pcb_drill_geometry import component_drill_envelopes


parser = argparse.ArgumentParser(description='Plan the RevC USB trunk and nearby ground returns')
parser.add_argument('state', type=Path)
parser.add_argument('model', type=Path)
parser.add_argument('destination', type=Path)
args = parser.parse_args()
spec = json.loads(Path('design/revc-signal-integrity.json').read_text())
rules = json.loads(Path('design/fabrication-rules.json').read_text())
geometry = json.loads(Path('design/board-geometry.json').read_text())
native = json.loads(args.state.read_text())
state = native['value']
model = json.loads(args.model.read_text())['value']['comps']
mil = .0254
usb = {'USB_DP', 'USB_DM'}
radius = rules['viaDiameterMm'] / 2
clearance = rules['minimumCopperClearanceMm']
drill_radius = rules['viaDrillMm'] / 2
foreign = []
for line in state['lines']:
    if line['net'] != 'GND':
        foreign.append(LineString([(line['x1'] * mil, line['y1'] * mil), (line['x2'] * mil, line['y2'] * mil)]).buffer(line['width'] * mil / 2))
for via in state['vias']:
    if via['net'] != 'GND':
        foreign.append(Point(via['x'] * mil, via['y'] * mil).buffer(via['diameter'] * mil / 2))
for part in model:
    for pin in part['pins']:
        pad = pin['pad']
        if pad[0] == 'POLYGON':
            values = [value * mil for value in pad[1] if isinstance(value, (int, float))]
            shape = Polygon(list(zip(values[::2], values[1::2])))
        else:
            horizontal, vertical = pad[1] * mil / 2, pad[2] * mil / 2
            center = Point(0, 0)
            shape = scale(center.buffer(1, quad_segs=32), horizontal, vertical) if pad[0] == 'ELLIPSE' else box(-horizontal, -vertical, horizontal, vertical)
            shape = translate(rotate(shape, pin['rotation'], origin=(0, 0)), pin['x'] * mil, pin['y'] * mil)
        foreign.append(shape)
blocked = unary_union(foreign).buffer(radius + clearance + .01)
drills = unary_union([item['shape'] for item in component_drill_envelopes(model)] +
                     [Point(via['x'] * mil, via['y'] * mil).buffer(via['drill'] * mil / 2) for via in state['vias']])
blocked = blocked.union(drills.buffer(drill_radius + .31))
for x, y in geometry['mountingHoles']:
    blocked = blocked.union(Point(x, y).buffer(geometry['mountingKeepoutDiameter'] / 2 + radius))

targets = [via for via in state['vias'] if via['net'] in usb]
if len(targets) != 4:
    raise SystemExit('Expected two USB transitions per conductor')
return_vias = []
target_limit = spec['usbReturnStitchMaxDistanceMm']
for target in sorted(targets, key=lambda item: item['y']):
    x, y = target['x'] * mil, target['y'] * mil
    if any(math.dist((x, y), (via['xMm'], via['yMm'])) <= target_limit for via in return_vias):
        continue
    choices = []
    for horizontal in range(round((x - target_limit) * 40), round((x + target_limit) * 40) + 1):
        for vertical in range(round((y - target_limit) * 40), round((y + target_limit) * 40) + 1):
            point = Point(horizontal / 40, vertical / 40)
            distance = point.distance(Point(x, y))
            if not .78 <= distance <= target_limit or blocked.covers(point):
                continue
            if min(geometry['width'] / 2 - abs(point.x), geometry['height'] / 2 - abs(point.y)) < radius + clearance:
                continue
            score = distance - .2 * min(.5, point.distance(blocked))
            choices.append((score, point.x, point.y))
    if not choices:
        raise SystemExit(f'No safe reference via close to {target["id"]}')
    _, horizontal, vertical = min(choices)
    return_vias.append(dict(name=f'USB-return-{len(return_vias) + 1}', net='GND', xMm=horizontal, yMm=vertical,
                            diameterMil=24, drillMil=12))
    blocked = blocked.union(Point(horizontal, vertical).buffer(2 * radius + clearance + .01))

low, high = spec['usbMainCoupledSectionMm']
routes = []
remove = []
for net in sorted(usb):
    candidates = [line for line in state['lines'] if line['layer'] == 1 and line['net'] == net and
                  min(line['x1'], line['x2']) * mil < low and max(line['x1'], line['x2']) * mil > high and
                  abs(line['y1'] - line['y2']) * mil < .01]
    if len(candidates) != 1:
        raise SystemExit(f'Expected one parallel trunk for {net}')
    line = candidates[0]
    start, finish = sorted([(line['x1'] * mil, line['y1'] * mil), (line['x2'] * mil, line['y2'] * mil)])
    vertices = [start, *[(x, start[1] + (finish[1] - start[1]) * (x - start[0]) / (finish[0] - start[0])) for x in (low, high)], finish]
    for index, (first, second) in enumerate(zip(vertices, vertices[1:])):
        width = spec['usbPrimaryWidthMil'] if index == 1 else line['width']
        routes.append(dict(name=f'{net}-trunk-{index + 1}', net=net, layer=1, widthMil=width, path=[first, second]))
    remove.append(dict(id=line['id'], net=net))

deletions = dict(deleteLines=remove, deleteVias=[])
additions = dict(routes=routes, vias=return_vias)
state['lines'] = [line for line in state['lines'] if line['id'] not in {item['id'] for item in remove}]
for route in routes:
    first, second = route['path']
    state['lines'].append(dict(id=route['name'], net=route['net'], layer=route['layer'], width=route['widthMil'],
                               x1=first[0] / mil, y1=first[1] / mil, x2=second[0] / mil, y2=second[1] / mil))
for via in return_vias:
    state['vias'].append(dict(id=via['name'], net=via['net'], x=via['xMm'] / mil, y=via['yMm'] / mil, diameter=24, drill=12))
for name, data in [('usb-return-delete', deletions), ('usb-return-add', additions), ('usb-return-planned-state', native)]:
    (args.destination / f'{name}.json').write_text(json.dumps(data, separators=(',', ':')) + '\n')
