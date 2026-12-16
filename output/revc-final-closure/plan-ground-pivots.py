import argparse
import heapq
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely import contains_xy, make_valid
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree
import numpy as np
from pcb_drill_geometry import component_drill_envelopes


def read_value(path):
    response = json.loads(Path(path).read_text())
    if not response.get('ok'):
        raise ValueError(f'Native call failed: {path}')
    return response['value']


def fill_ring(source):
    to_mm = .254
    points = [tuple(source[index] * to_mm for index in range(2))]
    index = 2
    while index < len(source):
        if source[index] == 'L':
            index += 1
            continue
        if source[index] == 'ARC':
            angle = math.radians(source[index + 1])
            finish = tuple(source[index + shift] * to_mm for shift in (2, 3))
            start_x, start_y = points[-1]
            delta_x, delta_y = finish[0] - start_x, finish[1] - start_y
            if abs(angle) > 1e-6 and math.hypot(delta_x, delta_y) > 1e-6:
                offset = .5 / math.tan(angle / 2)
                center_x = (start_x + finish[0]) / 2 - delta_y * offset
                center_y = (start_y + finish[1]) / 2 + delta_x * offset
                radius = math.hypot(start_x - center_x, start_y - center_y)
                start_angle = math.atan2(start_y - center_y, start_x - center_x)
                steps = max(2, math.ceil(abs(angle) / .05))
                for step in range(1, steps):
                    direction = start_angle + angle * step / steps
                    points.append((center_x + radius * math.cos(direction), center_y + radius * math.sin(direction)))
            points.append(finish)
            index += 4
        else:
            points.append((source[index] * to_mm, source[index + 1] * to_mm))
            index += 2
    return Polygon(points) if len(set(points)) >= 3 else Polygon()


def pad_shape(pin):
    pad = pin['pad']
    if pad[0] == 'POLYGON':
        values = [value * .0254 for value in pad[1] if isinstance(value, (int, float))]
        return Polygon(list(zip(values[::2], values[1::2])))
    width, height = pad[1] * .0254, pad[2] * .0254
    if pad[0] == 'OVAL':
        radius = min(width, height) / 2
        stem = abs(width - height) / 2
        geometry = LineString([(-stem, 0), (stem, 0)] if width >= height else [(0, -stem), (0, stem)]).buffer(radius)
    elif pad[0] == 'ELLIPSE':
        geometry = scale(Point(0, 0).buffer(1), width / 2, height / 2)
    elif pad[0] == 'RECT':
        geometry = box(-width / 2, -height / 2, width / 2, height / 2)
    else:
        raise ValueError(f'Unsupported pad: {pad[0]}')
    return translate(rotate(geometry, pin['rotation'], origin=(0, 0)), pin['x'] * .0254, pin['y'] * .0254)


def polygons(shape):
    if shape.geom_type == 'Polygon':
        if not shape.is_empty:
            yield shape
    elif hasattr(shape, 'geoms'):
        for element in shape.geoms:
            yield from polygons(element)


parser = argparse.ArgumentParser()
parser.add_argument('state')
parser.add_argument('pours')
parser.add_argument('output')
parser.add_argument('--model', default='reports/revc-board-model.json')
parser.add_argument('--rats')
parser.add_argument('--maximum-stub-mm', type=float, default=4)
parser.add_argument('--pivot', action='append', required=True)
parser.add_argument('--place', required=True)
parser.add_argument('--relocate-mm', type=float, default=0)
parser.add_argument('--off-copper',action='store_true')
args = parser.parse_args()
state, pours, model = read_value(args.state), read_value(args.pours), read_value(args.model)['comps']
layers = {1, 2, 15, 16}
rules = json.loads(Path('design/fabrication-rules.json').read_text())
board = json.loads(Path('design/board-geometry.json').read_text())
via_radius = rules['viaDiameterMm'] / 2
via_drill_radius = rules['viaDrillMm'] / 2
grounds = []
foreign = []
smd = []


def add(net, item_layers, shape, name=None, identity=None):
    if net == 'GND':
        grounds.append((item_layers, shape, name, identity))
    else:
        foreign.append((item_layers, shape))


for part in model:
    for pin in part['pins']:
        shape = pad_shape(pin)
        pad_layers = layers if pin['layer'] == 12 else {pin['layer']}
        add(pin['net'], pad_layers, shape, f'{part["des"]}.{pin["n"]}')
        if pin['layer'] in (1, 2):
            smd.append(shape)
for line in state['lines']:
    path = [(line[f'x{index}'] * .0254, line[f'y{index}'] * .0254) for index in (1, 2)]
    add(line['net'], {line['layer']}, LineString(path).buffer(line['width'] * .0254 / 2), identity=line['id'])
for via in state['vias']:
    add(via['net'], layers, Point(via['x'] * .0254, via['y'] * .0254).buffer(via['diameter'] * .0254 / 2), identity=via['id'])
if state['arcs']:
    raise ValueError('Native copper arcs require a geometry model')
for pour in pours['pours']:
    if pour['net'] != 'GND':
        continue
    for fill in pour['fills']:
        rings = [ring for contour in fill['path']['complexPolygon'] if not (ring := fill_ring(contour)).is_empty]
        if not rings:
            continue
        region = make_valid(Polygon(rings[0].exterior.coords, [ring.exterior.coords for ring in rings[1:]]))
        for polygon in polygons(region):
            add('GND', {pour['layer']}, polygon, identity=fill['id'])

parents = list(range(len(grounds)))


def root(index):
    while parents[index] != index:
        parents[index] = parents[parents[index]]
        index = parents[index]
    return index


tree = STRtree([item[1] for item in grounds])
for index, (item_layers, shape, _, _) in enumerate(grounds):
    for other in tree.query(shape.buffer(.008), predicate='intersects'):
        if other > index and item_layers & grounds[other][0]:
            parents[root(other)] = root(index)

parts = defaultdict(list)
for index, (item_layers, shape, name, identity) in enumerate(grounds):
    parts[root(index)].append((item_layers, shape, name, identity))
pins = {name: key for key, items in parts.items() for _, _, name, _ in items if name}
by_layer = {key: {layer: unary_union([shape for item_layers, shape, _, _ in items if layer in item_layers])
                  for layer in layers} for key, items in parts.items()}
print('Ground groups by connected pad:', sorted((sorted(name for _, _, name, _ in items if name) for items in parts.values()), key=len))
if args.rats:
    rats = read_value(args.rats)
    identifiers = {pin['id']: f'{pin["reference"]}.{pin["pin"]}' for pin in rats['pins']}
    identifiers.update({identity: identity for _, _, _, identity in grounds if identity})
    identities = {identity: key for key, items in parts.items() for _, _, _, identity in items if identity}
    groups = pins | identities
    for rat in rats['ratlines']:
        if rat['net'] == 'GND':
            ends = [identifiers.get(rat[key], rat[key]) for key in ('startId', 'endId')]
            print('Native rat', ends, [groups.get(end) for end in ends])

mechanical = [Point(*position).buffer(board['mountingHoleDiameter'] / 2 + .325) for position in board['mountingHoles']]
for part in model:
    for hole in part['geometry'].get('fills', []):
        for contour in hole.get('path', []):
            if hole.get('layerId') == 12 and contour[0] == 'CIRCLE':
                horizontal, vertical, radius = contour[1:]
                rotation = math.radians(part['rot'])
                vertical *= -1 if part['layer'] == 2 else 1
                location = ((part['x'] + horizontal * math.cos(rotation) - vertical * math.sin(rotation)) * .0254,
                            (part['y'] + horizontal * math.sin(rotation) + vertical * math.cos(rotation)) * .0254)
                mechanical.append(Point(*location).buffer(radius * .0254 + .325))
keepout = unary_union([
    unary_union([shape for _, shape in foreign]).buffer(via_radius + rules['minimumCopperClearanceMm'] + .025),
    unary_union(smd).buffer(via_radius + rules['minimumViaCopperToSmdCopperMm'] + .025),
    unary_union([drill['shape'] for drill in component_drill_envelopes(model)]).buffer(via_drill_radius + .325),
    unary_union([Point(via['x'] * .0254, via['y'] * .0254) for via in state['vias']]).buffer(rules['viaDrillMm'] + .325),
    unary_union(mechanical).buffer(via_radius),
])
half_width, half_height, chamfer = board['width'] / 2, board['height'] / 2, board['chamfer']
outline = Polygon([(-half_width + chamfer, -half_height), (half_width - chamfer, -half_height),
                   (half_width, -half_height + chamfer), (half_width, half_height - chamfer),
                   (half_width - chamfer, half_height), (-half_width + chamfer, half_height),
                   (-half_width, half_height - chamfer), (-half_width, -half_height + chamfer)])
legal = outline.buffer(-via_radius - rules['minimumCopperToBoardEdgeMm'] - .025).difference(keepout)
width = .1524
route_margin = rules['minimumCopperClearanceMm'] + width / 2 + .008
blocked = {layer: unary_union([shape for item_layers, shape in foreign if layer in item_layers] + mechanical).buffer(route_margin)
           for layer in layers}
permitted = prep(outline.buffer(-rules['minimumCopperToBoardEdgeMm'] - width / 2 - .01))
main_key = max(parts, key=lambda key: sum(bool(name) for _, _, name, _ in parts[key]))
via_targets = unary_union([shape.buffer(-.10) for shape in by_layer[main_key].values()]).intersection(legal)
main = by_layer[main_key]
print('Ground plane bounds:', {layer: (shape.bounds, round(shape.area, 2)) for layer, shape in main.items()})
print('Legal/grounded via area:', legal.area, via_targets.area)
routes = []
vias = []


def body(part):
    geometry = part['geometry']
    envelopes = [geometry['bodyBBox'], *[pad['bbox'] for pad in geometry['pads']]]
    left = min(item['minX'] for item in envelopes) * .0254
    right = max(item['maxX'] for item in envelopes) * .0254
    bottom = min(item['minY'] for item in envelopes) * .0254
    top = max(item['maxY'] for item in envelopes) * .0254
    if part['layer'] == 2:
        bottom, top = -top, -bottom
    return translate(rotate(box(left, bottom, right, top), part['rot'], origin=(0, 0)),
                     part['x'] * .0254, part['y'] * .0254)


def paths_between(start, finish):
    dx, dy = finish[0] - start[0], finish[1] - start[1]
    diagonal = min(abs(dx), abs(dy))
    sign_x, sign_y = math.copysign(1, dx), math.copysign(1, dy)
    if abs(dx) >= abs(dy):
        bends = [(finish[0] - sign_x * diagonal, start[1]), (start[0] + sign_x * diagonal, finish[1])]
    else:
        bends = [(start[0], finish[1] - sign_y * diagonal), (finish[0], start[1] + sign_y * diagonal)]
    for bend in bends:
        yield [start] + ([bend] if math.dist(start, bend) > 1e-7 and math.dist(bend, finish) > 1e-7 else []) + [finish]


components = {part['des']: part for part in model}
bodies = {name: body(part) for name, part in components.items()}
all_pads = [(part['des'], pin['net'], pin['layer'], pad_shape(pin)) for part in model for pin in part['pins']]
all_copper = [(line['net'], {line['layer']}, LineString([(line[f'x{index}'] * .0254, line[f'y{index}'] * .0254)
                                                       for index in (1, 2)]).buffer(line['width'] * .0254 / 2))
              for line in state['lines']]
all_copper += [(via['net'], layers, Point(via['x'] * .0254, via['y'] * .0254).buffer(via['diameter'] * .0254 / 2)) for via in state['vias']]
placements = {}

for name in args.pivot:
    part = components[name]
    layer = part['layer']
    ground, signal = sorted(part['pins'], key=lambda pin: pin['net'] != 'GND')
    if ground['net'] != 'GND' or signal['net'] == 'GND':
        raise ValueError(f'Expected one GND and one signal terminal: {name}')
    anchor = (signal['x'] * .0254, signal['y'] * .0254)
    original_center = Point(part['x'] * .0254, part['y'] * .0254)
    original_signal = pad_shape(signal)
    original_ground = pad_shape(ground)
    if any(net == 'GND' and layer in item_layers and shape.intersects(original_ground)
           for net, item_layers, shape in all_copper):
        print('Retain attached ground copper:', name)
        continue
    local = Point(*anchor).buffer(5)
    pads = [(net, pad_layer, shape) for ref, net, pad_layer, shape in all_pads if ref != name and shape.intersects(local)]
    copper = [(net, item_layers, shape) for net, item_layers, shape in all_copper if shape.intersects(local)]
    assembly = unary_union([shape for ref, shape in bodies.items() if ref != name and shape.intersects(local)
                           and (layer == components[ref]['layer'] or any(pin['layer'] == 12 for pin in components[ref]['pins']))])
    route_blockers = unary_union([shape for net, pad_layer, shape in pads if net != 'GND' and pad_layer in (layer, 12)] +
                                 [shape for net, item_layers, shape in copper if net != 'GND' and layer in item_layers] + mechanical)
    drill_obstacles = unary_union([Point(via['x'] * .0254, via['y'] * .0254).buffer(rules['viaDrillMm'] + .308) for via in state['vias']] +
                                 [Point(via['xMm'], via['yMm']).buffer(rules['viaDrillMm'] + .308) for via in vias])
    outside = unary_union([shape for net, _, shape in copper if net != 'GND'] + [shape for net, _, shape in pads if net != 'GND'])
    potential = main[15].buffer(-.1).intersection(local).difference(unary_union([
        outside.buffer(via_radius + .160), drill_obstacles,
        unary_union([shape for _, _, shape in pads]).buffer(via_radius + .058),
        unary_union(mechanical).buffer(via_radius),
        unary_union([drill['shape'] for drill in component_drill_envelopes(model)]).buffer(via_drill_radius + .309),
    ])).intersection(outline.buffer(-via_radius - .312))
    options = []
    anchor_candidates = {(0., 0.)}
    if args.relocate_mm:
        for line in state['lines']:
            if line['net'] != signal['net'] or line['layer'] != layer:
                continue
            segment = LineString([(line[f'x{index}'] * .0254, line[f'y{index}'] * .0254) for index in (1, 2)])
            samples = max(1, math.ceil(segment.length / .15))
            for index in range(samples + 1):
                point = segment.interpolate(index / samples, normalized=True)
                offset = (point.x - anchor[0], point.y - anchor[1])
                if 0.03 < math.hypot(*offset) <= args.relocate_mm:
                    anchor_candidates.add(offset)
    if args.off_copper:
        offsets = np.arange(-args.relocate_mm, args.relocate_mm + .01, .125)
        anchor_candidates.update((float(horizontal), float(vertical)) for horizontal in offsets for vertical in offsets
                                 if math.hypot(horizontal, vertical) <= args.relocate_mm)
    signal_targets = [shape for net, item_layers, shape in copper if net == signal['net'] and layer in item_layers]
    signal_obstacles = unary_union([shape for net, item_layers, shape in copper if net != signal['net'] and layer in item_layers] +
                                   [shape for net, side, shape in pads if net != signal['net'] and side in (layer, 12)] + mechanical)
    signal_width = .2032 if signal['net'] in ('VBUS_USB', '+5V_SYS', '+5V_DUT') else .1524
    signal_blocker = prep(signal_obstacles.buffer(.157 + signal_width / 2))
    for (shift_x, shift_y), angle in ((offset, angle) for offset in sorted(anchor_candidates, key=lambda offset: math.hypot(*offset))
                                      for angle in (0, 90, -90, 180)):
        envelope = translate(rotate(bodies[name], angle, origin=anchor), shift_x, shift_y)
        if assembly.distance(envelope) < .207:
            continue
        signal_pad, ground_pad = (translate(rotate(shape, angle, origin=anchor), shift_x, shift_y)
                                  for shape in (original_signal, original_ground))
        trial_pads = ((signal['net'], signal_pad), ('GND', ground_pad))
        if any(pad.distance(shape) < .159 for net, pad in trial_pads
               for other, item_layers, shape in copper if net != other and layer in item_layers):
            continue
        if any(pad.distance(shape) < .159 for net, pad in trial_pads
               for other, side, shape in pads if net != other and side in (layer, 12)):
            continue
        if any(pad.distance(shape) < .057 for _, pad in trial_pads for _, item_layers, shape in copper if item_layers == layers):
            continue
        power_path = []
        if not any(shape.intersects(signal_pad.buffer(-.04)) for shape in signal_targets):
            if not args.off_copper:
                continue
            source_signal = signal_pad.centroid.coords[0]
            points_signal = [shape.representative_point() for shape in sorted(signal_targets, key=signal_pad.distance)[:8]]
            options_signal = [path for point in points_signal for path in paths_between(source_signal, point.coords[0])
                              if LineString(path).length < 2.4 and not signal_blocker.intersects(LineString(path))
                              and not LineString(path).intersects(ground_pad.buffer(.157 + signal_width / 2))]
            if not options_signal:
                continue
            power_path = min(options_signal, key=lambda path: LineString(path).length)
        if any(not outline.buffer(-.31).covers(pad) or pad.intersects(unary_union(mechanical)) for _, pad in trial_pads):
            continue
        source = ground_pad.centroid.coords[0]
        source_power = signal_pad.union(LineString(power_path).buffer(signal_width / 2)) if power_path else signal_pad
        targets = potential.difference(unary_union([ground_pad.buffer(via_radius + .058), source_power.buffer(via_radius + .160)]))
        blocker = prep(route_blockers.union(source_power).buffer(.236))
        axis = np.arange(-2.8, 2.81, .04)
        horizontal, vertical = np.meshgrid(source[0] + axis, source[1] + axis)
        valid = contains_xy(targets, horizontal, vertical)
        points = sorted(zip(horizontal[valid], vertical[valid]), key=lambda point: math.dist(source, point))
        center = translate(rotate(original_center, angle, origin=anchor), shift_x, shift_y)
        for candidate in points:
            if any(via['net'] != 'GND' and math.dist(candidate, (via['xMm'], via['yMm'])) < .77 for via in vias):
                continue
            for path in paths_between(source, candidate):
                centerline = LineString(path)
                if centerline.length > 2.8 or blocker.intersects(centerline) or not permitted.covers(centerline):
                    continue
                options.append((centerline.length + .45 * bool(angle) + .4 * math.hypot(shift_x, shift_y) + (LineString(power_path).length if power_path else 0),
                                center, angle, signal_pad, ground_pad, path, envelope, power_path))
                break
            else:
                continue
            break
    if not options:
        print('No qualified pivot:', name)
        continue
    _, center, angle, signal_pad, ground_pad, path, envelope, power_path = min(options, key=lambda option: option[0])
    if angle or original_center.distance(center) > 1e-6:
        placements[name] = dict(x=center.x / .0254, y=center.y / .0254, rot=(part['rot'] + angle) % 360, layer=layer)
        bodies[name] = envelope
        all_pads = [item for item in all_pads if item[0] != name]
        all_pads.extend(((name, signal['net'], layer, signal_pad), (name, 'GND', layer, ground_pad)))
    horizontal, vertical = path[-1]
    routes.append(dict(name=f'gnd-pivot-{name}', net='GND', layer=layer, widthMil=6, path=path))
    if power_path:
        routes.append(dict(name=f'relocated-{name}',net=signal['net'],layer=layer,widthMil=round(signal_width/.0254,4),path=power_path))
    vias.append(dict(name=f'gnd-pivot-via-{name}', net='GND', xMm=horizontal, yMm=vertical, diameterMil=24, drillMil=12))
    print('Ground pivot', name, angle, round(LineString(path).length, 3), path)

Path(args.place).write_text(json.dumps(dict(place=placements), indent=2) + '\n')
Path(args.output).write_text(json.dumps(dict(unit='mm', routes=routes, vias=vias), indent=2) + '\n')
raise SystemExit(0)


def stub(source, layer, new_via_targets, direct):
    pitch = .05
    prepared = prep(blocked[layer])
    safe = lambda path: not prepared.intersects(path) and permitted.covers(path)
    direct = direct.buffer(-.04)
    via = new_via_targets if layer in (1, 2) else Polygon()
    x0, y0, x1, y1 = source.bounds
    center = source.representative_point()
    origin = (center.x, center.y)
    steps = tuple((dx, dy, math.hypot(dx, dy) * pitch) for dx, dy in
                  ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)))

    def coordinate(key):
        return (origin[0] + key[0] * pitch, origin[1] + key[1] * pitch)

    starts = source.buffer(-.035)
    frontier = []
    seen = {}
    for column in range(math.floor((x0 - origin[0]) / pitch), math.ceil((x1 - origin[0]) / pitch) + 1):
        for row in range(math.floor((y0 - origin[1]) / pitch), math.ceil((y1 - origin[1]) / pitch) + 1):
            key = (column, row)
            point = Point(*coordinate(key))
            if starts.contains(point) and safe(point):
                distance = point.distance(center) * .15
                seen[key] = (distance, None)
                heapq.heappush(frontier, (distance, key))
    best = None
    via_cost = .40
    while frontier:
        cost, key = heapq.heappop(frontier)
        if cost > seen[key][0]:
            continue
        if cost > args.maximum_stub_mm or (best and cost >= best[0]):
            break
        position = coordinate(key)
        for target, has_via in ((direct, False), (via, True)):
            if contains_xy(target, *position):
                score = cost + (via_cost if has_via else 0)
                if not best or score < best[0]:
                    best = (score, key, has_via)
        for dx, dy, travel in steps:
            next_key = key[0] + dx, key[1] + dy
            next_cost = cost + travel
            if next_cost < seen.get(next_key, (math.inf,))[0] and safe(LineString([position, coordinate(next_key)])):
                seen[next_key] = (next_cost, key)
                heapq.heappush(frontier, (next_cost, next_key))
    if not best:
        print('No stub', layer, origin, len(seen), round(source.distance(via), 3), round(source.distance(direct), 3), flush=True)
        return None
    cost, key, has_via = best
    points = [coordinate(key)]
    while (key := seen[key][1]) is not None:
        points.append(coordinate(key))
    simplified = [points[-1]]
    start_index = len(points) - 1
    while start_index:
        next_index = next(index for index in range(start_index)
                          if safe(LineString([points[start_index], points[index]]))
                          and (abs(points[start_index][0] - points[index][0]) < 1e-6
                               or abs(points[start_index][1] - points[index][1]) < 1e-6
                               or abs(abs(points[start_index][0] - points[index][0]) - abs(points[start_index][1] - points[index][1])) < 1e-6))
        simplified.append(points[next_index])
        start_index = next_index
    return cost, layer, simplified, has_via


unresolved = set(pins.values()) - {main_key}
for pass_number in range(2):
    for key in sorted(unresolved):
        options = [result for layer, shape in by_layer[key].items()
                   if not shape.is_empty and (result := stub(shape, layer, via_targets, main[layer]))]
        if not options:
            continue
        _, layer, points, has_via = min(options)
        label = next(name for _, _, name, _ in parts[key] if name)
        if len(points) > 1:
            routes.append(dict(name=f'gnd-stub-{label}', net='GND', layer=layer, widthMil=6, path=points))
            main[layer] = main[layer].union(LineString(points).buffer(width / 2))
        if has_via:
            horizontal, vertical = points[-1]
            vias.append(dict(name=f'gnd-stitch-{label}', net='GND', xMm=horizontal, yMm=vertical,
                             diameterMil=round(rules['viaDiameterMm'] / .0254, 5), drillMil=round(rules['viaDrillMm'] / .0254, 5)))
            via_targets = via_targets.difference(Point(horizontal, vertical).buffer(.64))
        for connected_layer in layers:
            main[connected_layer] = main[connected_layer].union(by_layer[key][connected_layer])
        unresolved.remove(key)
        print('Ground stub', label, layer, has_via, points, flush=True)
for first in sorted(unresolved):
    for second in sorted(unresolved):
        if first >= second or root(first) == root(second):
            continue
        options = [result for layer, shape in by_layer[first].items()
                   if not shape.is_empty and not by_layer[second][layer].is_empty
                   and shape.distance(by_layer[second][layer]) < 2
                   and (result := stub(shape, layer, Polygon(), by_layer[second][layer]))]
        if not options:
            continue
        _, layer, points, _ = min(options)
        if len(points) < 2:
            continue
        names = [next(name for _, _, name, _ in parts[key] if name) for key in (first, second)]
        routes.append(dict(name='gnd-bridge-' + '-'.join(names), net='GND', layer=layer, widthMil=6, path=points))
        parents[root(second)] = root(first)
        print('Ground island bridge', names, layer, points, flush=True)
print('Unresolved ground groups:', [[name for _, _, name, _ in parts[key] if name] for key in sorted(unresolved)])
Path(args.output).write_text(json.dumps(dict(unit='mm', routes=routes, vias=vias), indent=2) + '\n')
