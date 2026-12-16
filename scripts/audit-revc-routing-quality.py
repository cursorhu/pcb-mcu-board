import argparse
import hashlib
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0, str(tool_root / 'free-router'))
from free_router.critical import read_copper


parser = argparse.ArgumentParser()
parser.add_argument('--session')
parser.add_argument('--state', default='reports/revc-critical-state.json')
parser.add_argument('--analysis')
parser.add_argument('--model', default='reports/revc-board-model.json')
parser.add_argument('--policy', default='design/revc-routing-quality-policy.json')
parser.add_argument('--out', default='reports/revc-routing-quality.json')
arguments = parser.parse_args()
policy_path = Path(arguments.policy)
model_path = Path(arguments.model)
policy = json.loads(policy_path.read_text())
parts = json.loads(model_path.read_text())['value']['comps']
sources = [policy_path, model_path, Path(__file__)]
geometry_path = Path('design/board-geometry.json')
geometry = json.loads(geometry_path.read_text())
offset_x, offset_y = geometry['width'] / 2, geometry['height'] / 2
sources.append(geometry_path)
native_board = Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
sources.append(native_board)
segments = []
vias = []
native = None
if arguments.session:
    session_path = Path(arguments.session)
    sources.append(session_path)
    copper = read_copper(session_path.read_text())
    layers = {'TopLayer': 1, 'Inner1': 15, 'Inner2': 16, 'BottomLayer': 2}
    for wire in copper['wires']:
        for start, finish in zip(wire['pts'], wire['pts'][1:]):
            segments.append(dict(net=wire['net'], layer=layers[wire['layer']], widthMm=wire['width'] * .0254,
                                 start=(start[0] * .0254 - offset_x, start[1] * .0254 - offset_y),
                                 finish=(finish[0] * .0254 - offset_x, finish[1] * .0254 - offset_y)))
    vias = [dict(net=via['net'], x=via['x'] * .0254 - offset_x, y=via['y'] * .0254 - offset_y) for via in copper['vias']]
else:
    state_path = Path(arguments.state)
    sources.append(state_path)
    native = json.loads(state_path.read_text())['value']
    segments = [dict(net=line['net'], layer=line['layer'], widthMm=line['width'] * .0254,
                     start=(line['x1'] * .0254, line['y1'] * .0254), finish=(line['x2'] * .0254, line['y2'] * .0254))
                for line in native['lines']]
    vias = [dict(net=via['net'], x=via['x'] * .0254, y=via['y'] * .0254) for via in native['vias']]

pads = defaultdict(list)
for part in parts:
    for pin in part['pins']:
        if pin.get('net'):
            pads[pin['net']].append(dict(name=part['des'] + '.' + pin['n'], x=pin['x'] * .0254,
                                         y=pin['y'] * .0254, layer=pin['layer']))
by_net = defaultdict(list)
for segment in segments:
    segment['lengthMm'] = math.dist(segment['start'], segment['finish'])
    by_net[segment['net']].append(segment)
findings = []
per_net = {}
ground_points = [(via['x'], via['y']) for via in vias if via['net'] == 'GND']
ground_points += [(pad['x'], pad['y']) for pad in pads['GND'] if pad['layer'] == 12]


def node(point):
    return tuple(round(value, 4) for value in point)


for net, wires in sorted(by_net.items()):
    net_vias = [via for via in vias if via['net'] == net]
    branches = defaultdict(list)
    for segment in wires:
        start, finish = segment['start'], segment['finish']
        if segment['lengthMm'] <= .0001:
            continue
        for origin, target in [(start, finish), (finish, start)]:
            branches[(segment['layer'], node(origin))].append((target[0] - origin[0], target[1] - origin[1]))
        if segment['widthMm'] < policy['minimumTrackWidthMm'] - .001:
            findings.append(dict(severity='block', check='track_below_fabrication_width', **segment))
    bends = []
    acute = []
    for (layer, coordinate), vectors in branches.items():
        if len(vectors) != 2:
            continue
        denominator = math.hypot(*vectors[0]) * math.hypot(*vectors[1])
        angle = math.degrees(math.acos(max(-1, min(1, sum(first * second for first, second in zip(*vectors)) / denominator))))
        if angle < 179:
            bends.append((layer, coordinate))
        if angle < 89:
            acute.append(dict(layer=layer, positionMm=coordinate, insideAngleDegrees=round(angle, 2)))
    if acute:
        findings.append(dict(severity='review', check='acute_two_segment_joint', net=net, joints=acute))
    short_bends = [segment for segment in wires if 0 < segment['lengthMm'] < policy['shortSegmentReviewMm']
                   and (segment['layer'], node(segment['start'])) in bends
                   and (segment['layer'], node(segment['finish'])) in bends]
    if short_bends:
        findings.append(dict(severity='review', check='short_zigzag_segment', net=net, count=len(short_bends)))
    length = sum(segment['lengthMm'] for segment in wires)
    summary = dict(lengthMm=round(length, 4), vias=len(net_vias), segments=len(wires), bends=len(bends),
                   shortZigzagSegments=len(short_bends), layers=sorted({segment['layer'] for segment in wires}))
    if len(pads[net]) == 2 and net not in policy['powerAndPlaneNets']:
        first, second = pads[net]
        direct = math.dist((first['x'], first['y']), (second['x'], second['y']))
        ratio = length / direct if direct > .01 else None
        summary['pointToPointCopperOverStraightRatio'] = round(ratio, 3) if ratio is not None else None
        if ratio is not None and ratio > policy['pointToPointDetourReviewRatio']:
            findings.append(dict(severity='review', check='point_to_point_detour', net=net, ratio=round(ratio, 3)))
        minimum_transitions = int(first['layer'] != second['layer'] and 12 not in [first['layer'], second['layer']])
        summary['endpointLayerTransitionLowerBound'] = minimum_transitions
        if len(net_vias) > policy['pointToPointViaReviewCount']:
            findings.append(dict(severity='review', check='point_to_point_via_budget', net=net,
                                 vias=len(net_vias), endpointLayerTransitionLowerBound=minimum_transitions))
    if re.search(policy['criticalNetPattern'], net):
        for via in net_vias:
            distance = min((math.dist((via['x'], via['y']), point) for point in ground_points), default=math.inf)
            if distance > policy['criticalReturnViaReviewDistanceMm']:
                findings.append(dict(severity='review', check='critical_transition_ground_distance', net=net,
                                     positionMm=[round(via['x'], 4), round(via['y'], 4)],
                                     nearestGroundThroughContactMm=round(distance, 3) if math.isfinite(distance) else None))
    per_net[net] = summary

metrics = None
if arguments.analysis:
    analysis_path = Path(arguments.analysis)
    sources.append(analysis_path)
    metrics = json.loads(analysis_path.read_text())['metrics']
    if metrics['routing']['unrouted']:
        findings.append(dict(severity='block', check='candidate_unrouted', count=metrics['routing']['unrouted']))
    for key in ['si_noref_crit_mm', 'si_return_missing', 'si_diff_unpaired_vias']:
        if metrics.get('si', {}).get(key, 0):
            findings.append(dict(severity='review', check=key, value=metrics['si'][key],
                                 geometryScope='free-router model; verify against actual rebuilt native fills'))
if native is not None:
    if native['arcs']:
        findings.append(dict(severity='block', check='copper_arc_metrics_require_extension', count=len(native['arcs'])))
    if native['drc']['violations']:
        findings.append(dict(severity='block', check='native_drc', count=len(native['drc']['violations'])))
pending = ['actual_reference_copper_continuity', 'usb_coupled_geometry_and_fabricator_impedance',
           'critical_power_loop_and_kelvin_native_guards', 'native_full_connectivity_and_drc',
           'via_drill_and_smd_clearance', 'human_visual_review']
report = dict(revision='RevC', candidate=arguments.session or arguments.state,
              reviewTriggers=policy, metrics=dict(totalLengthMm=round(sum(item['lengthMm'] for item in segments), 3),
              segments=len(segments), vias=len(vias)), analyzerMetrics=metrics,
              findings=findings, perNet=per_net, pendingMandatoryChecks=pending,
              geometricBlockersAbsent=not any(item['severity'] == 'block' for item in findings),
              qualityReviewClosed=False, fabricationReleased=False,
              measurementScope='Copper-over-straight ratio applies only to two-pad nets, includes branches and ignores via barrel length. Transition lower bound excludes obstacles. Ground distance is a review trigger, not proof of return continuity. Short zigzags count only bends at both ends; collinear subdivisions excluded.',
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources})
destination = Path(arguments.out)
destination.parent.mkdir(parents=True, exist_ok=True)
destination.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(dict(report=str(destination), metrics=report['metrics'], findings=len(findings),
                      blockers=sum(item['severity'] == 'block' for item in findings), qualityReviewClosed=False), indent=2))
raise SystemExit(not report['geometricBlockersAbsent'])
