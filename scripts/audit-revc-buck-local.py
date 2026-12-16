import hashlib
import json
import sys
from pathlib import Path

from revc_floorplan_geometry import MIL, LineString, Point, box, pad_shape
from shapely.ops import unary_union


directory = Path(sys.argv[1])
state_path, model_path, plan_path = (directory / name for name in ('final-native-state.json', 'final-native-model.json', 'buck-local-plan.json'))
state = json.loads(state_path.read_text())['value']
parts = json.loads(model_path.read_text())['value']['comps']
plan = json.loads(plan_path.read_text())
pads = {f'{part["des"]}.{pin["n"]}': pad_shape(pin) for part in parts for pin in part['pins']}
bottom = [line for line in state['lines'] if line['layer'] == 2]


def track(line):
    return LineString([(line[f'x{index}']*MIL, line[f'y{index}']*MIL) for index in (1, 2)])


def planned(line):
    return LineString([tuple(coordinate*MIL for coordinate in line[key]) for key in ('start', 'end')])


sense_plan = unary_union([planned(line) for line in plan['add'] if line['net'] == '+3V3' and line['width'] == 8]).buffer(.004)
sense_lines = [line for line in bottom if line['net'] == '+3V3' and line['width'] == 8 and
               (line['id'] in ('f9350c175f3e4962', '460d4bb211290c70') or sense_plan.covers(track(line)))]
sense_copper = unary_union([track(line).buffer(line['width']*MIL/2) for line in sense_lines])
protected = sense_copper.difference(pads['C23.1'].buffer(.02))
voltage_pours = [pour for pour in state['pours'] if pour['layer'] == 2 and pour['net'] == '+3V3']
power_copper = [track(line).buffer(line['width']*MIL/2) for line in bottom if line['net'] == '+3V3' and line not in sense_lines]
for pour in voltage_pours:
    shape, horizontal, vertical, width, height, angle, radius = pour['complexPolygon']['polygon']
    if shape != 'R' or angle or radius:
        raise ValueError('Unsupported output pour envelope')
    power_copper.append(box(horizontal*MIL, (vertical-height)*MIL, (horizontal+width)*MIL, vertical*MIL))
power_copper.extend(Point(via['x']*MIL, via['y']*MIL).buffer(via['diameter']*MIL/2) for via in state['vias'] if via['net'] == '+3V3')
tap_area = protected.intersection(unary_union(power_copper)).area
missing = []
for route in plan['add']:
    matched = unary_union([track(line).buffer(.004) for line in bottom if line['net'] == route['net'] and abs(line['width']-route['width']) <= .01])
    uncovered = planned(route).difference(matched).length
    if uncovered > .004:
        missing.append(dict(net=route['net'], widthMil=route['width'], uncoveredMm=uncovered))
checks = dict(plannedWidthsRealized=not missing,
              senseEndpoints=sense_copper.geom_type == 'Polygon' and all(sense_copper.intersects(pads[pin]) for pin in ('U6.6', 'C23.1')),
              noKelvinLoadTap=tap_area <= .0001,
              inputAndOutputPours=all(any(item['name'].startswith(prefix) and item['fillCount'] > 0 for item in state['pouredFillCounts'])
                                      for prefix in ('G431_BUCK_VIN', 'G431_BUCK_OUTPUT')))
report = dict(passed=all(checks.values()), checks=checks, senseLengthMm=sum(track(line).length for line in sense_lines),
              offPadKelvinTapAreaMm2=tap_area, missingCopper=missing,
              scope='C22 is the local primary output capacitor; C23 is the load-side sense capacitor. Geometry only, no thermal or transient measurement.',
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in (state_path, model_path, plan_path)})
(directory / 'final-buck-audit.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(checks, indent=2))
raise SystemExit(not report['passed'])
