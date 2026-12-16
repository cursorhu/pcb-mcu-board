import argparse
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree


parser = argparse.ArgumentParser()
parser.add_argument('session')
parser.add_argument('--native-rules-state', default='reports/revc-native-width-fixed-state.json')
parser.add_argument('--out', required=True)
parser.add_argument('--model', default='reports/revc-board-model.json')
parser.add_argument('--board', default='output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
arguments = parser.parse_args()
tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0, str(tool_root / 'free-router'))
from free_router.critical import read_copper

model_path = Path(arguments.model)
rules_path = Path('design/fabrication-rules.json')
board_path = Path('design/board-geometry.json')
native_path = Path(arguments.board)
model = json.loads(model_path.read_text())['value']['comps']
rules = json.loads(rules_path.read_text())
board = json.loads(board_path.read_text())
offset_x,offset_y=board['width']/2,board['height']/2
native = json.loads(Path(arguments.native_rules_state).read_text())['value']
track_rules = native['rules']['config']['Physics']['Track']
minimum_widths = {item['name']: max(layer['minValue'] for layer in track_rules[item['Track']]['form']['data'].values())
                  for item in native['netRules'] if item['type'] == 'net' and item.get('Track') not in [None, 'default']}
tolerance = .004
clearance = rules['minimumCopperClearanceMm']
via_radius = rules['viaDiameterMm'] / 2
objects = []
issues = []


def pad_shape(pin):
    pad = pin['pad']
    if pad[0] == 'POLYGON':
        values = [value * .0254 for value in pad[1] if isinstance(value, (int, float))]
        return Polygon(list(zip(values[::2], values[1::2])))
    width, height = pad[1] * .0254, pad[2] * .0254
    if pad[0] == 'ELLIPSE':
        shape = scale(Point(0, 0).buffer(1, quad_segs=32), width / 2, height / 2)
    elif pad[0] == 'OVAL':
        radius = min(width, height) / 2
        extent = abs(width - height) / 2
        shape = LineString([(-extent, 0), (extent, 0)] if width >= height else [(0, -extent), (0, extent)]).buffer(radius, quad_segs=32)
    else:
        shape = box(-width / 2, -height / 2, width / 2, height / 2)
    return translate(rotate(shape, pin['rotation'], origin=(0, 0)), pin['x'] * .0254, pin['y'] * .0254)


for part in model:
    for pin in part['pins']:
        objects.append(dict(kind='pad', identity=f'{part["des"]}.{pin["n"]}', net=pin['net'],
                            layers={1, 2, 15, 16} if pin['layer'] == 12 else {pin['layer']},
                            smd=pin['layer'] in [1, 2], shape=pad_shape(pin)))
layers = dict(TopLayer=1, BottomLayer=2, Inner1=15, Inner2=16)
copper = read_copper(Path(arguments.session).read_text())
for number, wire in enumerate(copper['wires']):
    width = wire['width'] * .0254
    required = max(rules['minimumTrackWidthMm'], minimum_widths.get(wire['net'], .127))
    if width < required - .0001:
        issues.append(dict(check='track_width', wire=number, net=wire['net'], actualMm=width, requiredMm=required))
    centerline = LineString([(horizontal * .0254 - offset_x, vertical * .0254 - offset_y) for horizontal, vertical in wire['pts']])
    objects.append(dict(kind='wire', identity=number, net=wire['net'], layers={layers[wire['layer']]},
                        shape=centerline.buffer(width / 2, quad_segs=24)))
for number, via in enumerate(copper['vias']):
    if via['padstack'] != 'via0':
        issues.append(dict(check='unqualified_padstack', via=number, padstack=via['padstack']))
    center = Point(via['x'] * .0254 - offset_x, via['y'] * .0254 - offset_y)
    objects.append(dict(kind='via', identity=number, net=via['net'], layers={1, 2, 15, 16},
                        shape=center.buffer(via_radius, quad_segs=32), center=center))

footprint_holes = defaultdict(list)
document = {}
for line in native_path.read_text().splitlines():
    if '||' not in line:
        continue
    header, payload = line.split('||', 1)
    record = json.loads(header)
    if record['type'] not in ['DOCHEAD', 'FILL']:
        continue
    data = json.loads(payload.rstrip('|'))
    if record['type'] == 'DOCHEAD':
        document = data
    elif document.get('docType') == 'FOOTPRINT' and data.get('layerId') == 12:
        footprint_holes[document['uuid']].extend(contour[1:] for contour in data['path'] if contour[0] == 'CIRCLE')
holes = [(f'MOUNT_{number}', Point(*center).buffer(board['mountingHoleDiameter'] / 2, quad_segs=32))
         for number, center in enumerate(board['mountingHoles'])]
for part in model:
    for number, (horizontal, vertical, radius) in enumerate(footprint_holes.get(part['fp'], [])):
        if part['layer'] == 2:
            vertical = -vertical
        angle = math.radians(part['rot'])
        center = ((part['x'] + horizontal * math.cos(angle) - vertical * math.sin(angle)) * .0254,
                  (part['y'] + horizontal * math.sin(angle) + vertical * math.cos(angle)) * .0254)
        holes.append((f'{part["des"]}_HOLE_{number}', Point(*center).buffer(radius * .0254, quad_segs=32)))
half_width, half_height, chamfer = board['width'] / 2, board['height'] / 2, board['chamfer']
outline = Polygon([(-half_width + chamfer, -half_height), (half_width - chamfer, -half_height),
                   (half_width, -half_height + chamfer), (half_width, half_height - chamfer),
                   (half_width - chamfer, half_height), (-half_width + chamfer, half_height),
                   (-half_width, half_height - chamfer), (-half_width, -half_height + chamfer)])
allowed = outline.buffer(-rules['minimumCopperToBoardEdgeMm'] + tolerance)
spatial_index = STRtree([item['shape'] for item in objects])
for number, item in enumerate(objects):
    if item['kind'] == 'pad':
        continue
    if not allowed.covers(item['shape']):
        issues.append(dict(check='copper_to_board_edge', kind=item['kind'], identity=item['identity'], net=item['net']))
    for name, hole in holes:
        distance = item['shape'].distance(hole)
        if distance < .3 - tolerance:
            issues.append(dict(check='copper_to_mechanical_hole', kind=item['kind'], identity=item['identity'],
                               net=item['net'], hole=name, actualMm=round(distance, 6), requiredMm=.3))
    for other_number in spatial_index.query(item['shape'].buffer(clearance + .06)):
        other = objects[other_number]
        if other['kind'] != 'pad' and other_number <= number:
            continue
        if item['kind'] == other['kind'] == 'via':
            drill_gap = item['center'].distance(other['center']) - rules['viaDrillMm']
            if drill_gap < .3 - .0001:
                issues.append(dict(check='via_drill_spacing', first=item['identity'], second=other['identity'],
                                   net=item['net'], otherNet=other['net'], actualMm=round(drill_gap, 6), requiredMm=.3))
        if not item['layers'] & other['layers'] or item['net'] == other['net']:
            continue
        distance = item['shape'].distance(other['shape'])
        if distance < clearance - tolerance:
            issues.append(dict(check='foreign_copper_clearance', firstKind=item['kind'], first=item['identity'],
                               secondKind=other['kind'], second=other['identity'], net=item['net'], otherNet=other['net'],
                               layers=sorted(item['layers'] & other['layers']), actualMm=round(distance, 6), requiredMm=clearance))
sources = [Path(arguments.session), model_path, rules_path, board_path, native_path, Path(arguments.native_rules_state), Path(__file__)]
report = dict(passed=not issues, session=arguments.session, wires=len(copper['wires']), vias=len(copper['vias']),
              issueCounts=dict(Counter(issue['check'] for issue in issues)), issues=issues,
              modelQuantizationToleranceMm=tolerance, nativeDrcRequired=True, fabricationReleased=False,
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources})
Path(arguments.out).write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({key: value for key, value in report.items() if key != 'issues'}, indent=2))
raise SystemExit(bool(issues))
