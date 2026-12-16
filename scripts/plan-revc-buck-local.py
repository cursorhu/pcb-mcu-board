import json
import sys
from pathlib import Path

from revc_floorplan_geometry import MIL, LineString, Point, pad_shape
from shapely.ops import unary_union


directory = Path(sys.argv[1])
state = json.loads((directory / 'native-state.json').read_text())['value']
model = json.loads((directory / 'native-model.json').read_text())['value']['comps']
pads = {f'{part["des"]}.{pin["n"]}': pin for part in model for pin in part['pins']}
lines = {line['id']: line for line in state['lines'] if line['layer'] == 2}


def point(identity):
    pin = pads[identity]
    return tuple(pin[key] * MIL for key in ('x', 'y'))


def end(identity, index):
    return tuple(lines[identity][f'{axis}{index}'] * MIL for axis in ('x', 'y'))


obsolete = ['d6199514aea54c8d', '09b7c9954b9ca0d1', 'f4f1f3234312290f',
            '75cfe61460645421', 'fbe3e857a4477267', 'af39987a05a47199', '4b22cdb2e35a2932',
            'db87e90917298f3a', '62e17d9fcabd9dcb', 'dcc6cb88e915b677', 'c32e6458ec278662',
            'c8b4bdf5f9f1101a', '9c95358edb78ce47']
load_end = end('4b22cdb2e35a2932', 2)
sense_start = end('af39987a05a47199', 2)
output = point('C23.1')
routes = [
    ('kelvin', '+3V3', 8, [sense_start, (sense_start[0], -.2), (-15.25, -.872), (-15.422, -.872), output]),
    ('c23_load', '+3V3', 24, [output, (-13.297, output[1]), load_end]),
    ('l1_c22', '+3V3', 20, [point('L1.2'), (-19.85, 2.25), (-20.14, 1.96), (-20.14, .705),
                           (-20.445, .4), point('C22.1')]),
    ('vin', '+5V_SYS', 16, [end('c8b4bdf5f9f1101a', 1), end('c8b4bdf5f9f1101a', 2)]),
    ('switch', 'BUCK_SW', 12, [point('U6.7'), point('L1.1')]),
    ('input_return', 'GND', 16, [end('b769356f00443ff9', 1), (-10.775, 3.448), point('C21.2')]),
]
obstacles = [(identity, pin['net'], pad_shape(pin)) for identity, pin in pads.items() if pin['layer'] in [2, 12]]
for line in lines.values():
    if line['id'] not in obsolete:
        obstacles.append((line['id'], line['net'], LineString([end(line['id'], 1), end(line['id'], 2)]).buffer(line['width'] * MIL / 2)))
for via in state['vias']:
    obstacles.append((via['id'], via['net'], Point(via['x'] * MIL, via['y'] * MIL).buffer(via['diameter'] * MIL / 2)))

minimum = {}
copper = {}
additions = []
for name, net, width, points in routes:
    shape = LineString(points).buffer(width * MIL / 2)
    clearance, obstacle = min((shape.distance(other), identity) for identity, other_net, other in obstacles if net != other_net)
    minimum[name] = dict(clearanceMm=clearance, against=obstacle)
    if clearance < .1524:
        raise SystemExit(f'{name} has insufficient copper clearance: {minimum[name]}')
    copper[name] = shape
    obstacles.append((name, net, shape))
    additions.extend(dict(net=net, width=width, start=[coordinate / MIL for coordinate in first],
                          end=[coordinate / MIL for coordinate in second]) for first, second in zip(points, points[1:]))

existing_output = unary_union([shape for identity, net, shape in obstacles
                               if net == '+3V3' and identity not in ('kelvin', 'C23.1', 'f9350c175f3e4962', '460d4bb211290c70', 'U6.6')])
intersection = copper['kelvin'].intersection(existing_output)
if intersection.difference(pad_shape(pads['C23.1']).buffer(.02)).area > .0001:
    raise SystemExit('VOS contacts output power copper outside C23.1')

pours = []
for prefix, rectangle in [('G431_BUCK_OUTPUT', (-22.05, -.25, -18.45, 2.6)),
                          ('G431_BUCK_VIN', (-12.43, 1.46, -6.86, 3.1))]:
    pour = next(item for item in state['pours'] if item['pourName'].startswith(prefix))
    left, bottom, right, top = rectangle
    pours.append(dict(id=pour['primitiveId'], name=pour['pourName'], net=pour['net'], before=pour['complexPolygon']['polygon'],
                      rectangle=['R', left / MIL, top / MIL, (right - left) / MIL, (top - bottom) / MIL, 0, 0], priority=4))

(directory / 'buck-local-plan.json').write_text(json.dumps(dict(remove=[lines[identity] for identity in obsolete],
                                                               add=additions, pours=pours, minimum=minimum), indent=2) + '\n')
