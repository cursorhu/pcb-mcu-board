import itertools
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0,'output/tools/python-deps')
import numpy as np
from shapely.affinity import rotate, translate
from shapely.geometry import box, Point, LineString
from shapely.strtree import STRtree

mil=.0254
state=json.loads(Path('reports/g431-current-native-state.json').read_text())['value']
parts={part['des']:part for part in json.loads(Path('reports/revc-board-model.json').read_text())['value']['comps']}
config=json.loads(Path(sys.argv[1]).read_text())
action=config['pack']


def base(part):
    geometry=part['geometry']
    bounds=[geometry['bodyBBox'],*[pad['bbox'] for pad in geometry['pads']]]
    return box(min(bb['minX'] for bb in bounds)*mil,min(bb['minY'] for bb in bounds)*mil,
               max(bb['maxX'] for bb in bounds)*mil,max(bb['maxY'] for bb in bounds)*mil)


def envelope(part, x=None, y=None, angle=None, layer=None):
    layer=part['layer'] if layer is None else layer
    x=part['x']*mil if x is None else x
    y=part['y']*mil if y is None else y
    angle=part['rot'] if angle is None else angle
    shape=base(part)
    if layer==2:
        x0,y0,x1,y1=shape.bounds
        shape=box(x0,-y1,x1,-y0)
    return translate(rotate(shape,angle,origin=(0,0)),x,y)


obstacles=defaultdict(list)
for part in parts.values():
    if part['des'] in action:
        continue
    location=config.get('fixed',{}).get(part['des'])
    shape=envelope(part,*(location or [])).buffer(.12)
    for layer in ({1,2} if any(pin['layer']==12 for pin in part['pins']) else {location[-1] if location else part['layer']}):
        obstacles[layer].append(shape)

copper=[(line['id'],line['net'],line['layer'],LineString([(line[f'x{end}']*mil,line[f'y{end}']*mil) for end in (1,2)]).buffer(line['width']*mil/2)) for line in state['lines']]
copper.extend((via['id'],via['net'],0,Point(via['x']*mil,via['y']*mil).buffer(via['diameter']*mil/2)) for via in state['vias'])
copper=[entry for entry in copper if entry[1] not in config.get('drop',[]) and entry[0] not in config.get('remove',[])]
trees={layer:STRtree(obstacles[layer]) for layer in (1,2)}
traces=STRtree([entry[-1] for entry in copper])
choices={}
for ref,args in action.items():
    x0,y0,x1,y1=args['range']
    part=parts[ref]
    original=math.radians(part['rot'])
    candidates=[]
    for layer,angle in itertools.product(args.get('layer',[part['layer']]),args.get('angles',[0,90,180,270])):
        relative=[]
        for pin in part['pins']:
            dx,dy=(pin['x']-part['x'])*mil,(pin['y']-part['y'])*mil
            local_x=dx*math.cos(original)+dy*math.sin(original)
            local_y=dy*math.cos(original)-dx*math.sin(original)
            flip=layer!=part['layer']
            if flip:
                local_y*=-1
            rotation=math.radians(angle)
            rx=local_x*math.cos(rotation)-local_y*math.sin(rotation)
            ry=local_x*math.sin(rotation)+local_y*math.cos(rotation)
            width,height=pin['pad'][1]*mil,pin['pad'][2]*mil
            shape=rotate(box(-width/2,-height/2,width/2,height/2),angle+(pin['rotation']-part['rot'])*(-1 if flip else 1),origin=(0,0))
            relative.append((pin,rx,ry,translate(shape,rx,ry)))
        body=envelope(part,0,0,angle,layer)
        for xx,yy in itertools.product(np.arange(x0,x1+.001,.25),np.arange(y0,y1+.001,.25)):
            placed=translate(body,xx,yy)
            if trees[layer].query(placed,predicate='intersects').size:
                continue
            hit=set()
            score=0
            for pin,rx,ry,shape in relative:
                placed_pad=translate(shape,xx,yy)
                if pin['n'] in args['anchors']:
                    ax,ay,weight=args['anchors'][pin['n']]
                    score+=weight*math.hypot(xx+rx-ax,yy+ry-ay)
                for index in traces.query(placed_pad.buffer(.158),predicate='intersects'):
                    identity,net,on_layer,geometry=copper[index]
                    if on_layer not in (0,layer) or (net==pin['net'] and on_layer):
                        continue
                    hit.add((net,identity))
            if any(net not in config.get('release',[]) for net,_ in hit):
                continue
            score+=sum(config.get('cost',{}).get(net,1.5) for net,_ in hit)
            candidates.append((score,(round(float(xx),3),round(float(yy),3),angle,layer),placed,sorted(hit)))
    candidates.sort(key=lambda item:item[0])
    choices[ref]=candidates
    print(ref,len(candidates),[(round(s,2),p,h) for s,p,_,h in candidates[:4]],flush=True)

outputs=[]
steps=0
def pack(options, selected, cost):
    global steps
    if not options:
        outputs.append((cost,selected))
        return
    steps+=1
    if steps>12000 or len(outputs)>=70:
        return
    label,items=min(options.items(),key=lambda item:len(item[1]))
    rest={name:entries for name,entries in options.items() if name!=label}
    for score,coords,shape,hits in items:
        next_options={name:[entry for entry in entries if entry[1][-1]!=coords[-1] or shape.distance(entry[2])>=.12] for name,entries in rest.items()}
        if any(not entries for entries in next_options.values()):
            continue
        pack(next_options,selected|{label:(coords,shape,hits)},cost+score)
        if steps>12000 or len(outputs)>=70:
            break

pack(choices,{},0.)
if not outputs:
    raise SystemExit(f'No geometry packing after {steps} steps')
for i,(cost,arrangement) in enumerate(sorted(outputs,key=lambda item:item[0])[:12]):
    result={key:value for key,value in config.items() if key not in ['pack','fixed']}
    result['place']=config.get('fixed',{})|{ref:item[0] for ref,item in arrangement.items()}
    print(i,round(cost,2),result['place'])
    Path(sys.argv[2]+f'-{i}.json').write_text(json.dumps(result,indent=2))
