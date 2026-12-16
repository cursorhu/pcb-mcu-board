import argparse
import json
import os
import sys
from pathlib import Path

root=Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(root/'free-router'))
from free_router.critical import read_copper

parser=argparse.ArgumentParser()
parser.add_argument('baseline',type=Path)
parser.add_argument('ses',type=Path)
parser.add_argument('prefix',type=Path)
args=parser.parse_args()
offset_x,offset_y=24,19.5
mil=.0254
layers={'TopLayer':1,'BottomLayer':2,'Inner1':15,'Inner2':16}
native=json.loads(args.baseline.read_text())['value']
copper=read_copper(args.ses.read_text())


def fmt(px,py):
    return round((px+offset_x)/mil*1000), round((py+offset_y)/mil*1000)


def key(net,layer,width,start,finish):
    return (net,layer,width,*sorted((start,finish)))


old_lines={key(line['net'],line['layer'],round(line['width']*1000),
              fmt(line['x1']*mil,line['y1']*mil),fmt(line['x2']*mil,line['y2']*mil)):line for line in native['lines']}
old_vias={(via['net'],*fmt(via['x']*mil,via['y']*mil)):via for via in native['vias']}
new_lines={}
new_vias={}
for wire in copper['wires']:
    points=wire['pts']
    for start,end in zip(points,points[1:]):
        if start!=end:
            identity=key(wire['net'],layers[wire['layer']],round(wire['width']*1000),
                         tuple(round(coordinate*1000) for coordinate in start),tuple(round(coordinate*1000) for coordinate in end))
            new_lines[identity]=(wire,start,end)
for via in copper['vias']:
    if via['padstack']!='via0':
        raise ValueError('Unexpected via padstack')
    new_vias[(via['net'],round(via['x']*1000),round(via['y']*1000))]=via
deletions={name:[{'id':item['id'],'net':item['net']} for identity,item in old.items() if identity not in new]
           for name,old,new in [('deleteLines',old_lines,new_lines),('deleteVias',old_vias,new_vias)]}
routes=[]
for identity,(wire,start,finish) in new_lines.items():
    if identity not in old_lines:
        routes.append(dict(name=f'fanout-{len(routes)+1}',net=wire['net'],layer=layers[wire['layer']],widthMil=wire['width'],
                           path=[[xx*mil-offset_x,yy*mil-offset_y] for xx,yy in (start,finish)]))
vias=[]
for identity,via in new_vias.items():
    if identity not in old_vias:
        vias.append(dict(name=f'fanout-via-{len(vias)+1}',net=via['net'],xMm=via['x']*mil-offset_x,
                         yMm=via['y']*mil-offset_y,diameterMil=24,drillMil=12))
args.prefix.with_suffix('.delete.json').write_text(json.dumps(deletions))
args.prefix.with_suffix('.add.json').write_text(json.dumps(dict(routes=routes,vias=vias)))
print('Delete',*(len(items) for items in deletions.values()),'add',len(routes),len(vias),
      'nets',sorted({item['net'] for item in routes+vias+deletions['deleteLines']+deletions['deleteVias']}))
