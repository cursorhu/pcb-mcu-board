import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree


parser=argparse.ArgumentParser()
parser.add_argument('base')
parser.add_argument('session')
parser.add_argument('destination')
parser.add_argument('--drop-net',action='append',default=[])
parser.add_argument('--state',required=True)
arguments=parser.parse_args()
tool_root=Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(tool_root/'free-router'))
from free_router.critical import inject_wiring,read_copper

source=Path(arguments.base).read_text()
copper=read_copper(Path(arguments.session).read_text())
movable={key:[item for item in items if item['type'] not in ['protect','fix','shove_fixed'] and item['net'] not in {'USB_DP','USB_DM',*arguments.drop_net}]
         for key,items in copper.items()}
pads=[]
for part in json.loads(Path('reports/revc-board-model.json').read_text())['value']['comps']:
    for pin in part['pins']:
        if pin['layer'] not in [1,2]:
            continue
        pad=pin['pad']
        if pad[0]=='POLYGON':
            values=[value*.0254 for value in pad[1] if isinstance(value,(float,int))]
            shape=Polygon(list(zip(values[::2],values[1::2])))
        else:
            shape=translate(rotate(box(-pad[1]*.0254/2,-pad[2]*.0254/2,pad[1]*.0254/2,pad[2]*.0254/2),pin['rotation'],origin=(0,0)),pin['x']*.0254,pin['y']*.0254)
        pads.append(shape)
rejected=[]
allowed=[]
for via in movable['vias']:
    center=Point(via['x']*.0254-25,via['y']*.0254-20)
    if via['padstack']!='via0' or any(center.distance(pad)<.3048+.05 for pad in pads):
        rejected.append(via)
    else:
        allowed.append(via)
movable['vias']=allowed
state_path=Path(arguments.state)
state_result=json.loads(state_path.read_text())
if not state_result.get('ok'):
    raise SystemExit('Native state invocation failed')
seed=state_result['value']
fixed=[]
for segment in seed['lines']:
    fixed.append((segment['net'],segment['layer'],LineString([(segment['x1']*.0254,segment['y1']*.0254),(segment['x2']*.0254,segment['y2']*.0254)]).buffer(segment['width']*.0254/2+.21)))
for via in seed['vias']:
    for layer in [1,2,15,16]:
        fixed.append((via['net'],layer,Point(via['x']*.0254,via['y']*.0254).buffer(via['diameter']*.0254/2+.21)))
index=STRtree([item[2] for item in fixed])
rejected_fixed=[]
layers={'TopLayer':1,'Inner1':15,'Inner2':16,'BottomLayer':2}
for kind in ['wires','vias']:
    retained=[]
    candidates=[]
    for item in movable[kind]:
        if kind=='wires':
            candidates.extend(dict(item,pts=[start,end]) for start,end in zip(item['pts'],item['pts'][1:]))
        else:
            candidates.append(item)
    for item in candidates:
        if kind=='wires':
            geometry=LineString([(point[0]*.0254-25,point[1]*.0254-20) for point in item['pts']]).buffer(item['width']*.0254/2)
            active=[layers[item['layer']]]
        else:
            geometry=Point(item['x']*.0254-25,item['y']*.0254-20).buffer(.3048)
            active=[1,2,15,16]
        conflicts=[int(position) for position in index.query(geometry,predicate='intersects') if fixed[position][0]!=item['net'] and fixed[position][1] in active]
        if kind=='vias':
            conflicts.extend(via['id'] for via in seed['vias'] if math.dist(
                [item['x']*.0254-25,item['y']*.0254-20],[via['x']*.0254,via['y']*.0254])<.762)
        if conflicts:
            rejected_fixed.append(dict(kind=kind,net=item['net'],conflicts=len(conflicts)))
        else:
            retained.append(item)
    movable[kind]=retained
result=inject_wiring(source,movable,'normal')
destination=Path(arguments.destination)
destination.parent.mkdir(parents=True,exist_ok=True)
destination.write_text(result)
receipt=dict(base=arguments.base,session=arguments.session,sourceSha256=hashlib.sha256(source.encode()).hexdigest(),
             nativeState=arguments.state,nativeStateSha256=hashlib.sha256(state_path.read_bytes()).hexdigest(),
             resultSha256=hashlib.sha256(result.encode()).hexdigest(),movableWires=len(movable['wires']),movableVias=len(movable['vias']),
             droppedNets=arguments.drop_net,rejectedVias=rejected,rejectedFixedCopperOverlaps=rejected_fixed,fixedCopperPolicy='Current native seed retained; only ordinary normal session copper appended')
destination.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
