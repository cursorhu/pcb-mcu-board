import argparse
import hashlib
import html
import itertools
import json
import math
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, translate
from shapely.geometry import Point, Polygon, box


parser = argparse.ArgumentParser()
parser.add_argument('state', nargs='?', default='reports/revc-critical-state.json', type=Path)
parser.add_argument('report', nargs='?', default='reports/revc-layout-audit.json', type=Path)
parser.add_argument('--model', default='reports/revc-board-model.json', type=Path)
parser.add_argument('--board', default='output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2', type=Path)
parser.add_argument('--preview', default='output/review/revc-modular-placement.svg', type=Path)
arguments = parser.parse_args()
model_path, native_path = arguments.model, arguments.board
parts = {part['des']: part for part in json.loads(model_path.read_text())['value']['comps']}
specification = json.loads(Path('design/board-design.json').read_text())
expected = {part['ref']: part for page in specification['pages'] for part in page['components']}
mechanical = json.loads(Path('design/board-geometry.json').read_text())
width, height = mechanical['width'], mechanical['height']
board = box(-width/2, -height/2, width/2, height/2)
issues = []


def footprint_envelope(part):
    envelopes = [part['geometry']['bodyBBox']] + [pad['bbox'] for pad in part['geometry']['pads']]
    minimum_x = min(bounds['minX'] for bounds in envelopes)*.0254
    maximum_x = max(bounds['maxX'] for bounds in envelopes)*.0254
    minimum_y = min(bounds['minY'] for bounds in envelopes)*.0254
    maximum_y = max(bounds['maxY'] for bounds in envelopes)*.0254
    if part['layer'] == 2:
        minimum_y, maximum_y = -maximum_y, -minimum_y
    polygon = box(minimum_x, minimum_y, maximum_x, maximum_y)
    return translate(rotate(polygon, part['rot'], origin=(0, 0)), part['x']*.0254, part['y']*.0254)


def occupied_layers(part):
    return {1, 2} if any(len(pad['layerIds']) > 2 for pad in part['geometry']['pads']) else {part['layer']}


def pad_envelope(pin):
    pad = pin['pad']
    if pad[0] == 'POLYGON':
        if any(isinstance(value, str) and value != 'L' for value in pad[1]):
            raise ValueError(f'Unsupported polygon command: {pin["n"]}')
        coordinates = [value for value in pad[1] if isinstance(value, (int, float))]
        vertices = [(coordinates[index]*.0254, coordinates[index+1]*.0254)
                    for index in range(0, len(coordinates), 2) if isinstance(coordinates[index], (int, float))]
        return Polygon(vertices)
    horizontal, vertical = pad[1]*.0254, pad[2]*.0254
    polygon = box(-horizontal/2, -vertical/2, horizontal/2, vertical/2)
    return translate(rotate(polygon, pin['rotation'], origin=(0, 0)), pin['x']*.0254, pin['y']*.0254)


body_shapes = {reference: footprint_envelope(part) for reference, part in parts.items()}
overlaps = []
for first, second in itertools.combinations(parts, 2):
    if not occupied_layers(parts[first]) & occupied_layers(parts[second]):
        continue
    area = body_shapes[first].intersection(body_shapes[second]).area
    if area > .01:
        overlaps.append(dict(first=first, second=second, intersectionMm2=round(area, 4)))
issues.extend(dict(check='component_body_and_pad_envelope', **overlap) for overlap in overlaps)

pad_edges = []
for reference, part in parts.items():
    actual_nets = {pin['n']: pin['net'] or None for pin in part['pins']}
    target_nets = expected[reference]['nets']
    if reference.startswith(('R', 'C', 'L')) and len(actual_nets) == 2:
        matching = Counter(actual_nets.values()) == Counter(target_nets.values())
    else:
        matching = all(actual_nets.get(number) == net for number, net in target_nets.items())
    if not matching:
        issues.append(dict(check='native_pcb_pin_net', reference=reference))
    for pin in part['pins']:
        polygon = pad_envelope(pin)
        if not board.covers(polygon):
            issues.append(dict(check='pad_copper_board_edge', reference=reference, pin=pin['n']))
        pad_edges.append(dict(reference=reference, pin=pin['n'], clearanceMm=round(polygon.distance(board.boundary), 4)))

header_positions = {reference: dict(xMm=round(parts[reference]['x']*.0254, 4),
                                  yMm=round(parts[reference]['y']*.0254, 4),
                                  rotation=parts[reference]['rot'], pins=len(parts[reference]['pins']))
                    for reference in ['J11', 'J12', 'J13']}
symmetry = abs(parts['J11']['x']+parts['J12']['x'])*.0254 < .01
symmetry &= abs(parts['J11']['y']+parts['J12']['y'])*.0254 < .01
symmetry &= abs(((parts['J11']['rot']-parts['J12']['rot']) % 360)-180) < .01
symmetry &= len(parts['J11']['pins']) == len(parts['J12']['pins']) == 30
if not symmetry:
    issues.append(dict(check='gpio_header_central_symmetry'))
gpio = [pin['net'] for reference in ['J11', 'J12'] for pin in parts[reference]['pins'] if pin['net'].startswith('GPIO_')]
if len(gpio) != 54 or len(set(gpio)) != 54:
    issues.append(dict(check='gpio_54_unique', count=len(gpio)))
if any(parts[reference]['x']*.0254 < 18 for reference in ['J5', 'J7']):
    issues.append(dict(check='can_lin_ports_right_edge'))
if any(parts[reference]['x']*.0254 < 8 for reference in ['U8', 'U9']):
    issues.append(dict(check='can_lin_transceivers_right_zone'))
if parts['J13']['x']*.0254 > -18 or parts['J3']['x']*.0254 > -18:
    issues.append(dict(check='usb_and_peripheral_ports_left_edge'))
button_y = [parts[reference]['y']*.0254 for reference in ['SW1', 'SW2', 'SW3']]
if max(button_y)-min(button_y) > .01:
    issues.append(dict(check='button_row_alignment'))
if any(abs(vertical-mechanical['buttonRowY']) > .01 for vertical in button_y):
    issues.append(dict(check='button_row_geometry_parity'))
requirements = json.loads(Path('design/compact-requirements.json').read_text())
if width > requirements['maximumBoardWidth'] or height > requirements['maximumBoardHeight']:
    issues.append(dict(check='board_maximum_dimensions'))

state_path = arguments.state
snapshot = json.loads(state_path.read_text())
state = snapshot['value']
planned = snapshot.get('plannedOnly', False)
drc_counts = None if planned else dict(Counter(item['errorType'] for item in state['drc']['violations']))
physical_errors = [] if planned else [item for item in state['drc']['violations'] if item['errorType'] != 'No Connection']
if physical_errors:
    issues.append(dict(check='native_placement_drc', count=len(physical_errors)))

report = dict(date=date.today().isoformat(), revision='RevC', passed=not issues, issues=issues,
              checkedComponents=len(parts), checkedPins=len(pad_edges), boardSizeMm=[width, height],
              headerArrangement='two centrally symmetric 2x15 GPIO headers and one left-edge 2x6 peripheral header',
              headers=header_positions, gpioCount=len(set(gpio)), canLinPorts=['J5', 'J7'],
              buttonRowY=button_y[0], minimumPadCopperEdge=min(pad_edges, key=lambda item: item['clearanceMm']),
              nativeDrcCounts=drc_counts, componentEnvelopeOverlaps=overlaps,
              plannedOnly=planned, routingCompleted=not planned and not drc_counts and not state['drc']['failedItems'],
              humanVisualReview='pending_required_before_fabrication',
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                            for path in [model_path, native_path, state_path, Path('design/board-design.json')]})
arguments.report.write_text(json.dumps(report, indent=2)+'\n')

svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1500" height="760" viewBox="0 0 1500 760">',
       '<rect width="1500" height="760" fill="#f1f5f9"/>',
       f'<text x="40" y="34" font-family="sans-serif" font-size="22">RevC {width} x {height} mm — modular placement / routing review pending</text>']
scale = 12
for layer, offset, title in [(1, 345, 'TOP'), (2, 1100, 'BOTTOM (board coordinate view)')]:
    svg.append(f'<text x="{offset-300}" y="75" font-family="sans-serif" font-size="20">{title}</text>')
    svg.append(f'<rect x="{offset-width/2*scale}" y="{345-height/2*scale}" width="{width*scale}" height="{height*scale}" rx="6" fill="#ecfdf5" stroke="#0f172a" stroke-width="2"/>')
    for reference, part in parts.items():
        if layer not in occupied_layers(part):
            continue
        points=' '.join(f'{offset+horizontal*scale:.2f},{345-vertical*scale:.2f}' for horizontal, vertical in body_shapes[reference].exterior.coords)
        color='#2563eb' if part['layer'] == 1 else '#db2777'
        svg.append(f'<polygon points="{points}" fill="{color}" fill-opacity="0.13" stroke="{color}" stroke-width="0.8"><title>{html.escape(reference)} {part["x"]*.0254:.2f},{part["y"]*.0254:.2f} mm</title></polygon>')
        for pin in part['pins']:
            if pin['layer'] not in [layer, 12]:
                continue
            polygon=pad_envelope(pin)
            points=' '.join(f'{offset+horizontal*scale:.2f},{345-vertical*scale:.2f}' for horizontal, vertical in polygon.exterior.coords)
            svg.append(f'<polygon points="{points}" fill="#c08414"><title>{html.escape(reference+"."+pin["n"]+" "+pin["net"])}</title></polygon>')
        svg.append(f'<text x="{offset+part["x"]*.0254*scale:.2f}" y="{345-part["y"]*.0254*scale:.2f}" text-anchor="middle" font-family="sans-serif" font-size="9" fill="#0f172a">{html.escape(reference)}</text>')
    for horizontal, vertical in mechanical['mountingHoles']:
        svg.append(f'<circle cx="{offset+horizontal*scale}" cy="{345-vertical*scale}" r="{1.1*scale}" fill="#f8fafc" stroke="#475569"/>')
    svg.append(f'<text x="{offset-300}" y="620" font-family="sans-serif" font-size="15">J11 / J12: 2.54 mm, 54 GPIO | J13: UART / SPI / I2C</text>')
scope = 'Proposed coordinates; not applied to the native PCB.' if planned else 'Geometry exported from the native PCB.'
svg.append(f'<text x="40" y="710" font-family="sans-serif" font-size="16">{scope} Visual signoff remains open.</text></svg>')
arguments.preview.write_text('\n'.join(svg)+'\n')
print(json.dumps({key: report[key] for key in ['passed', 'issues', 'checkedComponents', 'checkedPins', 'gpioCount', 'nativeDrcCounts']}, indent=2))
raise SystemExit(bool(issues))
