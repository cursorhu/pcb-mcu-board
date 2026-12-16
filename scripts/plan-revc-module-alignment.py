import argparse
import itertools
import json
import math
from collections import Counter
from pathlib import Path

from revc_floorplan_geometry import MIL, LineString, Point, STRtree, box, envelope, pad_shape, side


def read(path):
    return json.loads(path.read_text())['value']


def position(part, horizontal, vertical, rotation):
    angle = math.radians(rotation)
    local_pads = {pad['padNumber']: pad for pad in part['geometry']['pads']}
    pins = []
    for pin in part['pins']:
        local = local_pads[pin['n']]
        assert pin['pad'][0] != 'POLYGON'
        local_x = local['x']
        local_y = local['y'] * (-1 if part['layer'] == 2 else 1)
        pins.append(dict(pin, x=horizontal/MIL + math.cos(angle)*local_x - math.sin(angle)*local_y,
                         y=vertical/MIL + math.sin(angle)*local_x + math.cos(angle)*local_y,
                         rotation=(rotation + local['rotation'] * (-1 if part['layer'] == 2 else 1)) % 360))
    return dict(part, x=horizontal/MIL, y=vertical/MIL, rot=rotation, pins=pins)


def endpoints(line):
    return tuple((line[f'x{index}']*MIL, line[f'y{index}']*MIL) for index in (1, 2))


def bends(start, finish):
    delta_x, delta_y = (last - first for first, last in zip(start, finish))
    diagonal = min(abs(delta_x), abs(delta_y))
    offset = (math.copysign(diagonal, delta_x), math.copysign(diagonal, delta_y))
    return [[start, tuple(value + shift for value, shift in zip(start, offset)), finish],
            [start, tuple(value - shift for value, shift in zip(finish, offset)), finish]]


def stitch(start, finish, width, obstacles, limit):
    if math.dist(start, finish) < .005:
        return [], 0
    candidates = bends(start, finish)
    distance = min(.9, max(.45, math.dist(start, finish)/2))
    for axis in (start, finish):
        for offset_x, offset_y in itertools.product((-distance, 0, distance), repeat=2):
            if not (offset_x or offset_y):
                continue
            middle = (axis[0]+offset_x, axis[1]+offset_y)
            candidates.extend(first[:-1] + second for first in bends(start, middle) for second in bends(middle, finish))
    options = []
    for candidate in candidates:
        segments = [(first, last) for first, last in itertools.pairwise(candidate) if math.dist(first, last) > 1e-6]
        length = sum(math.dist(*segment) for segment in segments)
        if length <= limit:
            options.append((length, len(segments), segments))
    for length, _, segments in sorted(options):
        trace = LineString([segments[0][0], *(segment[1] for segment in segments)]).buffer(width/2+.163)
        if not len(obstacles.query(trace, predicate='intersects')):
            return segments, length
    raise ValueError('no short clearance-safe lead')


def layers(pin):
    return {1, 2, 15, 16} if pin['layer'] == 12 else {pin['layer']}


def candidate(parts, baseline, vias, ref, preferences, budget, visits):
    original = parts[ref]
    updated = position(original, *preferences)
    shape = envelope(updated)
    conflicts = [name for name, other in parts.items() if name != ref and updated['layer'] in side(other)
                 and shape.distance(envelope(other)) < .15]
    if conflicts or not box(-28.75, -22.75, 28.75, 22.75).covers(shape):
        raise ValueError(f'body or assembly clearance: {", ".join(conflicts) or "edge"}')
    old_pins = {pin['n']: pin for pin in original['pins']}
    attachments = []
    consumed = set()
    for pin in updated['pins']:
        old_pad = pad_shape(old_pins[pin['n']])
        for line in baseline:
            if line['net'] != pin['net'] or line['layer'] not in layers(pin):
                continue
            ends = endpoints(line)
            for index, end in enumerate(ends):
                if old_pad.distance(Point(end)) > .004 or line['id'] in consumed:
                    continue
                consumed.add(line['id'])
                if old_pad.distance(Point(ends[1-index])) < .004:
                    break
                attachments.append((pin, line, end, ends[1-index]))
                break
    if any(not any(first['n'] == pin['n'] for first, *_ in attachments) for pin in updated['pins']):
        raise ValueError('pad has no local trace to reconnect')
    tracks = [line for line in baseline if line['id'] not in consumed]
    occupied = [(pin['net'], layers(pin), pad_shape(pin)) for part in parts.values() if part['des'] != ref for pin in part['pins']]
    occupied += [(via['net'], {1, 2, 15, 16}, Point(via['x']*MIL, via['y']*MIL).buffer(via['diameter']*MIL/2)) for via in vias]
    occupied += [(line['net'], {line['layer']}, LineString(endpoints(line)).buffer(line['width']*MIL/2)) for line in tracks]
    for pin in updated['pins']:
        pin_area = pad_shape(pin)
        if pin['layer'] == 12 and any(pin_area.distance(envelope(other)) < .15 for name, other in parts.items()
                                      if name != ref and other['layer'] != updated['layer']):
            raise ValueError(f'pad {pin["n"]} obstructs opposite-side assembly')
        if pin['layer'] in (1, 2) and any(
            pin_area.distance(Point(via['x']*MIL, via['y']*MIL)) < via['diameter']*MIL/2+.054
            for via in vias
        ):
            raise ValueError(f'pad {pin["n"]} violates SMD-to-via clearance')
        conflicts = {net for net, stack, area in occupied if net != pin['net'] and layers(pin) & stack and pin_area.distance(area) < .163}
        if conflicts:
            raise ValueError(f'pad {pin["n"]} crosses retained copper: {", ".join(sorted(conflicts))}')
        occupied.append((pin['net'], layers(pin), pin_area))
    new_lines, cost = [], Counter()
    for pin, line, old_start, anchor in attachments:
        layer = line['layer']
        if layer == 15:
            raise ValueError('Inner1 copper is protected')
        net = line['net']
        obstacles = STRtree([area for name, stack, area in occupied if name != net and layer in stack])
        start = (pin['x']*MIL, pin['y']*MIL)
        previous_length = math.dist(old_start, anchor)
        segments, length = stitch(start, anchor, line['width']*MIL, obstacles, previous_length + budget)
        cost[net] += length - previous_length
        for first, last in segments:
            new_lines.append(dict(net=net, layer=layer, width=line['width'], x1=first[0]/MIL, y1=first[1]/MIL,
                                  x2=last[0]/MIL, y2=last[1]/MIL, id=f'alignment-{ref}-{visits}-{len(new_lines)}'))
            occupied.append((net, {layer}, LineString([first, last]).buffer(line['width']*MIL/2)))
    if max(cost.values()) > budget:
        raise ValueError('net exceeds added-length budget')
    return updated, consumed, new_lines, cost


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('baseline', type=Path)
    parser.add_argument('intent', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    state = read(args.baseline/'final-native-state.json')
    parts = {part['des']: part for part in read(args.baseline/'final-native-model.json')['comps']}
    layout = read(args.baseline/'final-native-layout.json')
    intent = json.loads(args.intent.read_text())
    transaction = dict(baselineLines=[[line[key] for key in ('id','net','layer','x1','y1','x2','y2','width')] for line in state['lines']],
                       baselineVias=[[via[key] for key in ('id','net','x','y','diameter','drill')] for via in state['vias']],
                       baselineParts=[[part[key] for key in ('des','id','x','y','rot','layer')] for part in parts.values()],
                       poses={}, deleteLines=[], lines=[], strings=[], designators={})
    tracks = list(state['lines'])
    accepted, rejected = {}, {}
    for step in intent['placements']:
        ref = step['ref']
        for index, preferences in enumerate(step['preferences']):
            try:
                pose, removed, added, costs = candidate(parts, tracks, state['vias'], ref, preferences, step['budgetMm'], index)
            except ValueError as error:
                rejected.setdefault(ref, []).append([preferences, str(error)])
                continue
            tracks = [line for line in tracks if line['id'] not in removed] + added
            parts[ref] = pose
            transaction['poses'][ref] = {key:pose[key] for key in ('id','layer','x','y','rot','pins')}
            accepted[ref] = {'pose': preferences, 'addedMm': {net:round(delta, 3) for net, delta in costs.items()}}
            break
    base_ids = {line['id'] for line in state['lines']}
    transaction['deleteLines'] = sorted(base_ids - {line['id'] for line in tracks})
    transaction['lines'] = [line for line in tracks if line['id'] not in base_ids]
    for changes in intent.get('silk', []):
        if 'requires' in changes and changes['requires'] not in accepted:
            continue
        label = next(item for item in layout['strings'] if item['id'] == changes['id'])
        assert label['text'] == changes['text']
        transaction['strings'].append(dict(changes, x=changes['xMm']/MIL, y=changes['yMm']/MIL))
    for name, payload in [('alignment-transaction', transaction), ('alignment-metrics', dict(accepted=accepted, rejected=rejected)),
                          ('alignment-model', {'ok': True, 'value': {'comps': list(parts.values())}}),
                          ('alignment-state', {'ok': True, 'value': dict(state, lines=tracks)})]:
        (args.destination/f'{name}.json').write_text(json.dumps(payload, indent=2)+'\n')
    print(json.dumps(accepted, indent=2))
    if accepted.keys() != {step['ref'] for step in intent['placements']}:
        raise SystemExit(f'Unqualified placement: {rejected}')


if __name__ == '__main__':
    main()
