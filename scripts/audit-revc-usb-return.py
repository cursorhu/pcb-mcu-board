import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely import make_valid
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union


def fill_ring(source):
    points = [tuple(coordinate * .254 for coordinate in source[:2])]
    index = 2
    while index < len(source):
        item = source[index]
        if item == 'L':
            index += 1
        elif item == 'ARC':
            angle = math.radians(source[index + 1])
            finish = tuple(coordinate * .254 for coordinate in source[index + 2:index + 4])
            start_x, start_y = points[-1]
            dx, dy = finish[0] - start_x, finish[1] - start_y
            if abs(angle) > 1e-6 and math.hypot(dx, dy) > 1e-6:
                displacement = .5 / math.tan(angle / 2)
                cx = (start_x + finish[0]) / 2 - dy * displacement
                cy = (start_y + finish[1]) / 2 + dx * displacement
                radius = math.hypot(start_x - cx, start_y - cy)
                direction = math.atan2(start_y - cy, start_x - cx)
                count = max(2, math.ceil(abs(angle) / .05))
                points.extend((cx + radius * math.cos(direction + angle * step / count),
                               cy + radius * math.sin(direction + angle * step / count)) for step in range(1, count))
            points.append(finish)
            index += 4
        elif isinstance(item, (int, float)):
            points.append(tuple(coordinate * .254 for coordinate in source[index:index + 2]))
            index += 2
        else:
            raise ValueError(f'Unexpected native fill instruction {item}')
    return Polygon(points) if len(set(points)) >= 3 else Polygon()


parser = argparse.ArgumentParser(description='Measure RevC USB reference copper and return-via proximity')
parser.add_argument('state', type=Path)
parser.add_argument('pours', type=Path)
parser.add_argument('report', type=Path)
args = parser.parse_args()
spec_path = Path('design/revc-signal-integrity.json')
spec = json.loads(spec_path.read_text())
state = json.loads(args.state.read_text())['value']
pours = json.loads(args.pours.read_text())['value']['pours']
reference = {}
for layer in (15, 16):
    regions = []
    for pour in pours:
        if pour['layer'] != layer or pour['net'] != 'GND':
            continue
        for fill in pour['fills']:
            rings = [shape for contour in fill['path']['complexPolygon'] if (shape := fill_ring(contour)).area > 1e-9]
            if rings:
                regions.append(make_valid(Polygon(rings[0].exterior.coords, [shape.exterior.coords for shape in rings[1:]])))
    reference[layer] = unary_union(regions)

plane = reference[15]
plane_polygons = [plane] if plane.geom_type == 'Polygon' else [shape for shape in plane.geoms if shape.geom_type == 'Polygon']
main_plane = max(plane_polygons, key=lambda shape: shape.area)
inner1 = dict(onlyGroundPours=all(pour['net'] == 'GND' for pour in pours if pour['layer'] == 15),
              nonGroundTrackCount=sum(line['layer'] == 15 and line['net'] != 'GND' for line in state['lines']),
              mainRegionMm2=round(main_plane.area, 4), totalGroundMm2=round(plane.area, 4),
              mainRegionShare=round(main_plane.area / plane.area, 6))

def mm_line(line):
    return LineString([(line['x1'] * .0254, line['y1'] * .0254), (line['x2'] * .0254, line['y2'] * .0254)])


usb = {'USB_DP', 'USB_DM'}
trunk = [line for line in state['lines'] if line['net'] in usb and line['layer'] == 1 and
         abs(line['width'] - spec['usbPrimaryWidthMil']) <= .051 and abs(line['y1'] - line['y2']) <= .11]
trunk_paths = [unary_union([mm_line(line) for line in trunk if line['net'] == net]) for net in sorted(usb)]
if any(path.is_empty or path.bounds[3] - path.bounds[1] > .004 for path in trunk_paths):
    raise SystemExit('Expected one nominal-width horizontal USB trunk per conductor')
low, high = max(path.bounds[0] for path in trunk_paths), min(path.bounds[2] for path in trunk_paths)
if low >= high:
    raise SystemExit('Nominal-width trunks do not overlap')
trunk_width = trunk[0]['width'] * .0254
edge_gap = trunk_paths[0].distance(trunk_paths[1]) - trunk_width
corridor = box(low, min(path.bounds[1] for path in trunk_paths) - trunk_width / 2,
               high, max(path.bounds[3] for path in trunk_paths) + trunk_width / 2)
uncovered = corridor.difference(reference[15]).area
stack = {layer['layerId']: layer for layer in state['stackup']['layers']}
dielectric = next(layer for layer in stack.values() if stack[1]['zIndex'] < layer['zIndex'] < stack[15]['zIndex'])
height, thickness = dielectric['thickness'] * .0254, stack[1]['thickness'] * .0254
single_ended_approx = 87 / math.sqrt(dielectric['permittivity'] + 1.41) * math.log(5.98 * height / (.8 * trunk_width + thickness))
nominal = 2 * single_ended_approx * (1 - .48 * math.exp(-.96 * edge_gap / height))

def via_center(via):
    return Point(via['x'] * .0254, via['y'] * .0254)


returns = [via_center(via) for via in state['vias'] if via['net'] == 'GND' and
           all(region.intersection(via_center(via).buffer(via['diameter'] * .0254 / 2)).area > .01 for region in reference.values())]
transitions = [dict(net=via['net'], xMm=via_center(via).x, yMm=via_center(via).y,
                    distanceToDualPlaneReturnMm=min((via_center(via).distance(point) for point in returns), default=None))
               for via in state['vias'] if via['net'] in usb]
spans = []
for line in state['lines']:
    if line['net'] not in usb or line['layer'] not in (1, 2):
        continue
    path = mm_line(line)
    gaps = path.difference(reference[{1: 15, 2: 16}[line['layer']]])
    if gaps.length > .01:
        spans.append(dict(net=line['net'], layer=line['layer'], uncoveredCenterlineMm=gaps.length))
result = dict(usbMainCorridorHasReference=uncovered < 1e-5, mainCorridorUncoveredMm2=uncovered,
              mainCommonTrunkRangeMm=[low, high], mainCommonTrunkLengthMm=high - low,
              mainTrunkWidthMm=trunk_width, mainTrunkGapMm=edge_gap, outerToInner1Mm=height,
              approximateMainTrunkDifferentialOhms=round(nominal, 2), targetOhms=spec['usbDifferentialTargetOhms'],
              returnTransitions=transitions, returnDistancePass=len(transitions) == 4 and all(
                  item['distanceToDualPlaneReturnMm'] is not None and item['distanceToDualPlaneReturnMm'] <= spec['usbReturnStitchMaxDistanceMm'] for item in transitions),
              nonContinuousProjection=spans, manufacturerImpedanceConfirmed=False,
              scope='Native fill projection and uncoated microstrip approximation only; connector launches, slots and mask require CAM and hardware verification.',
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in (args.state, args.pours, spec_path)})
result['inner1GroundPlane'] = inner1
args.report.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
raise SystemExit(not (result['usbMainCorridorHasReference'] and result['returnDistancePass']))
