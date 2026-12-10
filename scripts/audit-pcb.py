import collections
import hashlib
import heapq
import json
import math
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def covered(segment, lines):
    start = segment['start']
    end = segment['end']
    length = math.dist(start, end)
    if length < 0.15:
        return True
    axis = [(end[index] - start[index]) / length for index in range(2)]
    intervals = []
    for line in lines:
        if line['net'] != segment['net'] or line['layer'] != segment['layer'] or line['width'] + 0.01 < segment['widthMil']:
            continue
        points = [[line['x1'], line['y1']], [line['x2'], line['y2']]]
        radius = (line['width'] - segment['widthMil']) / 2
        if radius > 0:
            for point in points:
                distance = abs((point[0] - start[0]) * axis[1] - (point[1] - start[1]) * axis[0])
                if distance <= radius:
                    center = sum((point[index] - start[index]) * axis[index] for index in range(2))
                    half = math.sqrt(radius * radius - distance * distance)
                    intervals.append([center - half, center + half])
        if any(abs((point[0] - start[0]) * axis[1] - (point[1] - start[1]) * axis[0]) > 0.15 for point in points):
            continue
        intervals.append(sorted(sum((point[index] - start[index]) * axis[index] for index in range(2)) for point in points))
    frontier = 0
    for lower, upper in sorted(intervals):
        if lower > frontier + 0.15:
            break
        frontier = max(frontier, upper)
    return frontier >= length - 0.15


state_file = 'reports/pcb-state-routed.json'
state = load(state_file)['value']
parts = load('reports/pcb-pad-audit.json')['value']['parts']
schematic = load('output/review/native-netlist.json')['components']
expected = {part['props']['Designator']: part for part in schematic.values()}
installed = {part['ref']: part for part in parts}
pins = {f"{part['ref']}.{pin['number']}": pin for part in parts for pin in part['pins']}
checks = {}
issues = []


def check(name, passed, details=None):
    checks[name] = {'passed': bool(passed), 'details': details}
    if not passed:
        issues.append(name)


fixture = {'start': [0, 0], 'end': [10, 0], 'net': 'TEST', 'layer': 1, 'widthMil': 6}
exact = {'x1': 0, 'y1': 0, 'x2': 10, 'y2': 0, 'net': 'TEST', 'layer': 1, 'width': 6}
calibration = {
    'exact': covered(fixture, [exact]),
    'split': covered(fixture, [{**exact, 'x2': 5}, {**exact, 'x1': 5}]),
    'gap_rejected': not covered(fixture, [{**exact, 'x2': 4}, {**exact, 'x1': 6}]),
    'wrong_net_rejected': not covered(fixture, [{**exact, 'net': 'OTHER'}]),
    'wrong_layer_rejected': not covered(fixture, [{**exact, 'layer': 2}]),
    'undersize_rejected': not covered(fixture, [{**exact, 'width': 5}]),
    'wider_round_end_coverage': covered(fixture, [{**exact, 'x2': 9.5, 'width': 8}])
}
check('protected_copper_guard_calibration', all(calibration.values()), calibration)


parity = []
for reference in sorted(set(expected) | set(installed)):
    if reference not in expected or reference not in installed:
        parity.append({'reference': reference, 'issue': 'inventory'})
        continue
    intended = {number: pin['net'] or '' for number, pin in expected[reference]['pinInfoMap'].items()}
    actual = {pin['number']: pin['net'] or '' for pin in installed[reference]['pins']}
    if intended != actual:
        parity.append({'reference': reference, 'expected': intended, 'actual': actual})
check('schematic_pcb_exact_pad_net_parity', not parity, parity)

stack = sorted(state['stackup']['layers'], key=lambda layer: layer['zIndex'])
copper_order = [layer['layerId'] for layer in stack if layer['kind'] == 'copper']
check('physical_copper_order', copper_order == [1, 15, 16, 2], copper_order)
inner_tracks = [line['id'] for line in state['lines'] if line['layer'] in [15, 16]]
check('inner_layers_reserved_for_ground_planes', not inner_tracks, inner_tracks)
planes = sorted((pour['layer'], pour['net']) for pour in state['pours'])
check('ground_planes', planes == [(15, 'GND'), (16, 'GND')] and state['rebuiltPourCount'] == 2, planes)

expected_holes = {(-45, 35), (45, 35), (-45, -35), (45, -35)}
keepouts = []
for region in state['regions']:
    polygon = region['polygon']
    if polygon[0] != 'CIRCLE':
        continue
    keepouts.append((round(polygon[1] * 0.0254), round(polygon[2] * 0.0254)))
    if region['layer'] != 12 or not {2, 5, 6, 7, 8}.issubset(region['rules']) or abs(polygon[3] * 0.0254 - 3.25) > 0.001:
        issues.append('mounting_keepout_geometry')
check('four_multilayer_mounting_keepouts', set(keepouts) == expected_holes and len(keepouts) == 4, keepouts)

protected = []
for path in ['reports/pcb-critical-routes.json', 'reports/pcb-usb-routes.json']:
    receipt = load(path)['value']
    for segment in receipt['made']:
        if not covered(segment, state['lines']):
            protected.append({'name': segment['name'], 'id': segment['id']})
    for via in receipt['madeVias']:
        if not any(actual['net'] == via['net'] and math.hypot(actual['x'] - via['x'], actual['y'] - via['y']) < 0.15 and
                   abs(actual['diameter'] - via['diameterMil']) < 0.01 and abs(actual['drill'] - via['drillMil']) < 0.01 for actual in state['vias']):
            protected.append({'via': via['name']})
check('protected_copper_geometry_preserved', not protected, protected)


def project(point, first, second):
    delta = [second[index] - first[index] for index in range(2)]
    squared = sum(coordinate * coordinate for coordinate in delta)
    fraction = max(0, min(1, sum((point[index] - first[index]) * delta[index] for index in range(2)) / squared)) if squared else 0
    return [first[index] + fraction * delta[index] for index in range(2)]


def closest(first, second, third, fourth):
    direction = [second[index] - first[index] for index in range(2)]
    other = [fourth[index] - third[index] for index in range(2)]
    cross = direction[0] * other[1] - direction[1] * other[0]
    if abs(cross) > 1e-12:
        offset = [third[index] - first[index] for index in range(2)]
        fraction = (offset[0] * other[1] - offset[1] * other[0]) / cross
        other_fraction = (offset[0] * direction[1] - offset[1] * direction[0]) / cross
        if 0 <= fraction <= 1 and 0 <= other_fraction <= 1:
            return 0, [first[index] + fraction * direction[index] for index in range(2)]
    candidates = [(math.dist(point, project(point, third, fourth)), point) for point in [first, second]]
    candidates += [(math.dist(point, project(point, first, second)), project(point, first, second)) for point in [third, fourth]]
    return min(candidates, key=lambda candidate: candidate[0])


kelvin = [segment for segment in load('reports/pcb-critical-routes.json')['value']['made'] if segment['name'].startswith('buck-VOS')]
capacitor = [pins['C23.1'][coordinate] * 0.0254 for coordinate in ['x', 'y']]
kelvin_contacts = []
for sense in kelvin:
    first, second = [[coordinate * 0.0254 for coordinate in sense[endpoint]] for endpoint in ['start', 'end']]
    sense_radius = sense['widthMil'] * 0.0254 / 2
    for line in state['lines']:
        if line['net'] != '+3V3' or line['layer'] != 1:
            continue
        third, fourth = [[line[horizontal] * 0.0254, line[vertical] * 0.0254] for horizontal, vertical in [('x1', 'y1'), ('x2', 'y2')]]
        if line['width'] <= 6.01 and any(all(math.dist(point, project(point, [value * 0.0254 for value in original['start']], [value * 0.0254 for value in original['end']])) < 0.004 for point in [third, fourth]) for original in kelvin):
            continue
        distance, point = closest(first, second, third, fourth)
        if distance < sense_radius + line['width'] * 0.0254 / 2 + 0.152 and math.dist(point, capacitor) > 0.95:
            kelvin_contacts.append({'sense': sense['name'], 'line': line['id'], 'gapMm': distance - sense_radius - line['width'] * 0.0254 / 2})
    for via in state['vias']:
        if via['net'] != '+3V3':
            continue
        center = [via['x'] * 0.0254, via['y'] * 0.0254]
        point = project(center, first, second)
        gap = math.dist(center, point) - sense_radius - via['diameter'] * 0.0254 / 2
        if gap < 0.152 and math.dist(point, capacitor) > 0.95:
            kelvin_contacts.append({'sense': sense['name'], 'via': via['id'], 'gapMm': gap})
check('buck_kelvin_no_load_taps', not kelvin_contacts, kelvin_contacts)

position = 0
centers = {}
for layer in stack:
    if layer['kind'] not in ['copper', 'dielectric']:
        continue
    thickness = layer['thickness'] * 0.0254
    if layer['kind'] == 'copper':
        centers[layer['layerId']] = position + thickness / 2
    position += thickness
via_length = centers[2] - centers[1]


def key(layer, x, y):
    return layer, round(x * 0.0254, 3), round(y * 0.0254, 3)


def path_length(net, source, target):
    graph = collections.defaultdict(list)
    for line in state['lines']:
        if line['net'] != net:
            continue
        first = key(line['layer'], line['x1'], line['y1'])
        second = key(line['layer'], line['x2'], line['y2'])
        length = math.hypot(line['x2'] - line['x1'], line['y2'] - line['y1']) * 0.0254
        graph[first].append((second, length))
        graph[second].append((first, length))
    for via in state['vias']:
        if via['net'] != net:
            continue
        first, second = key(1, via['x'], via['y']), key(2, via['x'], via['y'])
        graph[first].append((second, via_length))
        graph[second].append((first, via_length))
    source_pin, target_pin = pins[source], pins[target]
    start = key(1, source_pin['x'], source_pin['y'])
    finish = key(1, target_pin['x'], target_pin['y'])
    for pin, center in [(source_pin, start), (target_pin, finish)]:
        if center in graph:
            continue
        if pin['pad'][0] != 'RECT':
            raise ValueError('Pad-center graph attachment requires qualified rectangular pad geometry')
        angle = math.radians(pin['rotation'])
        width, height = [value * 0.0254 for value in pin['pad'][1:3]]
        candidates = []
        for node in list(graph):
            if node[0] != 1:
                continue
            dx, dy = node[1] - center[1], node[2] - center[2]
            local_x = dx * math.cos(angle) + dy * math.sin(angle)
            local_y = -dx * math.sin(angle) + dy * math.cos(angle)
            if abs(local_x) <= width / 2 + 0.002 and abs(local_y) <= height / 2 + 0.002:
                candidates.append((math.hypot(dx, dy), node))
        if candidates:
            distance, nearest = min(candidates)
            graph[center].append((nearest, distance))
            graph[nearest].append((center, distance))
    queue = [(0, start)]
    distances = {start: 0}
    while queue:
        length, node = heapq.heappop(queue)
        if length > distances[node]:
            continue
        if node == finish:
            return length
        for neighbor, cost in graph[node]:
            candidate = length + cost
            if candidate < distances.get(neighbor, math.inf):
                distances[neighbor] = candidate
                heapq.heappush(queue, (candidate, neighbor))
    return None


usb_spec = load('design/usb-routes.json')
usb_paths = []
for orientation, positive, negative in [('A', 'J3.A6', 'J3.A7'), ('B', 'J3.B6', 'J3.B7')]:
    positive_length = path_length('USB_DP', positive, 'U2.4')
    negative_length = path_length('USB_DM', negative, 'U2.5')
    mismatch = abs(positive_length - negative_length) if positive_length is not None and negative_length is not None else None
    usb_paths.append({'orientation': orientation, 'positiveMm': positive_length, 'negativeMm': negative_length, 'mismatchMm': mismatch})
check('usb_both_orientations_endpoint_length', all(path['mismatchMm'] is not None and path['mismatchMm'] <= usb_spec['endpointLengthMismatchMaxMm'] for path in usb_paths), usb_paths)
core_positive = path_length('USB_DP', 'U3.3', 'U2.4')
core_negative = path_length('USB_DM', 'U3.1', 'U2.5')
core_mismatch = abs(core_positive - core_negative) if core_positive is not None and core_negative is not None else None
check('usb_chip_side_core_length', core_mismatch is not None and core_mismatch <= usb_spec['coupledCoreLengthMismatchMaxMm'], {'positiveMm': core_positive, 'negativeMm': core_negative, 'mismatchMm': core_mismatch})

widths = collections.defaultdict(lambda: collections.defaultdict(float))
for line in state['lines']:
    length = math.hypot(line['x2'] - line['x1'], line['y2'] - line['y1']) * 0.0254
    widths[line['net']][str(line['width'])] += length
check('native_drc_complete_and_clean', state['drc']['state'] == 'passed' and state['drc']['totalCount'] == 0 and state['drc']['failedItems'] == 0,
      {name: state['drc'][name] for name in ['state', 'totalCount', 'failedItems']})
result = {
    'date': '2026-12-10',
    'programmaticChecksPassed': not issues,
    'fabricationRelease': 'pending',
    'visualReview': 'not_performed_human_required',
    'impedanceConfirmation': usb_spec['status'],
    'inputs': {path: digest(path) for path in [state_file, 'reports/pcb-pad-audit.json', 'output/review/native-netlist.json', 'design/critical-routes.json', 'design/usb-routes.json']},
    'counts': {'components': len(parts), 'pads': len(pins), 'tracks': len(state['lines']), 'vias': len(state['vias']), 'pours': len(state['pours'])},
    'outerCopperCenterSeparationMm': via_length,
    'checks': checks,
    'widthLengthByNetMm': widths,
    'issues': issues
}
Path('reports/pcb-programmatic-audit.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'passed': not issues, 'counts': result['counts'], 'issues': issues, 'usb': usb_paths}, indent=2))
raise SystemExit(bool(issues))
