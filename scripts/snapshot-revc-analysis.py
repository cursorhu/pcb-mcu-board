import argparse
import hashlib
import json
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('--state', default='reports/revc-critical-state.json')
parser.add_argument('--dsn-export', default='output/revc-smoothed-native-dsn.json')
arguments = parser.parse_args()
state_path = Path(arguments.state)
export_path = Path(arguments.dsn_export)
model_path = Path('reports/revc-board-model.json')
board_path = Path('output/pcb-work/work/board.json')
native_path = Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
state_result = json.loads(state_path.read_text())
export_result = json.loads(export_path.read_text())
model_result = json.loads(model_path.read_text())
if not all(result.get('ok') for result in [state_result, export_result, model_result]):
    raise SystemExit('Native snapshot invocation failed')
state = state_result['value']
board = json.loads(board_path.read_text())
model = model_result['value']['comps']
if {part['des'] for part in model} != {part['des'] for part in board['comps']}:
    raise SystemExit('Analysis component inventory differs from native model')
expected = {part['des']: part for part in model}
for part in board['comps']:
    source = expected[part['des']]
    if any(abs(part[key] - source[key]) > .01 for key in ['x', 'y', 'rot']):
        raise SystemExit(f'Analysis component pose differs: {part["des"]}')
    if part['layer'] != source['layer'] or part['pins'] != source['pins']:
        raise SystemExit(f'Analysis component pins differ: {part["des"]}')
tracks_path = Path('output/pcb-work/work/tracks.json')
dsn_path = Path('output/pcb-work/work/analyze.dsn')
tracks = dict(lines=[[line[key] for key in ['net', 'layer', 'x1', 'y1', 'x2', 'y2', 'width']]
                     for line in state['lines']],
              vias=[[via[key] for key in ['net', 'x', 'y', 'diameter', 'drill']]
                    for via in state['vias']])
tracks_path.write_text(json.dumps(tracks, indent=2) + '\n')
dsn_path.write_text('\n'.join(line.rstrip() for line in export_result['value']['text'].splitlines()) + '\n')
sources = [state_path, export_path, model_path, board_path, native_path, tracks_path, dsn_path]
receipt = dict(nativeState=arguments.state, nativeExport=arguments.dsn_export,
               segments=len(tracks['lines']), vias=len(tracks['vias']),
               sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources},
               scope='Current native centerline snapshot; analytical planes still require actual fill verification')
Path('reports/revc-analysis-snapshot.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
