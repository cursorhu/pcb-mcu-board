import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('source')
parser.add_argument('destination')
arguments = parser.parse_args()
tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0, str(tool_root / 'free-router'))
from free_router.critical import _pcb, _splice, _tree

source_path = Path(arguments.source)
source = source_path.read_text()
board = _pcb(_tree(source))
blocks = board.kids('wiring')
if len(blocks) != 1:
    raise SystemExit('Expected one wiring block')
identities = []
counts = {}
for kind in ['wire', 'via']:
    items = blocks[0].kids(kind)
    counts[kind] = len(items)
    for item in items:
        text = re.sub(r'\s+', ' ', source[item.s:item.e])
        identities.append(re.sub(r'\(type [^)]+\)', '', text))
if len(identities) != len(set(identities)):
    raise SystemExit('Duplicate copper objects in router input')
rules_path = Path('design/fabrication-rules.json')
rules = json.loads(rules_path.read_text())
clearance = rules['minimumCopperClearanceMm'] / .0254
edits = []
aligned = []
for item in board.kids('network')[0].kids('class'):
    text = source[item.s:item.e]
    name = re.match(r'\(class\s+("[^"]+"|[^\s)]+)', text)[1].strip('"')
    if name in {'CAN_H', 'CAN_L', 'LIN_BUS'}:
        text = re.sub(r'\(clearance\s+[^)]+\)', f'(clearance {clearance:.6f})', text)
        edits.append((item.s, item.e, text))
        aligned.append(name)
source = _splice(source, edits)
board = _pcb(_tree(source))
structure = board.kids('structure')[0]
dimensions = json.loads(Path('design/board-geometry.json').read_text())
width = dimensions['width'] / .0254
height = dimensions['height'] / .0254
inset = (rules['minimumCopperToBoardEdgeMm'] - rules['minimumCopperClearanceMm']) / .0254
rectangles = [(0, 0, width, inset), (0, height-inset, width, height),
              (0, 0, inset, height), (width-inset, 0, width, height)]
guards = '\n'.join(f'    (via_keepout FAB_EDGE_{index} (rect signal {left:.6f} {bottom:.6f} {right:.6f} {top:.6f}))'
                   for index, (left, bottom, right, top) in enumerate(rectangles))
source = _splice(source, [(structure.e-1, structure.e-1, '\n'+guards+'\n')])
destination = Path(arguments.destination)
if destination.exists():
    raise SystemExit('Choose a new destination')
destination.write_text(source)
report = dict(source=str(source_path), inputSha256=hashlib.sha256(source_path.read_bytes()).hexdigest(),
              output=str(destination), outputSha256=hashlib.sha256(source.encode()).hexdigest(),
              copperCounts=counts, exactDuplicateObjects=0, alignedClearanceNets=aligned,
              clearanceMm=rules['minimumCopperClearanceMm'], edgeCopperClearanceMm=rules['minimumCopperToBoardEdgeMm'],
              fixedInputDrcRequired=True, nativeImportPerformed=False, fabricationReleased=False)
destination.with_suffix('.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
