import argparse
import copy
import json
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('plan')
parser.add_argument('baseline')
parser.add_argument('destination')
parser.add_argument('--model', default='reports/revc-board-model.json')
parser.add_argument('--net', action='append', required=True)
arguments = parser.parse_args()
plan = json.loads(Path(arguments.plan).read_text())
state = copy.deepcopy(json.loads(Path(arguments.baseline).read_text()))
model = json.loads(Path(arguments.model).read_text())['value']['comps']
coordinates = {part['des'] + '.' + pin['n']: [pin['x'] * .0254, pin['y'] * .0254]
               for part in model for pin in part['pins']}
coordinates.update({via['name']: [via['xMm'], via['yMm']] for via in plan['vias']})
selected = set(arguments.net)
state['value']['lines'] = [line for line in state['value']['lines'] if line['net'] not in selected]
state['value']['vias'] = [via for via in state['value']['vias'] if via['net'] not in selected]
for route in plan['routes']:
    if route['net'] not in selected:
        continue
    points = [point if isinstance(point, list) else coordinates[point] for point in route['path']]
    for index, (first, last) in enumerate(zip(points, points[1:])):
        state['value']['lines'].append(dict(id=f'planned-{route["name"]}-{index}', net=route['net'],
            layer=route['layer'], width=route['widthMil'], x1=first[0] / .0254, y1=first[1] / .0254,
            x2=last[0] / .0254, y2=last[1] / .0254))
for via in plan['vias']:
    if via['net'] in selected:
        state['value']['vias'].append(dict(id='planned-' + via['name'], net=via['net'],
            x=via['xMm'] / .0254, y=via['yMm'] / .0254, diameter=via['diameterMil'], drill=via['drillMil']))
state['plannedOnly'] = True
state['nativeDrcAppliesToPlannedGeometry'] = False
Path(arguments.destination).write_text(json.dumps(state, indent=2) + '\n')
