import json
import math
import sys
from pathlib import Path

sys.path.insert(0, 'output/tools/python-deps')
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep

sys.path.insert(0, 'scripts')
from audit_g431_perimeter_geometry import body_shape, pad_shape


model_path, state_path, destination = map(Path, sys.argv[1:])
parts = json.loads(model_path.read_text())['value']['comps']
state = json.loads(state_path.read_text())['value']
parts_by_ref = {part['des']: part for part in parts}
resistor = parts_by_ref['R11']
bridge_pin = next(pin for pin in parts_by_ref['U2']['pins'] if pin['n'] == '8')
lower_pin = next(pin for pin in parts_by_ref['R12']['pins'] if pin['n'] == '1')
position = lambda pin: (pin['x'] * .0254, pin['y'] * .0254)
copper = [(line['net'], line['layer'], LineString([position(dict(x=line[f'x{index}'], y=line[f'y{index}'])) for index in (1, 2)])) for line in state['lines']]
copper_shapes = [(line['net'], line['layer'], line_segment.buffer(line['width'] * .0254 / 2))
                 for line, (_, _, line_segment) in zip(state['lines'], copper)]
vias = [(via['net'], Point(*position(via)).buffer(via['diameter'] * .0254 / 2)) for via in state['vias']]
center = position(resistor)
pads = [pin for part in parts if part['des'] != 'R11' for pin in part['pins']]
power_pad, sense_pad = (next(pin for pin in resistor['pins'] if pin['net'] == net) for net in ('VBUS_USB', 'USB_VBUS_SENSE'))
power_anchor = position(power_pad)
assembly = [(part, body_shape(part, part)) for part in parts if part['des'] != 'R11']
original_body = body_shape(resistor, resistor)
original_power = pad_shape(power_pad)
original_sense = pad_shape(sense_pad)
solutions = []

for side in (1, 2):
    allowed_body = prep(unary_union([shape for part, shape in assembly if part['layer'] == side or any(pin['layer'] == 12 for pin in part['pins'])]).buffer(.218))
    blocked_pads = [(pin['net'], pad_shape(pin)) for pin in pads if pin['layer'] in (side, 12)]
    prepared = {net: prep(unary_union([shape for other, shape in blocked_pads+vias if net != other] +
                                     [shape for other, layer, shape in copper_shapes if side == layer and net != other]).buffer(.159))
                for net in ('VBUS_USB', 'USB_VBUS_SENSE')}
    hole_block = prep(unary_union([shape for _, shape in vias]).buffer(.058))
    connection_shapes = [segment for net, layer, segment in copper if (net, layer) == ('VBUS_USB', side)]
    anchor_locations = set()
    for line in connection_shapes:
        sample_count = max(1, math.ceil(line.length / .085))
        for index in range(sample_count + 1):
            point = line.interpolate(index / sample_count, normalized=True).coords[0]
            for offset_x,offset_y in ((0,0),(-.45,0),(.45,0),(0,-.45),(0,.45),(-.9,0),(.9,0),(0,-.9),(0,.9),(-1.4,0),(1.4,0),(0,-1.4),(0,1.4)):
                anchor_locations.add((round(point[0]+offset_x,3),round(point[1]+offset_y,3)))
    power_rail = unary_union(connection_shapes)
    for location in anchor_locations:
            if math.dist(location, position(bridge_pin)) > 9:
                continue
            for angle in (0, 90, 180, 270):
                transform = lambda shape: translate(rotate(shape, angle, origin=power_anchor), location[0]-power_anchor[0], location[1]-power_anchor[1])
                envelope = transform(original_body)
                if allowed_body.intersects(envelope) or envelope.bounds[0] < -22.5:
                    continue
                new_power = transform(original_power)
                new_sense = transform(original_sense)
                if prepared['VBUS_USB'].intersects(new_power) or prepared['USB_VBUS_SENSE'].intersects(new_sense):
                    continue
                if hole_block.intersects(new_power) or hole_block.intersects(new_sense):
                    continue
                new_center = transform(Point(*center)).coords[0]
                signal_center = new_sense.centroid.coords[0]
                score = (sum(math.dist(signal_center, position(pin)) for pin in (bridge_pin, lower_pin))
                         + 2.3 * power_rail.distance(Point(*location)) + 2 * (side == 2))
                solutions.append((score, side, new_center, (resistor['rot'] + angle) % 360))

designs = []
for score, side, location, rotation in sorted(solutions):
    if any(side == candidate['place']['R11'][3] and math.dist(location, candidate['place']['R11'][:2]) < .28 for candidate in designs):
        continue
    designs.append(dict(place={'R11':[*location, rotation, side]}, score=round(score, 3)))

destination.write_text(json.dumps(designs[:12], indent=2)+'\n')
print(f'{len(designs)} geometry-qualified resistor poses on the existing VBUS branch')
