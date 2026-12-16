import ast
import heapq
import json
import math
import sys
from pathlib import Path

sys.path[:0] = ['scripts', 'output/tools/python-deps']
import numpy as np
from shapely import contains_xy
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from pcb_drill_geometry import component_drill_envelopes


work = Path(__file__).parent
state = json.loads((work / 'baseline-state.json').read_text())
parts = json.loads((work / 'baseline-model.json').read_text())['value']['comps']
source = ast.parse(Path('scripts/audit-revc-session-geometry.py').read_text())
pad_function = next(node for node in source.body if isinstance(node, ast.FunctionDef) and node.name == 'pad_shape')
exec(compile(ast.Module(body=[pad_function], type_ignores=[]), '<pad_geometry>', 'exec'))
part = next(part for part in parts if part['des'] == 'J3')
pitch = .025
minimum_clearance = .157
via_radius = .3048
track_remove = 'a0c17cb66b883a75'
mode = sys.argv[1] if len(sys.argv) > 1 else 'fixed'
if mode not in ('fixed', 'b7-jog'):
    raise SystemExit('Use fixed or b7-jog')
if mode == 'b7-jog':
    first, second = sorted((line for line in state['value']['lines'] if line['net'] == 'USB_DM' and line['layer'] == 1
                            and abs(line['x2'] * .0254 + 19.15114026) < .001 or line['net'] == 'USB_DM' and line['layer'] == 1
                            and abs(line['x1'] * .0254 + 19.15114026) < .001), key=lambda line: -line['x1'])
    shift = float(sys.argv[2]) if len(sys.argv) > 2 else .124
    horizontal = first['x2'] + shift / .0254
    vertical = first['y2'] - shift / .0254
    via_x, via_y = second['x2'], second['y2']
    first.update(x2=horizontal, y2=vertical)
    second.update(x1=horizontal, y1=vertical, x2=via_x + shift / .0254, y2=vertical)
    state['value']['lines'].append(dict(id='B7-via-landing', net='USB_DM', layer=1, width=second['width'],
                                       x1=second['x2'], y1=vertical, x2=via_x, y2=via_y))

window = box(-20.8, 9.3, -16.25, 11.8)
pads = [(pin['net'], pin['layer'], pad_shape(pin)) for component in parts for pin in component['pins']]
tracks = []
for line in state['value']['lines']:
    if line['id'] == track_remove:
        continue
    shape = LineString([(line[f'x{index}'] * .0254, line[f'y{index}'] * .0254) for index in (1, 2)]).buffer(line['width'] * .0254 / 2)
    if shape.distance(window) < 1:
        tracks.append((line['net'], line['layer'], shape))
vias = [(via['net'], 12, Point(via['x'] * .0254, via['y'] * .0254).buffer(via_radius)) for via in state['value']['vias']]
holes = [Point(-19.093588, 11.499818).buffer(.300)]
drills = [drill['shape'] for drill in component_drill_envelopes(parts) if drill['shape'].distance(window) < 1]
objects = [(net, layer, shape) for net, layer, shape in pads + tracks + vias if shape.distance(window) < 1]
x_positions = np.arange(-20.8, -16.25 + pitch / 2, pitch)
y_positions = np.arange(9.3, 11.8 + pitch / 2, pitch)
grid_x, grid_y = np.meshgrid(x_positions, y_positions)
neighbors = [(row, column, math.hypot(row, column)) for row in (-1, 0, 1) for column in (-1, 0, 1) if row or column]


def point(node):
    return float(x_positions[node[1]]), float(y_positions[node[0]])


def nearest(position):
    return round((position[1] - y_positions[0]) / pitch), round((position[0] - x_positions[0]) / pitch)


def find_route(start, finish, obstacle):
    blocked = contains_xy(obstacle, grid_x, grid_y)
    target = nearest(finish)
    origin = nearest(start)
    if blocked[origin] or blocked[target]:
        return None
    queue = [(0, 0, origin)]
    costs = {origin: 0}
    parent = {}
    while queue:
        _, cost, node = heapq.heappop(queue)
        if cost != costs[node]:
            continue
        if node == target:
            points = [finish, point(node)]
            while node in parent:
                node = parent[node]
                points.append(point(node))
            points.append(start)
            points = list(reversed(points))
            corners = [points[0]]
            index = 0
            while index < len(points) - 1:
                for next_index in range(len(points) - 1, index, -1):
                    horizontal = points[next_index][0] - points[index][0]
                    vertical = points[next_index][1] - points[index][1]
                    diagonal = min(abs(horizontal), abs(vertical))
                    for elbow in [(points[index][0] + math.copysign(diagonal, horizontal), points[index][1] + math.copysign(diagonal, vertical)),
                                  (points[next_index][0] - math.copysign(diagonal, horizontal), points[next_index][1] - math.copysign(diagonal, vertical))]:
                        path = LineString([points[index], elbow, points[next_index]])
                        if path.intersects(obstacle):
                            continue
                        if math.dist(corners[-1], elbow) > 1e-6:
                            corners.append(elbow)
                        if math.dist(corners[-1], points[next_index]) > 1e-6:
                            corners.append(points[next_index])
                        index = next_index
                        break
                    else:
                        continue
                    break
                else:
                    return None
            return corners
        for row, column, distance in neighbors:
            next_node = (node[0] + row, node[1] + column)
            if not 0 <= next_node[0] < blocked.shape[0] or not 0 <= next_node[1] < blocked.shape[1] or blocked[next_node]:
                continue
            if row and column and (blocked[node[0], next_node[1]] or blocked[next_node[0], node[1]]):
                continue
            candidate = cost + distance
            if candidate < costs.get(next_node, math.inf):
                costs[next_node] = candidate
                parent[next_node] = node
                heapq.heappush(queue, (candidate + math.dist(next_node, target), candidate, next_node))
    return None


def obstacles(net, width):
    return unary_union([shape.buffer(minimum_clearance + width / 2) for name, layer, shape in objects
                        if name != net and layer in (1, 12)] + [hole.buffer(.304 + width / 2) for hole in holes])


via_exclusion = unary_union([shape.buffer(via_radius + minimum_clearance) for name, _, shape in objects if name != 'VBUS_USB'] +
                            [shape.buffer(via_radius + .055) for _, layer, shape in pads if layer in (1, 2)] +
                            [hole.buffer(via_radius + .304) for hole in holes] +
                            [drill.buffer(.457) for drill in drills] +
                            [shape.buffer(via_radius + .165) for _, _, shape in vias])
center_vbus = (-17.82591304, 11.00004658)
cc1_source = (-18.69902026, 9.9259009)
cc1_target = (-19.95124026, 11.1755809)
base_vbus = obstacles('VBUS_USB', .2032)
base_cc1 = obstacles('USB_CC1', .1524)
sites = [(row, column) for row, column in np.argwhere(~contains_xy(via_exclusion, grid_x, grid_y))
         if -20.4 < x_positions[column] < -16.85 and 10.35 < y_positions[row] < 11.4]
sites.sort(key=lambda node: math.dist(point(node), center_vbus))
feasible_vbus = 0
for site in sites:
    landing = point(site)
    power_route = find_route(center_vbus, landing, base_vbus)
    if not power_route:
        continue
    feasible_vbus += 1
    reserved = LineString(power_route).buffer(.1016).union(Point(landing).buffer(via_radius)).buffer(minimum_clearance + .0762)
    cc1_route = find_route(cc1_source, cc1_target, base_cc1.union(reserved))
    if cc1_route:
        print(json.dumps(dict(mode=mode, landing=landing, vbus=power_route, cc1=cc1_route)))
        for scope, net, width, route in [('CC1', 'USB_CC1', 6, cc1_route), ('A4B9', 'VBUS_USB', 8, power_route)]:
            for index, (start, end) in enumerate(zip(route, route[1:])):
                state['value']['lines'].append(dict(id=f'{scope}-{index}', net=net, layer=1, width=width,
                                                   x1=start[0]/.0254, y1=start[1]/.0254, x2=end[0]/.0254, y2=end[1]/.0254))
        state['value']['lines'] = [line for line in state['value']['lines'] if line['id'] != track_remove]
        state['value']['vias'].append(dict(id='A4B9-escape', net='VBUS_USB', diameter=24, drill=12,
                                          x=landing[0]/.0254, y=landing[1]/.0254))
        (work / f'j3-{mode}-state.json').write_text(json.dumps(state))
        break
else:
    print(json.dumps(dict(mode=mode, sites=len(sites), feasibleVbus=feasible_vbus, simultaneousEscapes=0)))
