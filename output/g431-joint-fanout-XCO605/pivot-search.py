import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely import contains_xy
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, box
from shapely.ops import nearest_points, unary_union

base = Path.cwd()
namespace = {'__name__': 'geometry'}
exec((base / 'scripts/plan-revc-ground-stitches.py').read_text().split('parser = argparse.ArgumentParser()', 1)[0], namespace)
pad_shape = namespace['pad_shape']
drills = namespace['component_drill_envelopes']
dest, model_path, state_path, *scope = sys.argv[1:]
parts = json.loads(Path(model_path).read_text())['value']['comps']
state = json.loads(Path(state_path).read_text())['value']
unit = .0254
clearance = .167
trace_radius = .0762
via_radius = .3048
locations = {}
routes = []
vias = []


def rectangles(part):
    bounds = [part['geometry']['bodyBBox']] + [pad['bbox'] for pad in part['geometry']['pads']]
    horizontal = min(item['minX'] for item in bounds) * unit, max(item['maxX'] for item in bounds) * unit
    vertical = min(item['minY'] for item in bounds) * unit, max(item['maxY'] for item in bounds) * unit
    if part['layer'] == 2:
        vertical = -vertical[1], -vertical[0]
    envelope = box(horizontal[0], vertical[0], horizontal[1], vertical[1])
    return translate(rotate(envelope, part['rot'], origin=(0, 0)), part['x'] * unit, part['y'] * unit)


def track_shape(track):
    return LineString([(track['x1'] * unit, track['y1'] * unit), (track['x2'] * unit, track['y2'] * unit)]).buffer(track['width'] * unit / 2)


def layer_set(layer):
    return {1, 2, 15, 16} if layer == 12 else {layer}


all_copper = [(track['net'], {track['layer']}, track_shape(track)) for track in state['lines']]
all_copper += [(via['net'], {1, 2, 15, 16}, Point(via['x'] * unit, via['y'] * unit).buffer(via['diameter'] * unit / 2)) for via in state['vias']]
drill_keepouts = unary_union([item['shape'].buffer(.1524 + .312) for item in drills(parts)] +
                            [Point(via['x'] * unit, via['y'] * unit).buffer(.617) for via in state['vias']])

for reference in scope:
    part = next(item for item in parts if item['des'] == reference)
    layer = part['layer']
    ground = next(pin for pin in part['pins'] if pin['net'] == 'GND')
    signal = next(pin for pin in part['pins'] if pin['net'] != 'GND')
    initial_ground, initial_signal = pad_shape(ground), pad_shape(signal)
    signal_center = (signal['x'] * unit, signal['y'] * unit)
    search = Point(*signal_center).buffer(5.1)
    local_tracks = [(net, layers, shape) for net, layers, shape in all_copper if shape.intersects(search)]
    local_pads = [(pin['net'], layer_set(pin['layer']), pad_shape(pin)) for other in parts if other['des'] != reference
                  for pin in other['pins'] if Point(pin['x'] * unit, pin['y'] * unit).distance(search) < 6]
    local_pads = [(net, layers, shape) for net, layers, shape in local_pads if shape.intersects(search)]
    nearby_envelopes = unary_union([rectangles(other) for other in parts if other['des'] != reference and
                                   any(layer in layer_set(pin['layer']) for pin in other['pins']) and rectangles(other).intersects(search)])
    layer_copper = local_tracks + local_pads
    blockers = {net: unary_union([shape for other, layers, shape in layer_copper if net != other and layer in layers])
                for net in [signal['net'], 'GND']}
    signal_anchor = unary_union([shape for net, layers, shape in local_tracks if net == signal['net'] and layer in layers and not shape.intersection(initial_signal).is_empty])
    if signal_anchor.is_empty:
        print(reference, 'no signal anchor', flush=True)
        continue
    via_block = unary_union([unary_union([shape for net, _, shape in layer_copper if net != 'GND']).buffer(via_radius + clearance),
                             unary_union([shape for _, _, shape in local_pads]).buffer(via_radius + .068), drill_keepouts])
    trace_block = blockers['GND'].buffer(trace_radius + clearance)
    signal_block = blockers[signal['net']].buffer(trace_radius + clearance)
    envelope = rectangles(part)
    candidates = []
    for angle in (0, 90, -90, 180):
        for horizontal in np.arange(-2.25, 2.26, .15):
            for vertical in np.arange(-2.25, 2.26, .15):
                transform = lambda shape: translate(rotate(shape, angle, origin=signal_center), horizontal, vertical)
                moved_signal, moved_ground = transform(initial_signal), transform(initial_ground)
                if moved_signal.distance(blockers[signal['net']]) < clearance or moved_ground.distance(blockers['GND']) < clearance:
                    continue
                moved_envelope = transform(envelope)
                if moved_envelope.distance(nearby_envelopes) < .06 or not box(-23.6, -19.1, 23.6, 19.1).covers(moved_envelope):
                    continue
                signal_path = []
                if signal_anchor.intersection(moved_signal.buffer(-.07)).area < .025:
                    inset = signal_anchor.buffer(-.025)
                    if inset.is_empty:
                        continue
                    start = moved_signal.centroid.coords[0]
                    ending = nearest_points(Point(*start), inset)[1].coords[0]
                    end_dx, end_dy = ending[0] - start[0], ending[1] - start[1]
                    offset = min(abs(end_dx), abs(end_dy))
                    for bend in [(start[0] + math.copysign(offset, end_dx), start[1] + math.copysign(offset, end_dy)),
                                 (ending[0] - math.copysign(offset, end_dx), ending[1] - math.copysign(offset, end_dy))]:
                        trace = LineString([start, bend, ending])
                        if not trace.intersects(signal_block) and trace.distance(moved_ground) >= trace_radius + clearance:
                            signal_path = [start, bend, ending]
                            break
                    if not signal_path:
                        continue
                center = moved_ground.centroid.coords[0]
                for radius in (.78, .9, 1.05, 1.22, 1.42, 1.65, 2):
                    points = [(round(center[0] + radius * math.cos(heading), 4), round(center[1] + radius * math.sin(heading), 4))
                              for heading in np.arange(0, math.tau, math.pi / 8)]
                    blocked = contains_xy(via_block, [point[0] for point in points], [point[1] for point in points])
                    for position, occupied in zip(points, blocked):
                        if occupied or moved_ground.distance(Point(*position)) < via_radius + .068 or moved_signal.distance(Point(*position)) < via_radius + clearance:
                            continue
                        if abs(position[0]) > 23.38 or abs(position[1]) > 18.88:
                            continue
                        delta = (position[0] - center[0], position[1] - center[1])
                        diagonal = min(abs(delta[0]), abs(delta[1]))
                        elbows = [(center[0] + math.copysign(diagonal, delta[0]), center[1] + math.copysign(diagonal, delta[1])),
                                  (position[0] - math.copysign(diagonal, delta[0]), position[1] - math.copysign(diagonal, delta[1]))]
                        for elbow in elbows:
                            path = [center, elbow, position]
                            line = LineString(path)
                            if line.intersects(trace_block) or line.distance(moved_signal) < trace_radius + clearance:
                                continue
                            if signal_path and (line.distance(LineString(signal_path)) < 2 * trace_radius + clearance or
                                                Point(*position).distance(LineString(signal_path)) < via_radius + trace_radius + clearance):
                                continue
                            score = round(line.length + math.hypot(horizontal, vertical) * .33 + abs(angle) / 300 + (LineString(signal_path).length if signal_path else 0), 6)
                            candidates.append((score, angle, horizontal, vertical, path, position, signal_path))
                    if candidates and min(record[0] for record in candidates) < radius:
                        break
    print(reference, len(candidates), flush=True)
    if not candidates:
        continue
    _, angle, horizontal, vertical, path, position, signal_path = min(candidates)
    origin = translate(rotate(Point(part['x'] * unit, part['y'] * unit), angle, origin=signal_center), horizontal, vertical)
    new_position = dict(x=origin.x / unit, y=origin.y / unit, rot=(part['rot'] + angle) % 360, layer=layer)
    locations[reference] = new_position
    routes.append(dict(name=reference + '-ground', net='GND', layer=layer, widthMil=6, path=[[round(coord, 4) for coord in point] for point in path]))
    if signal_path:
        width_mil = max(6, max((track['width'] for track in state['lines'] if track['net'] == signal['net']), default=6))
        routes.append(dict(name=reference + '-signal', net=signal['net'], layer=layer, widthMil=width_mil, path=[[round(coord, 4) for coord in point] for point in signal_path]))
        all_copper += [(signal['net'], {layer}, LineString(signal_path).buffer(width_mil * unit / 2))]
    vias.append(dict(name=reference + '-ground-via', net='GND', xMm=position[0], yMm=position[1], diameterMil=24, drillMil=12))
    all_copper += [('GND', {layer}, LineString(path).buffer(trace_radius)), ('GND', {1, 2, 15, 16}, Point(*position).buffer(via_radius))]
    drill_keepouts = drill_keepouts.union(Point(*position).buffer(.617))
    for pin in part['pins']:
        point = translate(rotate(Point(pin['x'] * unit, pin['y'] * unit), angle, origin=signal_center), horizontal, vertical)
        pin.update(x=point.x / unit, y=point.y / unit, rotation=(pin['rotation'] + angle) % 360)
    part.update(new_position)

Path(dest + '-place.json').write_text(json.dumps(dict(place=locations), indent=2) + '\n')
Path(dest + '-routes.json').write_text(json.dumps(dict(routes=routes, vias=vias), indent=2) + '\n')
