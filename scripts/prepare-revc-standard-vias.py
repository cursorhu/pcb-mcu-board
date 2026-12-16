import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, translate
from shapely.geometry import Polygon, box

parser=argparse.ArgumentParser()
parser.add_argument('source')
parser.add_argument('destination')
parser.add_argument('--model', type=Path, default=Path('reports/revc-board-model.json'))
arguments=parser.parse_args()
tool_root=Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(tool_root/'free-router'))
from free_router.critical import _pcb,_splice,_tree

source=Path(arguments.source).read_text()
structure=_pcb(_tree(source)).kids('structure')[0]
rules=json.loads(Path('design/fabrication-rules.json').read_text())
keepouts=[]
board_geometry=json.loads(Path('design/board-geometry.json').read_text())
offset_x=board_geometry['width']/2/.0254
offset_y=board_geometry['height']/2/.0254
for part in json.loads(arguments.model.read_text())['value']['comps']:
    for pin in part['pins']:
        if pin['layer'] not in [1,2]:
            continue
        pad=pin['pad']
        if pad[0]=='POLYGON':
            values=[value for value in pad[1] if isinstance(value,(float,int))]
            shape=Polygon(list(zip(values[::2],values[1::2])))
        else:
            shape=translate(rotate(box(-pad[1]/2,-pad[2]/2,pad[1]/2,pad[2]/2),pin['rotation'],origin=(0,0)),pin['x'],pin['y'])
        guard=(rules['minimumViaCopperToSmdCopperMm']-rules['minimumCopperClearanceMm'])/.0254
        guarded=shape.buffer(guard,join_style=2)
        if guarded.is_empty:
            raise ValueError(f'Empty via guard for {part["des"]}.{pin["n"]}')
        coordinates=' '.join(f'{horizontal+offset_x:.5f} {vertical+offset_y:.5f}' for horizontal,vertical in guarded.exterior.coords)
        keepouts.append(f'    (via_keepout STD_{part["des"]}_{pin["n"]} (polygon signal 0 {coordinates}))')
result=_splice(source,[(structure.e-1,structure.e-1,'\n'+'\n'.join(keepouts)+'\n  ')])
destination=Path(arguments.destination)
destination.parent.mkdir(parents=True,exist_ok=True)
destination.write_text(result)
print(json.dumps(dict(viaKeepouts=len(keepouts),source=arguments.source,destination=arguments.destination,
                      padEnvelopeExpansionMm=guard*.0254,
                      clearancePolicy='Compensated router keepout clearance; independent via and native audits remain mandatory',
                      sha256=hashlib.sha256(result.encode()).hexdigest()),indent=2))
