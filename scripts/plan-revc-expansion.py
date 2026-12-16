import argparse
import json
from pathlib import Path


parser = argparse.ArgumentParser(description='Expand the routed RevC modules without changing their local geometry')
parser.add_argument('baseline', type=Path)
parser.add_argument('mechanical', type=Path)
parser.add_argument('destination', type=Path)
args = parser.parse_args()
mil = .0254
model = json.loads((args.baseline / 'model.json').read_text())
state = json.loads((args.baseline / 'final-state.json').read_text())
mechanical = json.loads(args.mechanical.read_text())['value']
geometry = json.loads(Path('design/board-geometry.json').read_text())
vertical_cut = 14.35
horizontal_shift = (geometry['width'] - 48) / 2
vertical_shift = (geometry['height'] - 39) / 2
west = [(-vertical_cut, -18.28), (1.3, -18.28), (3.65, -16.93), (vertical_cut, -16.93)]
east = [(-vertical_cut, 19.3), (-.65, 19.3), (.9, 17.45), (2.95, 17.45), (4.65, 19.3), (vertical_cut, 19.3)]


def seam(points, vertical):
    for (first_y, first_x), (last_y, last_x) in zip(points, points[1:]):
        if vertical <= last_y:
            return first_x + (last_x - first_x) * (vertical - first_y) / (last_y - first_y)
    return points[-1][1]


def offset(horizontal, vertical):
    if abs(vertical) > vertical_cut:
        return 0, vertical_shift if vertical > 0 else -vertical_shift
    if horizontal < seam(west, vertical):
        return -horizontal_shift, 0
    if horizontal > seam(east, vertical):
        return horizontal_shift, 0
    return 0, 0


def transform_line(line):
    start = tuple(line[key] * mil for key in ('x1', 'y1'))
    finish = tuple(line[key] * mil for key in ('x2', 'y2'))
    delta_x, delta_y = (last - first for first, last in zip(start, finish))

    def point(fraction):
        return (start[0] + delta_x * fraction, start[1] + delta_y * fraction)

    cuts = {0., 1.}
    if delta_y:
        cuts.update(fraction for vertical, _ in west + east
                    if 0 < (fraction := (vertical - start[1]) / delta_y) < 1)
    for first, last in zip(sorted(cuts), sorted(cuts)[1:]):
        if abs(point((first + last) / 2)[1]) >= vertical_cut:
            continue
        for boundary in (west, east):
            signed = [horizontal - seam(boundary, vertical) for horizontal, vertical in (point(first), point(last))]
            if signed[0] * signed[1] < 0:
                cuts.add(first - signed[0] * (last - first) / (signed[1] - signed[0]))
    intervals = []
    for first, last in zip(sorted(cuts), sorted(cuts)[1:]):
        shift = offset(*point((first + last) / 2))
        if intervals and intervals[-1][2] == shift:
            intervals[-1] = intervals[-1][0], last, shift
        else:
            intervals.append((first, last, shift))
    path = []
    for first, last, shift in intervals:
        for fraction in (first, last):
            vertex = tuple(round((coordinate + expansion) / mil, 6) for coordinate, expansion in zip(point(fraction), shift))
            if not path or path[-1] != vertex:
                path.append(vertex)
    return path


def polygon(width, height):
    horizontal, vertical, bevel = width / 2, height / 2, geometry['chamfer']
    points = [(-horizontal + bevel, -vertical), (horizontal - bevel, -vertical),
              (horizontal, -vertical + bevel), (horizontal, vertical - bevel),
              (horizontal - bevel, vertical), (-horizontal + bevel, vertical),
              (-horizontal, vertical - bevel), (-horizontal, -vertical + bevel),
              (-horizontal + bevel, -vertical)]
    coordinates = [value / mil for point in points for value in point]
    return coordinates[:2] + ['L'] + coordinates[2:]


plan = dict(components=[], lines=[], vias=[], strings=[], holes=[], groundPours=[])
for part in model['value']['comps']:
    horizontal, vertical = offset(part['x'] * mil, part['y'] * mil)
    for pin in part['pins']:
        if offset(pin['x'] * mil, pin['y'] * mil) != (horizontal, vertical):
            raise SystemExit(f'Seam crosses footprint {part["des"]}.{pin["n"]}')
        pin['x'] += horizontal / mil
        pin['y'] += vertical / mil
        if pin['pad'][0] == 'POLYGON':
            coordinate = 0
            for index, value in enumerate(pin['pad'][1]):
                if isinstance(value, (int, float)):
                    pin['pad'][1][index] += (horizontal, vertical)[coordinate % 2] / mil
                    coordinate += 1
    if horizontal or vertical:
        before = [part['x'], part['y']]
        part['x'] += horizontal / mil
        part['y'] += vertical / mil
        plan['components'].append(dict(id=part['id'], ref=part['des'], before=before, after=[part['x'], part['y']]))

if state['value']['arcs']:
    raise SystemExit('Expansion requires explicit copper arc support')
lines = []
for line in state['value']['lines']:
    path = transform_line(line)
    before = [line[key] for key in ('x1', 'y1', 'x2', 'y2')]
    if len(path) != 2 or any(abs(first - last) > 1e-5 for first, last in zip(before, (*path[0], *path[-1]))):
        if line['net'] in {'BUCK_SW', 'BUCK_PG', 'HSE_CLK', 'HSE_SRC'}:
            raise SystemExit(f'Expansion changes critical local net {line["net"]}')
        plan['lines'].append(dict(id=line['id'], net=line['net'], layer=line['layer'], width=line['width'], before=before, path=path))
    for index, (start, finish) in enumerate(zip(path, path[1:])):
        lines.append(dict(line, id=line['id'] if index == 0 else f'{line["id"]}:{index}',
                          x1=start[0], y1=start[1], x2=finish[0], y2=finish[1]))
state['value']['lines'] = lines
for via in state['value']['vias']:
    horizontal, vertical = offset(via['x'] * mil, via['y'] * mil)
    if horizontal or vertical:
        before = [via['x'], via['y']]
        via['x'] += horizontal / mil
        via['y'] += vertical / mil
        plan['vias'].append(dict(id=via['id'], net=via['net'], before=before, after=[via['x'], via['y']]))

_, outline = mechanical['outline'][0]
plan['outline'] = dict(id=mechanical['outline'][0][0], before=outline, after=polygon(geometry['width'], geometry['height']))
for identifier, number, horizontal, vertical in mechanical['holes']:
    new_horizontal, new_vertical = geometry['mountingHoles'][int(number[2:]) - 1]
    region = min(state['value']['regions'], key=lambda item: abs(item['polygon'][1] - horizontal) + abs(item['polygon'][2] - vertical))
    plan['holes'].append(dict(id=identifier, region=region['id'], number=number, after=[new_horizontal / mil, new_vertical / mil],
                              keepoutRadius=geometry['mountingKeepoutDiameter'] / (2 * mil)))
    state['value']['regions'][state['value']['regions'].index(region)] = dict(region, polygon=['CIRCLE', new_horizontal / mil,
                                                                                           new_vertical / mil, plan['holes'][-1]['keepoutRadius']])
for pour in state['value']['pours']:
    if pour['net'] == 'GND':
        inset = .6 if pour['layer'] in {1, 2} else .505
        plan['groundPours'].append(dict(name=pour['pourName'], layer=pour['layer'],
                                       fill=pour['pourFillMethod'], preserve=pour['preserveSilos'],
                                       priority=pour['pourPriority'], width=pour['lineWidth'],
                                       polygon=polygon(geometry['width'] - 2 * inset, geometry['height'] - 2 * inset)))

for index, (identifier, text, horizontal, vertical, _layer) in enumerate(mechanical['strings']):
    if index < 60:
        shift = 0, vertical_shift if vertical > 0 else -vertical_shift
    else:
        shift = offset(horizontal * mil, vertical * mil)
    if any(shift):
        plan['strings'].append(dict(id=identifier, text=text, after=[horizontal + shift[0] / mil, vertical + shift[1] / mil]))

plan['targetLines'] = state['value']['lines']
plan['boardWidthMm'] = geometry['width']
for name, data in [('layout-patch', plan), ('planned-model', model), ('planned-state', state)]:
    (args.destination / f'{name}.json').write_text(json.dumps(data, separators=(',', ':')) + '\n')
print(json.dumps({name: len(items) for name, items in plan.items() if isinstance(items, list)}))
