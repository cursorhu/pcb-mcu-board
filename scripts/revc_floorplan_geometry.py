import argparse
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree

from pcb_drill_geometry import component_drill_envelopes

MIL = .0254
CLEARANCE = .155
LAYER = {1: 'TopLayer', 2: 'BottomLayer', 15: 'Inner1', 16: 'Inner2'}


def pad_shape(pin):
    pad = pin['pad']
    if pad[0] == 'POLYGON':
        values = [value * MIL for value in pad[1] if isinstance(value, (int, float))]
        return Polygon(list(zip(values[::2], values[1::2])))
    width, height = [value * MIL for value in pad[1:3]]
    if pad[0] == 'ELLIPSE':
        shape = scale(Point(0, 0).buffer(1, quad_segs=12), width/2, height/2)
    elif pad[0] == 'OVAL':
        radius = min(width, height)/2
        extent = abs(width - height)/2
        shape = LineString([(-extent, 0), (extent, 0)] if width >= height else [(0, -extent), (0, extent)]).buffer(radius)
    elif pad[0] == 'RECT':
        shape = box(-width/2, -height/2, width/2, height/2)
    else:
        raise ValueError(f'Unsupported copper shape: {pad[0]}')
    return translate(rotate(shape, pin['rotation'], origin=(0, 0)), pin['x']*MIL, pin['y']*MIL)


def envelope(part):
    bounds = [part['geometry']['bodyBBox'], *(pad['bbox'] for pad in part['geometry']['pads'])]
    left, right = min(bound['minX'] for bound in bounds), max(bound['maxX'] for bound in bounds)
    bottom, top = min(bound['minY'] for bound in bounds), max(bound['maxY'] for bound in bounds)
    if part['layer'] == 2:
        bottom, top = -top, -bottom
    return translate(rotate(box(left*MIL, bottom*MIL, right*MIL, top*MIL), part['rot'], origin=(0, 0)),
                     part['x']*MIL, part['y']*MIL)


def side(part):
    return {1, 2} if any(len(pad['layerIds']) > 2 for pad in part['geometry']['pads']) else {part['layer']}


def move(part, delta):
    part['x'] += delta[0]/MIL
    part['y'] += delta[1]/MIL
    for pin in part['pins']:
        pin['x'] += delta[0]/MIL
        pin['y'] += delta[1]/MIL
        if pin['pad'][0] == 'POLYGON':
            coordinate = 0
            for index, value in enumerate(pin['pad'][1]):
                if isinstance(value, (float, int)):
                    pin['pad'][1][index] += delta[coordinate % 2]/MIL
                    coordinate += 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('model', type=Path)
    parser.add_argument('state', type=Path)
    parser.add_argument('floorplan', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    model = json.loads(args.model.read_text())
    state = json.loads(args.state.read_text())['value']
    plan = json.loads(args.floorplan.read_text())
    board = json.loads(Path('design/board-geometry.json').read_text())
    width, height = board['width'], board['height']
    outline = box(-width/2, -height/2, width/2, height/2)
    mounts = [Point(*point).buffer(board['mountingKeepoutDiameter']/2) for point in board['mountingHoles']]
    translation = {}
    regions = []
    for module in plan['modules']:
        delta = tuple(module['shiftMm'])
        for reference in module['parts'].split():
            if reference in translation:
                raise ValueError(f'Duplicate component {reference}')
            translation[reference] = delta
        for rectangle in module.get('copperZones', []):
            regions.append((box(*rectangle), delta, set(module.get('copperNets', [])), set(module.get('copperLayers', LAYER))))
    for reference, delta in plan.get('overrides', {}).items():
        translation[reference] = tuple(delta)
    parts = {part['des']: part for part in model['value']['comps']}
    net_translations = defaultdict(set)
    for reference, part in parts.items():
        delta = translation.get(reference, (0, 0))
        move(part, delta)
    reference_shapes = {reference: envelope(part) for reference, part in parts.items()}
    adjustable = plan.get('adjustable', [])
    for index, reference in enumerate(adjustable):
        shape = reference_shapes[reference]
        occupied = [other for name, other in reference_shapes.items() if name not in adjustable[index:]
                    and side(parts[name]) & side(parts[reference])]
        options = sorted(itertools.product(range(-20,21), repeat=2), key=lambda point: point[0]**2+point[1]**2)
        for horizontal, vertical in options:
            delta = (.15*horizontal, .15*vertical)
            candidate = translate(shape, *delta)
            if not outline.buffer(-.32).covers(candidate) or any(candidate.distance(other) < .121 for other in occupied + mounts):
                continue
            reference_shapes[reference] = candidate
            move(parts[reference], delta)
            translation[reference] = tuple(first + second for first, second in zip(translation.get(reference, (0,0)), delta))
            break
        else:
            raise SystemExit(f'No mechanically legal placement for {reference}')
    for reference, part in parts.items():
        for pin in part['pins']:
            net_translations[pin['net']].add(translation.get(reference, (0, 0)))
    overlaps = [(first, second, round(reference_shapes[first].distance(reference_shapes[second]), 3))
                for first, second in itertools.combinations(parts, 2)
                if side(parts[first]) & side(parts[second]) and reference_shapes[first].distance(reference_shapes[second]) < .12]
    edges = [reference for reference, shape in reference_shapes.items()
             if reference != 'J3' and not outline.covers(shape) or any(mount.intersects(shape) for mount in mounts)]
    if overlaps or edges:
        raise SystemExit(json.dumps(dict(overlaps=overlaps, edgeOrMount=edges)))
    args.destination.mkdir(parents=True, exist_ok=True)
    (args.destination/'placement.json').write_text(json.dumps(dict(place={reference: dict(x=part['x'], y=part['y'], rot=part['rot'], layer=part['layer'])
                                                                       for reference, part in parts.items() if reference in translation}), indent=2)+'\n')
    (args.destination/'model.json').write_text(json.dumps(model))
    pads = [(reference, pin, pad_shape(pin)) for reference, part in parts.items() for pin in part['pins']]
    drill_shapes = [item['shape'] for item in component_drill_envelopes(parts.values())]
    pad_index = STRtree([shape for _, _, shape in pads])
    critical = set(plan['criticalNets'])
    seed = dict(lines=[], vias=[])
    objects = []

    def append(item, category, shape, layers, delta):
        objects.append((category, item, shape, layers, delta))

    def zone(location, net, layer):
        for area, shift, nets, layers in regions:
            if (not nets or net in nets) and (layer is None or layer in layers) and area.covers(location):
                return shift
        return (0, 0)

    for line in state['lines']:
        coordinates = [(line[kx]*MIL, line[ky]*MIL) for kx, ky in [('x1', 'y1'), ('x2', 'y2')]]
        net, layer = line['net'], line['layer']
        full_net_shift = next(iter(net_translations[net])) if len(net_translations[net]) == 1 else None
        if net in ['USB_DP', 'USB_DM']:
            usb_shift = translation['U2'][0]
            coordinates = [(horizontal + usb_shift * min(1, max(0, (horizontal+22.2)/4.7)), vertical)
                           for horizontal, vertical in coordinates]
            delta = (0, 0)
        else:
            endpoint_shifts = [zone(Point(*point), net, layer) for point in coordinates]
            if full_net_shift is None and endpoint_shifts[0] != endpoint_shifts[1]:
                continue
            delta = full_net_shift if full_net_shift is not None else endpoint_shifts[0]
        coordinates = [(horizontal+delta[0], vertical+delta[1]) for horizontal, vertical in coordinates]
        candidate = dict(line, **{key: value/MIL for key, value in zip(('x1','y1','x2','y2'), (*coordinates[0], *coordinates[1]))})
        append(candidate, 'lines', LineString(coordinates).buffer(line['width']*MIL/2), {layer}, delta)
    for via in state['vias']:
        net = via['net']
        center = Point(via['x']*MIL, via['y']*MIL)
        delta = next(iter(net_translations[net])) if len(net_translations[net]) == 1 else zone(center, net, None)
        candidate = dict(via, x=via['x'] + delta[0]/MIL, y=via['y'] + delta[1]/MIL)
        append(candidate, 'vias', translate(center, *delta).buffer(via['diameter']*MIL/2), set(LAYER), delta)
    ordered = sorted(objects, key=lambda item: (item[1]['net'] not in critical, item[0] != 'vias', item[4] != (0, 0)))
    geometry_index = STRtree([item[2] for item in ordered])
    accepted = set()
    rejected = Counter()
    for index, (category, item, shape, layers, delta) in enumerate(ordered):
        net = item['net']
        margin = CLEARANCE if net not in {'USB_DM','USB_DP','HSE_CLK','HSE_SRC','BUCK_SW'} else .151
        coverage = shape.buffer(margin)
        obstruction = next((f'{reference}.{pin["n"]}' for position in pad_index.query(coverage)
                            for reference,pin,pad in [pads[position]] if (pin['layer'] == 12 or pin['layer'] in layers) and
                            shape.distance(pad) < (margin if pin['net'] != net else .050 if category == 'vias' and pin['layer'] in [1,2] else 0)), None)
        if obstruction is None and category == 'vias':
            center = Point(item['x']*MIL, item['y']*MIL)
            obstruction = next(('component drill' for hole in drill_shapes if center.distance(hole) < .455), None)
        if obstruction is None:
            for position in geometry_index.query(coverage):
                if int(position) not in accepted:
                    continue
                _, other, copper, other_layers, _ = ordered[position]
                if other['net'] != net and layers & other_layers and shape.distance(copper) < margin:
                    obstruction = other['net']
                    break
        if obstruction or any(shape.intersects(mount) for mount in mounts) or not outline.buffer(-.296).covers(shape):
            rejected[net] += 1
            continue
        accepted.add(index)
        seed[category].append(item)
    state.update(seed)
    (args.destination/'seed-state.json').write_text(json.dumps(dict(ok=True,plannedOnly=True,value=state)))
    print(json.dumps(dict(components=len(parts), moved=len(translation), seed={key:len(value) for key,value in seed.items()},
                          clearanceRemoved=dict(rejected)), indent=2))


if __name__ == '__main__':
    main()
