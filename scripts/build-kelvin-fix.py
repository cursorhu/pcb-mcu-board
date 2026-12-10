import heapq
import json
import math
from pathlib import Path

import numpy as np


state = json.loads(Path('reports/pcb-state-before-kelvin-fix.json').read_text())['value']
power_vias = [via for via in state['vias'] if via['net'] == '+3V3' and -17.3 < via['x'] * 0.0254 < -12.4 and abs(via['y'] * 0.0254 - 25) < 0.4]
if len(power_vias) != 1:
    raise SystemExit('Expected one Kelvin-adjacent load via')
old_via = power_vias[0]
attached = [line for line in state['lines'] if line['net'] == '+3V3' and min(math.hypot(line['x1'] - old_via['x'], line['y1'] - old_via['y']), math.hypot(line['x2'] - old_via['x'], line['y2'] - old_via['y'])) < 0.1]
if len(attached) != 2 or {line['layer'] for line in attached} != {1, 2}:
    raise SystemExit('Unexpected load branch topology')
bottom = next(line for line in attached if line['layer'] == 2)
endpoints = [[bottom['x1'] * 0.0254, bottom['y1'] * 0.0254], [bottom['x2'] * 0.0254, bottom['y2'] * 0.0254]]
start = max(endpoints, key=lambda point: math.dist(point, [old_via['x'] * 0.0254, old_via['y'] * 0.0254]))
finish = [-9.9, 26.5]
pitch = 0.05
xs = np.arange(-22, -7 + pitch / 2, pitch)
ys = np.arange(20, 30 + pitch / 2, pitch)
grid_x, grid_y = np.meshgrid(xs, ys)
blocked = np.zeros(grid_x.shape, dtype=bool)
radius = 16 * 0.0254 / 2
clearance = 6.4 * 0.0254
margin = pitch / math.sqrt(2) + 0.005


def obstacle_segment(first, second, obstacle_radius):
    delta = np.array(second) - first
    squared = np.dot(delta, delta)
    projection = np.clip(((grid_x - first[0]) * delta[0] + (grid_y - first[1]) * delta[1]) / squared, 0, 1) if squared else np.zeros(grid_x.shape)
    distance_squared = (grid_x - first[0] - projection * delta[0]) ** 2 + (grid_y - first[1] - projection * delta[1]) ** 2
    blocked[:] |= distance_squared < (radius + clearance + obstacle_radius + margin) ** 2


for line in state['lines']:
    if line['layer'] == 2 and line['net'] != '+3V3':
        obstacle_segment([line['x1'] * 0.0254, line['y1'] * 0.0254], [line['x2'] * 0.0254, line['y2'] * 0.0254], line['width'] * 0.0254 / 2)
for via in state['vias']:
    if via['net'] != '+3V3':
        center = [via['x'] * 0.0254, via['y'] * 0.0254]
        obstacle_segment(center, center, via['diameter'] * 0.0254 / 2)


def index(point):
    return round((point[1] - ys[0]) / pitch), round((point[0] - xs[0]) / pitch)


origin, destination = index(start), index(finish)
if blocked[origin] or blocked[destination]:
    raise SystemExit('Local route endpoint blocked')
queue = [(0, origin)]
costs = {origin: 0}
parents = {}
moves = [(horizontal, vertical) for horizontal in [-1, 0, 1] for vertical in [-1, 0, 1] if horizontal or vertical]
while queue:
    _, current = heapq.heappop(queue)
    if current == destination:
        break
    for horizontal, vertical in moves:
        neighbor = current[0] + vertical, current[1] + horizontal
        if not (0 <= neighbor[0] < len(ys) and 0 <= neighbor[1] < len(xs)) or blocked[neighbor]:
            continue
        candidate = costs[current] + math.hypot(horizontal, vertical)
        if candidate < costs.get(neighbor, math.inf):
            costs[neighbor] = candidate
            parents[neighbor] = current
            heuristic = math.hypot(neighbor[0] - destination[0], neighbor[1] - destination[1])
            heapq.heappush(queue, (candidate + heuristic, neighbor))
if destination not in costs:
    raise SystemExit('Local power route unavailable')
path = [destination]
while path[-1] != origin:
    path.append(parents[path[-1]])
path.reverse()
corners = [path[0]]
for previous, current, following in zip(path, path[1:], path[2:]):
    if (current[0] - previous[0], current[1] - previous[1]) != (following[0] - current[0], following[1] - current[1]):
        corners.append(current)
corners.append(path[-1])
coordinates = [[round(float(xs[column]), 6), round(float(ys[row]), 6)] for row, column in corners]
patch = {
    'deleteLines': [{'id': line['id'], 'net': line['net']} for line in attached],
    'deleteVias': [{'id': old_via['id'], 'net': old_via['net']}],
    'vias': [{'name': 'BUCK_OUTPUT_LOAD', 'net': '+3V3', 'xMm': finish[0], 'yMm': finish[1], 'diameterMil': 24, 'drillMil': 12}],
    'routes': [
        {'name': 'buck-output-load-cap-first', 'net': '+3V3', 'layer': 1, 'widthMil': 24, 'path': ['C23.1', 'BUCK_OUTPUT_LOAD']},
        {'name': 'buck-output-load-bottom', 'net': '+3V3', 'layer': 2, 'widthMil': 16, 'path': [start, *coordinates, 'BUCK_OUTPUT_LOAD']}
    ],
    'search': {'pitchMm': pitch, 'clearanceMm': clearance, 'edgeSamplingMarginMm': margin, 'nodes': len(path), 'corners': len(corners)}
}
Path('design/kelvin-load-fix.json').write_text(json.dumps(patch, indent=2) + '\n')
print(json.dumps(patch['search']))
