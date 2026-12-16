import argparse
import heapq
import json
import math
import os
import sys
from collections import defaultdict
from itertools import combinations, pairwise
from pathlib import Path

from revc_floorplan_geometry import LAYER, MIL, pad_shape
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points


def route_path(tracks, vias, pins):
    graph = defaultdict(list)
    stations = [set() for track in tracks]
    track_shapes = [LineString([track[0], track[1]]) for track in tracks]

    def edge(first, second, length, layer=None, via=None):
        graph[first].append((second, length, layer, via))
        graph[second].append((first, length, layer, via))

    def station(index, point):
        offset = round(track_shapes[index].project(point), 8)
        stations[index].add(offset)
        return index, offset

    for first, second in combinations(range(len(tracks)), 2):
        if tracks[first][2] != tracks[second][2]:
            continue
        a_shape, b_shape = track_shapes[first], track_shapes[second]
        a_contact, b_contact = nearest_points(a_shape, b_shape)
        gap = a_contact.distance(b_contact)
        if gap <= tracks[first][3] + tracks[second][3] + .0001:
            edge(station(first, a_contact), station(second, b_contact), gap, tracks[first][2])

    for index, track in enumerate(track_shapes):
        layer, radius = tracks[index][2:]
        for via_index, (center, via_radius) in enumerate(vias):
            point = Point(center)
            gap = track.distance(point)
            if gap <= radius + via_radius + .0001:
                edge(station(index, point), ('via', via_index, layer), gap, layer)
        for pin_index, pin in enumerate(pins):
            if pin['layer'] not in (12, layer):
                continue
            center = Point(pin['x'] * MIL, pin['y'] * MIL)
            shape = pad_shape(pin)
            if track.distance(shape) <= radius + .0001:
                possible = track.intersection(shape.buffer(radius + .0001))
                contact = nearest_points(possible, center)[0]
                edge(station(index, contact), ('pin', pin_index), contact.distance(center), layer)

    for index, (center, radius) in enumerate(vias):
        point = Point(center)
        for first, second in combinations(LAYER, 2):
            edge(('via', index, first), ('via', index, second), 0, via=index)
        for pin_index, pin in enumerate(pins):
            if point.distance(pad_shape(pin)) <= radius + .0001:
                pin_center = Point(pin['x'] * MIL, pin['y'] * MIL)
                for layer in LAYER if pin['layer'] == 12 else [pin['layer']]:
                    edge(('via', index, layer), ('pin', pin_index), point.distance(pin_center), layer)

    for index, points in enumerate(stations):
        for start, end in pairwise(sorted(points)):
            edge((index, start), (index, end), end - start, tracks[index][2])

    source, sink = ('pin', 0), ('pin', 1)
    distances = {source: (0, 0)}
    previous = {}
    queue = [(0, 0, 0, source)]
    sequence = 0
    while queue:
        length, transitions, _, node = heapq.heappop(queue)
        if node == sink:
            break
        if (length, transitions) != distances[node]:
            continue
        for neighbor, span, layer, via in graph[node]:
            cost = (length + span, transitions + (via is not None))
            if cost < distances.get(neighbor, (math.inf, math.inf)):
                distances[neighbor] = cost
                previous[neighbor] = (node, span, layer, via)
                sequence += 1
                heapq.heappush(queue, (*cost, sequence, neighbor))
    if sink not in distances:
        return None
    lengths = defaultdict(float)
    used_vias = set()
    node = sink
    while node != source:
        node, span, layer, via = previous[node]
        if layer is not None:
            lengths[LAYER[layer]] += span
        if via is not None:
            used_vias.add(via)
    return lengths, len(used_vias)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True, type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--state', type=Path)
    source.add_argument('--session', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    model = json.loads(args.model.read_text())['value']['comps']
    tracks, vias, pins = (defaultdict(list) for _ in range(3))
    for part in model:
        for pin in part['pins']:
            if pin['net'].startswith('GPIO_'):
                pins[pin['net']].append({**pin, 'reference': f'{part["des"]}.{pin["n"]}'})

    if args.state:
        state = json.loads(args.state.read_text())['value']
        if any(arc['net'] in pins for arc in state['arcs']):
            parser.error('GPIO copper arcs must be measured explicitly')
        for line in state['lines']:
            tracks[line['net']].append(((line['x1'] * MIL, line['y1'] * MIL),
                                        (line['x2'] * MIL, line['y2'] * MIL), line['layer'], line['width'] * MIL / 2))
        for via in state['vias']:
            vias[via['net']].append(((via['x'] * MIL, via['y'] * MIL), via['diameter'] * MIL / 2))
    else:
        tools = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
        sys.path.insert(0, str(tools / 'free-router'))
        from free_router.critical import read_copper

        board = json.loads(Path('design/board-geometry.json').read_text())
        copper = read_copper(args.session.read_text())
        layers = {name: number for number, name in LAYER.items()}

        def position(x_coord, y_coord):
            return x_coord * MIL - board['width'] / 2, y_coord * MIL - board['height'] / 2

        for wire in copper['wires']:
            for start, end in pairwise(wire['pts']):
                tracks[wire['net']].append((position(*start), position(*end), layers[wire['layer']], wire['width'] * MIL / 2))
        for via in copper['vias']:
            if via['net'] in pins and via['padstack'] != 'via0':
                parser.error(f'Unknown GPIO via geometry: {via["padstack"]}')
            vias[via['net']].append((position(via['x'], via['y']), 12 * MIL))

    report = {}
    for net, endpoints in sorted(pins.items()):
        if len(endpoints) != 2 or sum(pin['reference'].startswith('U1.') for pin in endpoints) != 1:
            parser.error(f'{net} does not connect one MCU pin to one expansion pin')
        direct = math.dist(*[(pin['x'] * MIL, pin['y'] * MIL) for pin in endpoints])
        entry = dict(pins=[pin['reference'] for pin in endpoints], straightMm=round(direct, 3),
                     totalVias=len(vias[net]), totalInner2CopperMm=round(sum(
                         math.dist(track[0], track[1]) for track in tracks[net] if track[2] == 16), 3))
        path = route_path(tracks[net], vias[net], endpoints)
        if path is not None:
            lengths, used_vias = path
            length = sum(lengths.values())
            entry.update(pathMm=round(length, 3), detour=round(length / direct, 4),
                         pathVias=used_vias, pathLayersMm={name: round(span, 3) for name, span in sorted(lengths.items())})
        report[net] = entry
    missing = [net for net, result in report.items() if 'pathMm' not in result]
    args.out.write_text(json.dumps(dict(unconnected=missing, paths=report), indent=2) + '\n')
    return bool(missing)


if __name__ == '__main__':
    raise SystemExit(main())
