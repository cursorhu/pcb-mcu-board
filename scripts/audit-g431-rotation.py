import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely.geometry import LineString


def match(costs):
    count = len(costs)
    rows, columns = [0.] * (count + 1), [0.] * (count + 1)
    matched, previous = [0] * (count + 1), [0] * (count + 1)
    for row in range(1, count + 1):
        matched[0], column = row, 0
        distance, used = [math.inf] * (count + 1), [False] * (count + 1)
        while True:
            used[column] = True
            active, delta, following = matched[column], math.inf, 0
            for candidate in range(1, count + 1):
                if used[candidate]:
                    continue
                cost = costs[active - 1][candidate - 1] - rows[active] - columns[candidate]
                if cost < distance[candidate]:
                    distance[candidate], previous[candidate] = cost, column
                if distance[candidate] < delta:
                    delta, following = distance[candidate], candidate
            for candidate in range(count + 1):
                if used[candidate]:
                    rows[matched[candidate]] += delta
                    columns[candidate] -= delta
                else:
                    distance[candidate] -= delta
            column = following
            if matched[column] == 0:
                break
        while column:
            following = previous[column]
            matched[column], column = matched[following], following
    return [matched[column] - 1 for column in range(1, count + 1)]


def metrics(source_points, target_points, assignment):
    wires = [LineString([source_points[source], target_points[target]])
             for target, source in enumerate(assignment)]
    return dict(totalAirwireMm=round(sum(wire.length for wire in wires), 6),
                longestAirwireMm=round(max(wire.length for wire in wires), 6),
                squaredDistanceObjectiveMm2=round(sum(wire.length ** 2 for wire in wires), 6),
                straightAirwireCrossings=sum(first.crosses(second) for index, first in enumerate(wires)
                                             for second in wires[:index]))


def main():
    model_path = Path('reports/revc-board-model.json')
    parts = {part['des']: part for part in json.loads(model_path.read_text())['value']['comps']}
    mcu = parts['U1']
    sources = sorted([pin for pin in mcu['pins'] if pin['net'].startswith('GPIO_')], key=lambda pin: pin['net'])
    targets = [pin for reference in ['J11', 'J12'] for pin in parts[reference]['pins']
               if pin['net'].startswith('GPIO_')]
    if len(sources) != 54 or {pin['net'] for pin in sources} != {pin['net'] for pin in targets}:
        raise ValueError('Expected 54 unique MCU-to-header GPIO networks')
    target_points = [(pin['x'] * .0254, pin['y'] * .0254) for pin in targets]
    source_names = [pin['net'] for pin in sources]
    actual_assignment = [source_names.index(pin['net']) for pin in targets]
    scenarios = {}
    for angle in [0, 45]:
        delta = math.radians(angle - mcu['rot'])
        source_points = [((mcu['x'] + (pin['x'] - mcu['x']) * math.cos(delta)
                           - (pin['y'] - mcu['y']) * math.sin(delta)) * .0254,
                          (mcu['y'] + (pin['x'] - mcu['x']) * math.sin(delta)
                           + (pin['y'] - mcu['y']) * math.cos(delta)) * .0254) for pin in sources]
        costs = [[math.dist(source, target) ** 2 for target in target_points] for source in source_points]
        optimized_assignment = match(costs)
        scenarios[str(angle)] = dict(samePinAssignment=metrics(source_points, target_points, actual_assignment),
                                      optimizedAssignment=metrics(source_points, target_points, optimized_assignment),
                                      optimizedPinChanges=sum(first != second for first, second in
                                                              zip(optimized_assignment, actual_assignment)))
    baseline, rotated = scenarios['0']['optimizedAssignment'], scenarios['45']['optimizedAssignment']
    geometry = json.loads(Path('design/board-geometry.json').read_text())
    report = dict(boardSizeMm=[geometry['width'], geometry['height']], mcu='STM32G431VBT6', actualRotation=mcu['rot'], gpioCount=len(sources),
                  scope='Unrouted straight-line geometry only; both angles use the same MCU center, header positions and minimum squared-distance assignment method',
                  scenarios=scenarios, optimized45Vs0LengthPercent=round(
                      (rotated['totalAirwireMm'] / baseline['totalAirwireMm'] - 1) * 100, 4),
                  physicalRouteComparisonComplete=False, fabricationReleased=False,
                  sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                                for path in [model_path, Path(__file__)]})
    Path('reports/g431-rotation-comparison.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
