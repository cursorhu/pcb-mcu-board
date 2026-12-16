import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

from revc_floorplan_geometry import MIL, envelope, pad_shape, side
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree


parser = argparse.ArgumentParser()
parser.add_argument('model', type=Path)
parser.add_argument('state', type=Path)
parser.add_argument('library', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()

parts = {part['des']: part for part in json.loads(args.model.read_text())['value']['comps']}
state = json.loads(args.state.read_text())['value']
connector = next(item['fg'] for item in json.loads(args.library.read_text())['value'] if item['c'] == 'C2908601')
changed = {'C3', 'C5', 'R31', 'R32', 'J5'}
replace_nets = {'SPI_CS0', 'SPI_CS1', 'SPI_CS0_MCU', 'SPI_CS1_MCU'}
protected_nets = {'USB_DP', 'USB_DM', 'BUCK_SW', 'BUCK_FB_SENSE', 'HSE_CLK', 'HSE_SRC'}
clearance = .158
layers = (1, 15, 16, 2)
board = box(-28.9, -22.9, 28.9, 22.9)


def coordinate(pin):
    return pin['x'] * MIL, pin['y'] * MIL


def line_shape(line):
    return LineString([(line['x1'] * MIL, line['y1'] * MIL), (line['x2'] * MIL, line['y2'] * MIL)]).buffer(line['width'] * MIL / 2)


def via_shape(via):
    return Point(coordinate(via)).buffer(via['diameter'] * MIL / 2)


def pad_layers(pin):
    return layers if pin['layer'] == 12 else (pin['layer'],)


def pin(reference, number):
    return next(item for item in parts[reference]['pins'] if item['n'] == number)


def pose(reference, center, angle):
    previous = parts[reference]
    geometry = connector if reference == 'J5' else previous['geometry']
    radians = math.radians(angle)
    cosine, sine = math.cos(radians), math.sin(radians)
    pads = []
    for pad in geometry['pads']:
        original = pin(reference, pad['padNumber'])
        local_x, local_y = pad['x'], pad['y']
        pads.append(dict(original, x=center[0]/MIL+local_x*cosine-local_y*sine,
                         y=center[1]/MIL+local_x*sine+local_y*cosine,
                         rotation=angle+pad['rotation'], layer=12 if len(pad['layerIds']) > 2 else 1,
                         pad=[pad['shape'], pad['width'], pad['height'], 0]))
    return dict(previous, x=center[0]/MIL, y=center[1]/MIL, rot=angle, layer=1, pins=pads, geometry=geometry)


removed = set()
old_cap_pads = [(pad, pad_shape(pad)) for ref in ('C3', 'C5') for pad in parts[ref]['pins']]
for kind, shapes in [('lines', line_shape), ('vias', via_shape)]:
    for item in state[kind]:
        if item['net'] in replace_nets or kind == 'lines' and any(
                item['layer'] == pad['layer'] and item['net'] == pad['net'] and shapes(item).intersects(shape)
                for pad, shape in old_cap_pads):
            removed.add(item['id'])


def build_index():
    entries = defaultdict(list)
    for part in parts.values():
        if part['des'] not in changed:
            for pad in part['pins']:
                for layer in pad_layers(pad):
                    entries[layer].append((pad_shape(pad), pad['net'], 'pad', part['des']))
    for part in selected.values():
        for pad in part['pins']:
            for layer in pad_layers(pad):
                entries[layer].append((pad_shape(pad), pad['net'], 'pad', part['des']))
    for line in state['lines'] + added:
        if line['id'] not in removed:
            entries[line['layer']].append((line_shape(line), line['net'], 'line', line['id']))
    for via in state['vias']:
        if via['id'] not in removed:
            for layer in layers:
                entries[layer].append((via_shape(via), via['net'], 'via', via['id']))
    return {layer: (values, STRtree([value[0] for value in values])) for layer, values in entries.items()}


def conflicts(index, shape, net, layer):
    values, tree = index[layer]
    return [values[number][1:] for number in tree.query(shape, predicate='dwithin', distance=clearance)
            if not net or values[number][1] != net]


def copper_conflicts(index, part):
    hits = {item for pad in part['pins'] for layer in pad_layers(pad)
            for item in conflicts(index, pad_shape(pad), pad['net'], layer)}
    for pad in part['pins']:
        if pad['layer'] == 12:
            continue
        values, tree = index[pad['layer']]
        hits.update(values[number][1:] for number in tree.query(pad_shape(pad), predicate='dwithin', distance=.055)
                    if values[number][2] == 'via')
    return hits


def physical(part):
    body = envelope(part)
    return board.covers(body) and all(body.distance(envelope(other)) >= .16 for other in fixed_bodies
                                     if side(part) & side(other))


def leg(points, net):
    width = 8 if net == '+3V3' else 6
    return [dict(id=f'new-{net}-{start}-{finish}', net=net, layer=1, x1=start[0]/MIL, y1=start[1]/MIL,
                 x2=finish[0]/MIL, y2=finish[1]/MIL, width=width)
            for start, finish in zip(points, points[1:]) if math.dist(start, finish) > .01]


def routed_length(lines):
    return MIL * sum(math.hypot(line['x2']-line['x1'], line['y2']-line['y1']) for line in lines)


selected = {}
added = []
nearby_mcu_pads = [(pad['net'], pad_shape(pad)) for pad in parts['U1']['pins'] if pad['net'] not in {'+3V3', 'GND'}]
escape_ids = {item['id'] for item in state['lines'] if item['layer'] == 1 and any(
    item['net'] == net and shape.distance(line_shape(item)) < .15 for net, shape in nearby_mcu_pads)}
fixed_bodies = [part for ref, part in parts.items() if ref not in changed and 1 in side(part)]
center = parts['J5']['x']*MIL, parts['J5']['y']*MIL
header_options = []
index = build_index()
for offset in range(0, 11):
    new_header = pose('J5', (center[0], center[1] + offset / 20), 90)
    header_hits = copper_conflicts(index, new_header)
    if physical(new_header) and all(kind == 'line' and net in {'CAN_H', 'CAN_L'} for net, kind, _ in header_hits):
        header_options.append((len(header_hits), offset, new_header, header_hits))
if not header_options:
    raise SystemExit('New connector footprint is not clear near the existing position')
_, _, new_header, header_hits = min(header_options, key=lambda option: option[:2])
removed.update(identifier for _, _, identifier in header_hits)
selected['J5'] = new_header
fixed_bodies.append(new_header)
metrics = {}

for ref, numbers, degrees, angles in [('C3', ('64', '63'), 135, (45,)), ('C5', ('24', '23'), -45, (225,)),
                                     ('R31', ('26',), -45, (0, 45, 90, 135, 225)),
                                     ('R32', ('92',), -135, (0, 90, 135, 180, 225))]:
    index = build_index()
    origins = [pin('U1', number) for number in numbers]
    midpoint = tuple(sum(coordinate(item)[axis] for item in origins)/len(origins) for axis in (0, 1))
    direction = math.radians(degrees)
    along = math.cos(direction), math.sin(direction)
    across = -along[1], along[0]
    candidates = []
    for outward in [step/20 for step in range(32, 115, 3)]:
        for lateral in [step/20 for step in range(-70, 73, 3)]:
            center = tuple(midpoint[axis]+outward*along[axis]+lateral*across[axis] for axis in (0, 1))
            for angle in angles:
                candidate = pose(ref, center, angle)
                pad_hits = copper_conflicts(index, candidate)
                if any(kind == 'pad' or net in protected_nets for net, kind, _ in pad_hits) or not physical(candidate):
                    continue
                paths = []
                hits = set(pad_hits)
                for origin in origins:
                    target = next(pad for pad in candidate['pins'] if pad['net'] == origin['net'])
                    start, finish = coordinate(origin), coordinate(target)
                    choices = []
                    for initial in (.65, .85, 1.05, 1.25, 1.45):
                        escape = tuple(start[axis]+initial*along[axis] for axis in (0, 1))
                        delta = tuple(finish[axis]-escape[axis] for axis in (0, 1))
                        diagonal = tuple(math.copysign(min(map(abs, delta)), value) for value in delta)
                        for bend in (tuple(escape[axis]+diagonal[axis] for axis in (0, 1)),
                                     tuple(finish[axis]-diagonal[axis] for axis in (0, 1))):
                            tracks = leg([start, escape, bend, finish], origin['net'])
                            overlap = {item for track in tracks for item in conflicts(index, line_shape(track), track['net'], 1)}
                            if any(kind == 'pad' or net in protected_nets for net, kind, _ in overlap):
                                continue
                            if any(line_shape(track).distance(pad_shape(pad)) < clearance for track in tracks
                                   for pad in candidate['pins'] if pad['net'] != track['net']):
                                continue
                            if any(line_shape(track).distance(line_shape(other)) < clearance for track in tracks for other in paths):
                                continue
                            cost = sum(6 if identifier in escape_ids or kind == 'via' else 1 for _, kind, identifier in overlap)
                            choices.append((cost, routed_length(tracks), tracks, overlap))
                    if not choices:
                        break
                    _, _, tracks, overlap = min(choices, key=lambda choice: choice[:2])
                    paths.extend(tracks)
                    hits.update(overlap)
                else:
                    disturbed = {identifier for _, _, identifier in hits}
                    score = len({net for net, _, _ in hits}) * 4 + len(disturbed)*.7 + routed_length(paths)
                    score += 10 * len(escape_ids & disturbed) + 8 * len({identifier for _, kind, identifier in hits if kind == 'via'})
                    if ref in {'R31', 'R32'}:
                        output_pad = next(pad for pad in candidate['pins'] if not pad['net'].endswith('_MCU'))
                        foreign = [item[0] for item in index[1][0] if item[2] == 'pad' and item[1] != output_pad['net']]
                        if min(Point(coordinate(output_pad)).distance(shape) for shape in foreign) < .52:
                            score += 8
                    candidates.append((score, candidate, paths, hits))
    if not candidates:
        raise SystemExit(f'No qualified placement for {ref}')
    _, candidate, paths, hits = min(candidates, key=lambda item: item[0])
    selected[ref] = candidate
    added.extend(paths)
    removed.update(identifier for _, _, identifier in hits)
    fixed_bodies.append(candidate)
    metrics[ref] = {net: round(routed_length([line for line in paths if line['net'] == net]), 3) for net in {line['net'] for line in paths}}

transaction = {
    'positions': {ref: {name: part[name] for name in ('x', 'y', 'rot', 'layer')} for ref, part in selected.items()},
    'model': list(({**parts, **selected}).values()),
    'removeLines': [line for line in state['lines'] if line['id'] in removed],
    'removeVias': [via for via in state['vias'] if via['id'] in removed],
    'addLines': added,
    'lengthMm': metrics,
}
args.output.write_text(json.dumps(transaction, indent=2) + '\n')
print(json.dumps({key: transaction[key] for key in ('positions', 'lengthMm')}, indent=2))
