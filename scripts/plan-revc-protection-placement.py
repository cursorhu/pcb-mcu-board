import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree


parser = argparse.ArgumentParser(description='Plan protection parts in the existing RevC layout, in mil')
parser.add_argument('model', type=Path)
parser.add_argument('state', type=Path)
parser.add_argument('library', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()


def read(path):
    return json.loads(path.read_text())


def bbox(bounds):
    return box(bounds['minX'], bounds['minY'], bounds['maxX'], bounds['maxY'])


def footprint_envelope(footprint):
    shapes = [bbox(footprint['bodyBBox']), *(bbox(pad['bbox']) for pad in footprint['pads'])]
    return unary_union(shapes).envelope


def oriented(polygon, layer, orientation):
    if layer == 2:
        polygon = scale(polygon, yfact=-1, origin=(0, 0))
    return rotate(polygon, orientation, origin=(0, 0))


def copper_pad(x, y, width, height, orientation):
    pad = box(-width / 2, -height / 2, width / 2, height / 2)
    return translate(rotate(pad, orientation, origin=(0, 0)), x, y)


model = read(args.model)['value']['comps']
state = read(args.state)['value']
geometry = read(Path('design/board-geometry.json'))
config = read(Path('design/revc-protection-circuit.json'))
library = {part['name']:part['fp'] for part in read(args.library)['value']}
supplier_names = dict(zip(
    ['C2155767', 'C20345401', 'C135061', 'C313783', 'C861352', 'C95204', 'C23352', 'C23048',
     'C22807', 'C23184', 'C25806', 'C1591', 'C1589'],
    ['TPS26600RHFR', 'ESD762DBZR', 'SMBJ24CA-13-F', 'CRCW06035K10FKEAHP', 'RT0603BRD0736K5L',
     'RT0603BRD0710KL', '0603WAF2402T5E', '0603WAF4023T5E', '0603WAF1503T5E', '0603WAF4992T5E',
     '0603WAF1183T5E', 'CL10B104KB8NNNC', 'CL10B103KB8NNNC'], strict=True))
devices = {part[0]: (library[supplier_names[part[1]]], part[4]) for part in config['devices']}
half_x, half_y = (geometry[key] / .0508 for key in ('width', 'height'))
outline = box(-half_x + 18, -half_y + 18, half_x - 18, half_y - 18)
mounting = [Point(x/.0254, y/.0254).buffer(geometry['mountingKeepoutDiameter']/.0508)
            for x, y in geometry['mountingHoles']]
bodies = {layer: list(mounting) for layer in (1, 2)}
copper = {layer: list(mounting) for layer in (1, 2)}
relocatable = {layer: [] for layer in (1, 2)}
changed_power = []
preserved = {'USB_DP', 'USB_DM', 'SW', 'BUCK_SW', 'VOS', 'BUCK_VOS', 'GND'}
part_map = {part['des']:part for part in model}
for part in model:
    layer = part['layer']
    footprint = part.get('geometry', {})
    if footprint.get('bodyBBox') and layer in bodies:
        body = translate(oriented(footprint_envelope(footprint), layer, part['rot']), part['x'], part['y'])
        for surface in (1, 2) if any(len(pin['layerIds']) > 2 for pin in footprint['pads']) else (layer,):
            bodies[surface].append(body.buffer(3))
    for pin in part['pins']:
        if not pin.get('pad'):
            continue
        if pin['pad'][0] == 'POLYGON':
            vertices = [value for value in pin['pad'][1] if isinstance(value, (int, float))]
            pad = Polygon(list(zip(vertices[::2], vertices[1::2], strict=True)))
        else:
            _, width, height = pin['pad'][:3]
            pad = copper_pad(pin['x'], pin['y'], width, height, pin['rotation'])
        for surface in (1, 2) if pin['layer'] not in (1, 2) else (pin['layer'],):
            copper[surface].append(pad.buffer(6))
for segment in state['lines']:
    layer = segment['layer']
    if segment['net'] == 'LIN_12V_IN' or (segment['net'] == 'VBUS_USB' and max(segment['x1'], segment['x2']) < -675):
        changed_power.append(segment)
        continue
    if layer in copper:
        area = LineString([(segment['x1'], segment['y1']), (segment['x2'], segment['y2'])]).buffer(segment['width']/2 + 6)
        if segment['net'] in preserved or segment['net'].startswith('USB_'):
            copper[layer].append(area)
        else:
            relocatable[layer].append((segment, area))
for via in state['vias']:
    area = Point(via['x'], via['y']).buffer(via['diameter']/2 + 6)
    for layer in copper:
        copper[layer].append(area)

placements = {}
anchors = {}
conflicts = {}
trees = {layer: STRtree([area for _, area in items]) for layer, items in relocatable.items()}


def physical_anchor(ref, number):
    pin = next(pin for pin in part_map[ref]['pins'] if pin['n'] == number)
    return pin['x'], pin['y']


def coordinate_grid(center, radius, step):
    return range(round(center - radius), round(center + radius) + 1, step)


def choose(ref, targets, allowed_layers, center, radius, step, allow_reroute=True):
    footprint, nets = devices[ref]
    best = None
    for layer in allowed_layers:
        blocked_body, blocked_copper = (prep(unary_union(group[layer])) for group in (bodies, copper))
        for orientation in (0, 90, 180, 270):
            body = oriented(footprint_envelope(footprint), layer, orientation)
            local_pads = [oriented(copper_pad(pad['x'], pad['y'], pad['width'], pad['height'], pad['rotation']), layer, orientation)
                          for pad in footprint['pads']]
            pad_copper = unary_union(local_pads)
            offsets = [(pad.centroid.x, pad.centroid.y) for pad in local_pads]
            for pos_x in coordinate_grid(center[0], radius[0], step):
                for pos_y in coordinate_grid(center[1], radius[1], step):
                    points = [(pos_x + dx, pos_y + dy) for dx, dy in offsets]
                    distance = math.dist(center, (pos_x, pos_y)) * .12
                    if layer != allowed_layers[0]:
                        distance += 12
                    for pad, point in zip(footprint['pads'], points):
                        choices = targets.get(nets.get(pad['padNumber']), ())
                        if choices:
                            distance += min(math.dist(point, target) for target in choices)
                    if best and distance >= best[0]:
                        continue
                    body_area = translate(body, pos_x, pos_y)
                    if not outline.covers(body_area) or blocked_body.intersects(body_area):
                        continue
                    combined = translate(pad_copper, pos_x, pos_y)
                    if not outline.covers(combined) or blocked_copper.intersects(combined):
                        continue
                    touched = [relocatable[layer][index][0] for index in trees[layer].query(combined, predicate='intersects')]
                    if touched and not allow_reroute:
                        continue
                    touched_nets = {track['net'] for track in touched if track['id'] not in conflicts}
                    distance += 190 * len(touched_nets) + 32 * len(touched)
                    if not best or distance < best[0]:
                        best = distance, pos_x, pos_y, orientation, layer, points, body_area, combined, touched
    if not best:
        raise SystemExit(f'No legal placement found for {ref} near {center}')
    _, pos_x, pos_y, orientation, layer, points, body, combined, touched = best
    placements[ref] = dict(x=pos_x, y=pos_y, rot=orientation, layer=layer)
    anchors[ref] = {pad['padNumber']:point for pad, point in zip(footprint['pads'], points)}
    bodies[layer].append(body.buffer(10))
    copper[layer].append(combined.buffer(8))
    conflicts.update({track['id']: track for track in touched})


usb_raw = physical_anchor('J3', 'B4A9')
usb_out = physical_anchor('C14', '1')
lin_raw = physical_anchor('J7', '4')
lin_out = physical_anchor('D3', '2')
choose('D9', {'USB_CC1': [physical_anchor('J3', 'A5')], 'USB_CC2': [physical_anchor('J3', 'B5')]},
       (1, 2), (-831, 338), (220, 180), 8, allow_reroute=False)
choose('U10', {'VBUS_RAW': [usb_raw], 'VBUS_USB': [usb_out]}, (1, 2), (-828, 145), (265, 395), 8)
choose('U11', {'LIN_12V_IN': [lin_raw], 'LIN_FUSED': [lin_out]}, (1, 2), (767, -495), (310, 300), 8)
choose('D8', {'VBUS_RAW': [usb_raw]}, (1, 2), (-968, 155), (158, 207), 10)
choose('D10', {'LIN_12V_IN': [lin_raw]}, (1, 2), (997, -470), (122, 178), 10)

for controller, prefix, supply, resistor_base, input_cap, ramp_cap in (
        ('U10', 'USB', 'VBUS_RAW', 41, 'C30', 'C31'), ('U11', 'LIN', 'LIN_12V_IN', 47, 'C32', 'C33')):
    location = placements[controller]
    layer = location['layer']
    center = (location['x'], location['y'])
    pin = anchors[controller]
    known = {f'{prefix}_EF_{suffix}': [pin[number]] for suffix, number in
             [('OV', '12'), ('UV', '10'), ('RTN', '15'), ('MODE', '13'), ('ILIM', '19'), ('SLEW', '20')]}
    known[supply] = [pin['8'], pin['9']]
    for ref in [input_cap, ramp_cap, *(f'R{index}' for index in range(resistor_base, resistor_base + 6))]:
        choose(ref, known, (layer, 3-layer), center, (184, 184), 10)
        for number, net in devices[ref][1].items():
            if net.endswith(('_OV', '_UV')):
                known[net].append(anchors[ref][number])

args.output.write_text(json.dumps(dict(place=placements, padAnchorsMil=anchors,
                                       changedPowerTracks=changed_power,
                                       requiresLocalSignalReroute=list(conflicts.values())), indent=2) + '\n')
