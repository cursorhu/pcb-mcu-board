import argparse
import json
import math
from pathlib import Path

from revc_floorplan_geometry import MIL, Point, Polygon, box, envelope, pad_shape, side
from shapely.affinity import rotate, translate


parser = argparse.ArgumentParser()
parser.add_argument('model', type=Path)
parser.add_argument('inventory', type=Path)
parser.add_argument('destination', type=Path)
args = parser.parse_args()
parts = {part['des']: part for part in json.loads(args.model.read_text())['value']['comps']}
inventory = json.loads(args.inventory.read_text())['value']
mechanical = json.loads(Path('design/board-geometry.json').read_text())
width, height, corner = mechanical['width'] / 2, mechanical['height'] / 2, mechanical['chamfer']
outline = Polygon([(-width+corner, -height), (width-corner, -height), (width, -height+corner),
                   (width, height-corner), (width-corner, height), (-width+corner, height),
                   (-width, height-corner), (-width, -height+corner)]).buffer(-.2)
bodies = {name: envelope(part) for name, part in parts.items()}
reserved = {layer: [Point(*center).buffer(mechanical['mountingKeepoutDiameter'] / 2) for center in mechanical['mountingHoles']]
            for layer in (3, 4)}
for name, part in parts.items():
    for layer in side(part):
        reserved[layer+2].append(bodies[name].buffer(.15))
    for pin in part['pins']:
        for layer in ((3, 4) if pin['layer'] == 12 else (pin['layer']+2,)):
            reserved[layer].append(pad_shape(pin).buffer(.20))


def text_box(text, size, horizontal, vertical, angle=0):
    half_width = (.68 * len(text) * size + .16) / 2
    half_height = (size + .16) / 2
    return translate(rotate(box(-half_width, -half_height, half_width, half_height), angle, origin=(0, 0)), horizontal, vertical)


def available(shape, layer):
    return outline.covers(shape) and not any(shape.intersects(obstacle) for obstacle in reserved[layer])


strings = inventory['strings']
legend_names = {label['text'] for label in strings if label['layer'] == 4 and label['text'].split()[0].isdigit()} | {'J13 3V3 IO'}
interface_labels = {'SWD/JTAG': 'J1', 'LIN': 'J7', 'PWR': 'D7', 'RUN': 'D1'}
titles = {'Designed by cursorhu': 'Designed by cursorhu', 'MCU 58x46': 'MCU RevC 58x46', 'MCU RevC 58x46': 'MCU RevC 58x46'}
string_moves = []
legend = sorted((label for label in strings if label['layer'] == 4 and label['text'] in legend_names),
                key=lambda label: int(label['text'].split()[0]) if label['text'] != 'J13 3V3 IO' else 0)
for label in strings:
    if label in legend or label['text'] in interface_labels or label['text'] in titles:
        continue
    reserved[label['layer']].append(text_box(label['text'], label['fontSize'] * MIL, label['x'] * MIL, label['y'] * MIL, label['rotation']))

legend_rows = [([legend[0]], 1.4)] + [(legend[index:index+2], .0) for index in range(1, len(legend), 2)]
legend_locations = []
for origin_x, origin_y in sorted(((horizontal/2, vertical/2) for horizontal in range(-44, 42) for vertical in range(-38, 40)),
                                 key=lambda point: (point[0]+20)**2 + (point[1]+6)**2):
    trial = [(label, origin_x + (0 if row == 0 else (-2.25, 2.25)[column]), origin_y - row * 1.02 + offset)
             for row, (labels, offset) in enumerate(legend_rows) for column, label in enumerate(labels)]
    shapes = [text_box(label['text'], .8, horizontal, vertical) for label, horizontal, vertical in trial]
    if all(available(shape, 4) for shape in shapes):
        legend_locations = trial
        reserved[4].extend(shapes)
        break
if not legend_locations:
    raise SystemExit('No clear region for the bottom J13 pin legend')
for label, horizontal, vertical in legend_locations:
    string_moves.append(dict(id=label['primitiveId'], text=label['text'], x=horizontal/MIL, y=vertical/MIL, mirror=False))


def nearby(name, text, layer, size, reach):
    left, bottom, right, top = bodies[name].bounds
    center_x, center_y = (left + right) / 2, (bottom + top) / 2
    candidates = []
    for rotation in (0, 90):
        extent = text_box(text, size, 0, 0, rotation).bounds
        for step in range(round(reach / .2) + 1):
            offset = step * .2 + .04
            for index in range(-round(reach/.2), round(reach/.2)+1):
                delta = index * .2
                for direction, (horizontal, vertical) in enumerate(((center_x+delta, top+extent[3]+.15+offset),
                        (right+extent[2]+.15+offset, center_y+delta), (center_x+delta, bottom-extent[3]-.15-offset),
                        (left-extent[2]-.15-offset, center_y+delta))):
                    candidates.append((offset + abs(delta)*.8 + rotation/250 + direction*.015, rotation, horizontal, vertical))
    for _, rotation, horizontal, vertical in sorted(candidates):
        shape = text_box(text, size, horizontal, vertical, rotation)
        if available(shape, layer):
            reserved[layer].append(shape)
            return dict(x=horizontal/MIL, y=vertical/MIL, rotation=rotation)
    return None


for label in strings:
    text = label['text']
    if text in interface_labels:
        location = nearby(interface_labels[text], text, label['layer'], .8, 3)
        if not location:
            raise SystemExit(f'No clear region for {text}')
        string_moves.append(dict(id=label['primitiveId'], text=text, mirror=False, **location))
    if text in titles:
        text_size = label['fontSize'] * MIL
        anchor = 13 if text.startswith('MCU') else 14.2
        for horizontal, vertical in sorted(((column/2, row/2) for column in range(-48, 49) for row in range(-39, 36)),
                                           key=lambda point: (point[0]-8)**2 + (point[1]-anchor)**2):
            shape = text_box(titles[text], text_size, horizontal, vertical)
            if available(shape, 4):
                reserved[4].append(shape)
                string_moves.append(dict(id=label['primitiveId'], text=text, newText=titles[text], mirror=False,
                                         x=horizontal/MIL, y=vertical/MIL))
                break
        else:
            raise SystemExit(f'No clear region for {text}')

designators = {attr['value']: attr for attr in inventory['attributes'] if attr['key'] == 'Designator'}
if set(designators) != set(parts):
    raise SystemExit('Unexpected designator inventory')
attribute_moves = []
for name, attr in sorted(designators.items(), key=lambda item: (item[0][0] not in 'JULDS', item[0])):
    location = nearby(name, name, attr['layer'], .8, 2.8) or nearby(name, name, attr['layer'], .8, 5)
    if location is None:
        raise SystemExit(f'No clear designator placement for {name}')
    attribute_moves.append(dict(id=attr['primitiveId'], name=name, **location))

args.destination.write_text(json.dumps(dict(attributes=attribute_moves, strings=string_moves), indent=2) + '\n')
