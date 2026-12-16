import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path[:0]=['output/tools/python-deps','scripts']
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree
from pcb_drill_geometry import component_drill_envelopes

parser=argparse.ArgumentParser()
parser.add_argument('model',type=Path)
parser.add_argument('state',type=Path)
parser.add_argument('spec',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args()
mil=.0254
state=json.loads(args.state.read_text())
components=json.loads(args.model.read_text())['value']['comps']
spec=json.loads(args.spec.read_text())
layers={1,2,15,16}
pins={}
terminals={}
shapes=[]
removed_candidates={}
drills=[item['shape'] for item in component_drill_envelopes(components)]
body={part['des']:part for part in components}
radius=.3048
margin=.158
width=.1524
movable=set(spec.get('movable',[]))
protected=set(spec.get('protected',[]))


def geom(pin):
    pad=pin['pad']
    if pad[0]=='POLYGON':
        coordinates=[value*mil for value in pad[1] if isinstance(value,(float,int))]
        return Polygon(list(zip(coordinates[::2],coordinates[1::2])))
    horizontal,vertical=pad[1]*mil,pad[2]*mil
    if pad[0]=='OVAL':
        pad_radius=min(horizontal,vertical)/2
        extent=abs(horizontal-vertical)/2
        shape=LineString([(-extent,0),(extent,0)] if horizontal>=vertical else [(0,-extent),(0,extent)]).buffer(pad_radius)
    elif pad[0]=='ELLIPSE':
        shape=scale(Point(0,0).buffer(1),horizontal/2,vertical/2)
    elif pad[0]=='RECT':
        shape=box(-horizontal/2,-vertical/2,horizontal/2,vertical/2)
    else:
        raise ValueError(pad)
    return translate(rotate(shape,pin['rotation'],origin=(0,0)),pin['x']*mil,pin['y']*mil)


for part in components:
    for pin in part['pins']:
        label=f'{part["des"]}.{pin["n"]}'
        shape=geom(pin)
        pin_layers=layers if pin['layer']==12 else {pin['layer']}
        shapes.append((pin['net'],pin_layers,shape,'pad'))
        pins[label]=(part,pin,shape)
        terminals.setdefault(pin['net'],[]).append((label,pin['x']*mil,pin['y']*mil))
    for fill in part['geometry'].get('fills',[]):
        if fill.get('layerId')!=12:
            continue
        for contour in fill.get('path',[]):
            if contour[0]=='CIRCLE':
                dx,dy,keep=contour[1:]
                if part['layer']==2:
                    dy=-dy
                angle=math.radians(part['rot'])
                drills.append(Point((part['x']+dx*math.cos(angle)-dy*math.sin(angle))*mil,
                                    (part['y']+dx*math.sin(angle)+dy*math.cos(angle))*mil).buffer(keep*mil))

fixed=[]
for item in state['value']['lines']:
    if item['net'] not in spec['drop']:
        fixed.append(item)
        points=[(item[f'x{end}']*mil,item[f'y{end}']*mil) for end in (1,2)]
        shapes.append((item['net'],{item['layer']},LineString(points).buffer(item['width']*mil/2),'line'))
        if item['net'] in movable and item['id'] not in protected:
            removed_candidates[len(shapes)-1]=item['id']
state['value']['lines']=fixed
fixed=[]
for item in state['value']['vias']:
    if item['net'] not in spec['drop']:
        fixed.append(item)
        point=Point(item['x']*mil,item['y']*mil)
        if item['net'] in movable and item['id'] not in protected:
            removed_candidates[len(shapes)]=item['id']
        else:
            drills.append(point.buffer(item['drill']*mil/2))
        shapes.append((item['net'],layers,point.buffer(item['diameter']*mil/2),'via'))
state['value']['vias']=fixed
for entry in ((-21.7,16.5),(21.7,16.5),(-21.7,-16.5),(21.7,-16.5)):
    drills.append(Point(*entry).buffer(2.0))
shape_tree=STRtree([item[2] for item in shapes])
drill_tree=STRtree(drills)
power=json.loads(Path('design/g431-power-pours.json').read_text())['pours']
for rule in power:
    rule['shape']=box(rule['x0'],rule['y0'],rule['x1'],rule['y1'])


def is_safe(line,point,net,layer):
    displaced=set()
    if not (-23.37<point.x<23.37 and -18.87<point.y<18.87):
        return None
    if drill_tree.query(point.buffer(.46),predicate='intersects').size:
        return None
    for index in shape_tree.query(point.buffer(radius+margin),predicate='intersects'):
        foreign,_,geometry,kind=shapes[index]
        if (foreign!=net or kind=='via') and point.distance(geometry)<radius+margin:
            if index not in removed_candidates:
                return None
            displaced.add(removed_candidates[index])
        if kind=='pad' and point.distance(geometry)<radius+.056:
            return None
    for index in shape_tree.query(line.buffer(width/2+margin),predicate='intersects'):
        foreign,metal,_,_=shapes[index]
        if layer in metal and foreign!=net:
            if index not in removed_candidates:
                return None
            displaced.add(removed_candidates[index])
    if not all((rule['net']==net or point.distance(rule['shape'])>=radius+margin) and
               (layer!=2 or rule['net']==net or line.distance(rule['shape'])>=width/2+margin) for rule in power):
        return None
    return displaced


choices={}
for label,option in spec['fanout'].items():
    part,pin,_=pins[label]
    px,py=pin['x']*mil,pin['y']*mil
    net=pin['net']
    angle=option['angle']
    radians=math.radians(angle)
    ux,uy=math.cos(radians),math.sin(radians)
    targets=[(xx,yy) for other,xx,yy in terminals[net] if other!=label]
    candidates=[]
    for sense in option.get('sides',[1,-1]):
        step=option.get('step',.1)
        for distance_idx in range(math.ceil(.85/step),math.ceil(option.get('depth',58)*.1/step)):
            distance=distance_idx*step
            for slide_idx in [0]+[sign*index for index in range(1,21) for sign in (-1,1)]:
                slide=slide_idx*.1
                turns=[.6] if not slide else [.6,.64,.9,1.22,1.6,2.1,2.65,3.2,3.75,4.3,4.8,5.4]
                for stem in turns:
                    if stem+abs(slide)>distance:
                        continue
                    local=[(0,0),(distance*sense,slide)] if not slide else [(0,0),(stem*sense,0),((stem+abs(slide))*sense,slide),(distance*sense,slide)]
                    path=list(dict.fromkeys((round(px+normal*ux-lateral*uy,5),round(py+normal*uy+lateral*ux,5)) for normal,lateral in local))
                    point=Point(*path[-1])
                    line=LineString(path)
                    if 'window' in option and not box(*option['window']).covers(point):
                        continue
                    displaced=is_safe(line,point,net,pin['layer'])
                    if displaced is None:
                        continue
                    length=line.length
                    target_cost=min((math.dist(path[-1],target) for target in targets),default=0)
                    preferred=option.get('prefer',0)
                    score=length+.17*target_cost+.1*bool(slide)+(.55 if preferred and preferred!=sense else 0)+1.25*len(displaced)
                    candidates.append((score,point,line,path,net,pin['layer'],displaced))
                    break
    candidates.sort(key=lambda item:item[0])
    varied=[]
    bucket=defaultdict(int)
    for candidate in candidates:
        point=candidate[1]
        key=(round(point.x/.2),round(point.y/.2))
        if bucket[key]>=1:
            continue
        bucket[key]+=1
        varied.append(candidate)
    choices[label]=varied[:180]
    print(label,net,len(candidates),[(round(point.x,3),round(point.y,3)) for _,point,*_ in varied[:5]],flush=True)
    if not candidates and spec.get('diagnose'):
        for distance in [1.0,1.3,1.6,1.9,2.2,2.5]:
            direction=option.get('sides',[1])[0]
            point=Point(px+direction*distance*ux,py+direction*distance*uy)
            path=LineString([(px,py),(point.x,point.y)])
            blocked_sites=[(name,sorted(z),kind,geometry.bounds) for index in shape_tree.query(point.buffer(radius+margin),predicate='intersects')
                           for name,z,geometry,kind in [shapes[index]] if name!=net or kind=='pad']
            blocked_path=[(name,kind) for index in shape_tree.query(path.buffer(width/2+margin),predicate='intersects')
                          for name,z,geometry,kind in [shapes[index]] if pin['layer'] in z and name!=net]
            print('    ',(round(point.x,2),round(point.y,2)),[(n,z,k,tuple(round(v,2) for v in b)) for n,z,k,b in blocked_sites],blocked_path)


def compatible(first,second):
    _,p1,l1,_,n1,z1,_=first
    _,p2,l2,_,n2,z2,_=second
    if p1.distance(p2)<max(.615,2*radius+margin if n1!=n2 else 0):
        return False
    if n1==n2:
        return True
    if p1.distance(l2)<radius+width/2+margin or p2.distance(l1)<radius+width/2+margin:
        return False
    return z1!=z2 or l1.distance(l2)>=width+margin


attempts=0
def place(options, selected):
    global attempts
    if not options:
        return selected
    attempts+=1
    if attempts>8000:
        return None
    label,items=min(options.items(),key=lambda item:len(item[1]))
    remaining={name:candidates for name,candidates in options.items() if name!=label}
    for seed in items:
        filtered={name:[candidate for candidate in candidates if compatible(seed,candidate)] for name,candidates in remaining.items()}
        if any(not candidates for candidates in filtered.values()):
            continue
        result=place(filtered,selected|{label:seed})
        if result is not None:
            return result
    return None


result=place(choices,{})
if result is None:
    raise SystemExit(f'No simultaneous fanout after {attempts} branches')
receipt={}
displaced=set().union(*(item[-1] for item in result.values()))
for field in ('lines','vias'):
    print('Freed',field,sorted({item['net'] for item in state['value'][field] if item['id'] in displaced}))
    state['value'][field]=[item for item in state['value'][field] if item['id'] not in displaced]
for label,(_,point,line,path,net,layer,_) in result.items():
    receipt[label]={'net':net,'path':path,'layer':layer}
    for i,((x0,y0),(x1,y1)) in enumerate(zip(path,path[1:])):
        state['value']['lines'].append(dict(id=f'{label}-{i}',net=net,layer=layer,x1=x0/mil,y1=y0/mil,x2=x1/mil,y2=y1/mil,width=width/mil))
    state['value']['vias'].append(dict(id=f'{label}-via',net=net,x=point.x/mil,y=point.y/mil,diameter=24,drill=12))
args.output.write_text(json.dumps(state))
args.output.with_suffix('.fanout.json').write_text(json.dumps(receipt,indent=2))
