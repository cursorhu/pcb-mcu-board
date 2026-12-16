import argparse
import hashlib
import json
import math
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('--moves')
parser.add_argument('--native', default='reports/pcb-pad-audit.json')
parser.add_argument('--out', default='reports/board-edge-pad-audit.json')
arguments = parser.parse_args()

geometry_path = Path('design/board-geometry.json')
if geometry_path.exists():
    geometry = json.loads(geometry_path.read_text())
    half_x, half_y = geometry['width'] / .0508, geometry['height'] / .0508
else:
    floorplan = json.loads(Path('output/pcb-work/floorplan.json').read_text())
    half_x, half_y = floorplan['board_half_x'], floorplan['board_half_y']
source_path = Path('output/pcb-work/work/board.json') if arguments.moves else Path(arguments.native)
raw = json.loads(source_path.read_text())
if arguments.moves:
    board = raw
else:
    if not raw.get('ok'):
        raise SystemExit('Native pad inventory invocation failed')
    board = {'comps': [dict(des=part['ref'], x=part['x'], y=part['y'], rot=part['rotation'],
                           pins=[{**pin, 'n': pin['number']} for pin in part['pins']])
                       for part in raw['value']['parts']]}
requested_moves = {}
if arguments.moves:
    move_data = json.loads(Path(arguments.moves).read_text())
    move_list = move_data.get('moves', []) if isinstance(move_data, dict) else move_data
    known = {component['des'] for component in board['comps']}
    if not move_list:
        raise SystemExit('Placement candidate has no moves')
    for move in move_list:
        if move['ref'] not in known or move['ref'] in requested_moves:
            raise SystemExit(f'Unknown or duplicate placement reference: {move["ref"]}')
        if any(not isinstance(move.get(key), (int, float)) or not math.isfinite(move[key]) for key in ['x', 'y', 'rot']):
            raise SystemExit(f'Invalid placement coordinates: {move["ref"]}')
        requested_moves[move['ref']] = move

outside = []
edge_margins = []
reference_margins = {}
for component in board['comps']:
    move = requested_moves.get(component['des'])
    center_x = move.get('x', component['x']) if move else component['x']
    center_y = move.get('y', component['y']) if move else component['y']
    rotation = move.get('rot', component['rot']) if move else component['rot']
    rotation_delta = math.radians(rotation - component['rot'])
    cos_rotation = math.cos(rotation_delta)
    sin_rotation = math.sin(rotation_delta)
    for pin in component['pins']:
        local_x = pin['x'] - component['x']
        local_y = pin['y'] - component['y']
        x = center_x + local_x * cos_rotation - local_y * sin_rotation
        y = center_y + local_x * sin_rotation + local_y * cos_rotation
        edge_margins.append(min(half_x - abs(x), half_y - abs(y)))
        margin = min(half_x - abs(x), half_y - abs(y))
        reference_margins[component['des']] = min(reference_margins.get(component['des'], margin), margin)
        if abs(x) > half_x or abs(y) > half_y:
            outside.append({
                'reference': component['des'],
                'pad': pin['n'],
                'net': pin['net'],
                'x_mil': round(x, 4),
                'y_mil': round(y, 4),
            })

result = {
    'source': str(source_path),
    'sourceSha256': hashlib.sha256(source_path.read_bytes()).hexdigest(),
    'scope': 'Pad centers against rectangular board bounds; native DRC checks copper clearances',
    'boardHalfSizeMil': {'x': half_x, 'y': half_y},
    'checkedPads': sum(len(component['pins']) for component in board['comps']),
    'moves': requested_moves,
    'minimumPadCenterEdgeMarginMil': round(min(edge_margins), 4) if edge_margins else None,
    'minimumPadCenterEdgeMarginByReferenceMil': {
        reference: round(margin, 4) for reference, margin in sorted(reference_margins.items())
    },
    'outsideOutline': outside,
    'passed': not outside,
}
Path(arguments.out).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
raise SystemExit(bool(outside))
