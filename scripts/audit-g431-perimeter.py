import argparse
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box


def pad_shape(pin):
    specification = pin['pad']
    if specification[0] == 'POLYGON':
        commands = specification[1]
        if any(isinstance(value, str) and value != 'L' for value in commands):
            raise ValueError(f'Unsupported pad polygon: {pin["n"]}')
        values = [value * .0254 for value in commands if isinstance(value, (int, float))]
        return Polygon(list(zip(values[::2], values[1::2])))
    width, height = specification[1] * .0254, specification[2] * .0254
    if specification[0] == 'ELLIPSE':
        shape = scale(Point(0, 0).buffer(1, resolution=64), width / 2, height / 2)
    elif specification[0] in ['RECT', 'OVAL']:
        shape = box(-width / 2, -height / 2, width / 2, height / 2)
    else:
        raise ValueError(f'Unsupported pad shape: {specification[0]}')
    return translate(rotate(shape, pin['rotation'], origin=(0, 0)), pin['x'] * .0254, pin['y'] * .0254)


def body_shape(part, position):
    limits = [part['geometry']['bodyBBox']] + [pad['bbox'] for pad in part['geometry']['pads']]
    bounds = {key: operation(limit[key] for limit in limits)
              for key, operation in [('minX', min), ('minY', min), ('maxX', max), ('maxY', max)]}
    shape = box(bounds['minX'] * .0254, bounds['minY'] * .0254,
                bounds['maxX'] * .0254, bounds['maxY'] * .0254)
    if position['layer'] == 2:
        shape = scale(shape, yfact=-1, origin=(0, 0))
    return translate(rotate(shape, position['rot'], origin=(0, 0)), position['x'] * .0254, position['y'] * .0254)


def occupied_layers(part):
    if any(len(pad['layerIds']) > 2 for pad in part['geometry']['pads']):
        return {1, 2}
    return {part['layer']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', default='reports/revc-board-model.json')
    parser.add_argument('--placement')
    parser.add_argument('--out', default='reports/g431-perimeter-audit.json')
    arguments = parser.parse_args()
    model_path = Path(arguments.model)
    geometry_path = Path('design/board-geometry.json')
    rules_path = Path('design/fabrication-rules.json')
    parts = {part['des']: part for part in json.loads(model_path.read_text())['value']['comps']}
    mechanical = json.loads(geometry_path.read_text())
    rules = json.loads(rules_path.read_text())
    overrides = json.loads(Path(arguments.placement).read_text())['place'] if arguments.placement else {}
    for reference, position in overrides.items():
        if reference not in parts or position['layer'] != parts[reference]['layer']:
            raise ValueError(f'Unsupported component or layer change: {reference}')
    positions = {reference: overrides.get(reference, part) for reference, part in parts.items()}
    half_width, half_height = mechanical['width'] / 2, mechanical['height'] / 2
    chamfer = mechanical['chamfer']
    board = Polygon([(-half_width + chamfer, -half_height), (half_width - chamfer, -half_height),
                     (half_width, -half_height + chamfer), (half_width, half_height - chamfer),
                     (half_width - chamfer, half_height), (-half_width + chamfer, half_height),
                     (-half_width, half_height - chamfer), (-half_width, -half_height + chamfer)])
    shapes = {reference: body_shape(part, positions[reference]) for reference, part in parts.items()}
    issues = []
    headers = {}
    for reference, edge in [('J11', 'top'), ('J12', 'bottom'), ('J13', 'left')]:
        part, position = parts[reference], positions[reference]
        center = (part['x'] * .0254, part['y'] * .0254)
        pads = [translate(rotate(pad_shape(pin), position['rot'] - part['rot'], origin=center),
                          (position['x'] - part['x']) * .0254, (position['y'] - part['y']) * .0254)
                for pin in part['pins']]
        bounds = shapes[reference].bounds
        gap = {'top': half_height - bounds[3], 'bottom': bounds[1] + half_height,
               'left': bounds[0] + half_width}[edge]
        minimum_copper = min(pad.distance(board.boundary) if board.covers(pad) else -1 for pad in pads)
        hole_clearance = min(shapes[reference].distance(Point(*center)) - mechanical['mountingKeepoutDiameter'] / 2
                             for center in mechanical['mountingHoles'])
        angle = position['rot'] % 180
        parallel = abs(angle - (90 if edge == 'left' else 0)) < .001
        headers[reference] = dict(edge=edge, centerMm=[position['x'] * .0254, position['y'] * .0254],
                                  rotation=position['rot'], envelopeEdgeGapMm=round(gap, 6),
                                  minimumCopperToBoardEdgeMm=round(minimum_copper, 6),
                                  mountingKeepoutClearanceMm=round(hole_clearance, 6), parallelToEdge=parallel)
        if not parallel or not .28 <= gap <= .32:
            issues.append(dict(check='header_edge_alignment', reference=reference))
        if minimum_copper < rules['minimumCopperToBoardEdgeMm'] or hole_clearance < .2:
            issues.append(dict(check='header_manufacturing_clearance', reference=reference))
    upper, lower = positions['J11'], positions['J12']
    symmetry_error = math.hypot(upper['x'] + lower['x'], upper['y'] + lower['y']) * .0254
    if symmetry_error > .001 or abs((upper['rot'] - lower['rot']) % 360 - 180) > .001:
        issues.append(dict(check='header_central_symmetry'))
    for first, second in itertools.combinations(parts, 2):
        if first not in headers and second not in headers:
            continue
        if occupied_layers(parts[first]) & occupied_layers(parts[second]):
            clearance = shapes[first].distance(shapes[second])
            if clearance < .2 - 1e-6:
                issues.append(dict(check='header_assembly_clearance', first=first, second=second,
                                   clearanceMm=round(clearance, 6)))
    targets = {pin['net']: (reference, pin) for reference in ['J11', 'J12']
               for pin in parts[reference]['pins'] if pin['net'].startswith('GPIO_')}
    sources = {pin['net']: pin for pin in parts['U1']['pins'] if pin['net'].startswith('GPIO_')}
    if len(targets) != 54 or set(targets) != set(sources):
        issues.append(dict(check='54_gpio_bijection'))
    airwires = []
    for net, (reference, pin) in sorted(targets.items()):
        destination = ((pin['x'] + positions[reference]['x'] - parts[reference]['x']) * .0254,
                       (pin['y'] + positions[reference]['y'] - parts[reference]['y']) * .0254)
        source = sources[net]
        airwires.append(LineString([(source['x'] * .0254, source['y'] * .0254), destination]))
    report = dict(passed=not issues, issues=issues, boardSizeMm=[mechanical['width'], mechanical['height']],
                  headers=headers, gpioCount=len(targets), symmetryErrorMm=symmetry_error,
                  gpioAirwireMetrics=dict(totalMm=round(sum(line.length for line in airwires), 6),
                                          maximumMm=round(max(line.length for line in airwires), 6),
                                          crossings=sum(first.crosses(second) for index, first in enumerate(airwires)
                                                        for second in airwires[:index])),
                  scope='Native footprint envelope, pad copper, mounting keepout, header alignment and unrouted airwire geometry',
                  humanVisualReview='pending_required_before_fabrication', fabricationReleased=False,
                  sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                                for path in [model_path, geometry_path, rules_path, Path(__file__)]})
    if arguments.placement:
        report['sourceHashes'][arguments.placement] = hashlib.sha256(Path(arguments.placement).read_bytes()).hexdigest()
    Path(arguments.out).write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    raise SystemExit(bool(issues))


if __name__ == '__main__':
    main()
