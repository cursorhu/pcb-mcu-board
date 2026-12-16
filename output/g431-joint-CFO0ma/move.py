import json
import math
import sys
from pathlib import Path

sys.path.insert(0, 'output/tools/python-deps')
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box

mil = .0254
model_path, state_path, spec_path, target = map(Path, sys.argv[1:])
model, state, spec = [json.loads(path.read_text()) for path in (model_path,state_path,spec_path)]
origin = json.loads(model_path.read_text())['value']['comps']
target.mkdir(exist_ok=True)


def pad_shape(pin):
    kind, horizontal, vertical, *_ = pin['pad']
    if kind=='OVAL':
        radius=min(horizontal,vertical)*mil/2
        stem=abs(horizontal-vertical)*mil/2
        shape=LineString([(-stem,0),(stem,0)] if horizontal>=vertical else [(0,-stem),(0,stem)]).buffer(radius)
    elif kind=='RECT':
        shape = box(-horizontal*mil/2,-vertical*mil/2,horizontal*mil/2,vertical*mil/2)
    else:
        raise ValueError(f'Unsupported moved pad: {pin}')
    return translate(rotate(shape,pin['rotation'],origin=(0,0)),pin['x']*mil,pin['y']*mil)


def body(part):
    geometry = part['geometry']
    bounds = [geometry['bodyBBox'], *[pad['bbox'] for pad in geometry['pads']]]
    x0, y0, x1, y1 = (min(bb['minX'] for bb in bounds),min(bb['minY'] for bb in bounds),
                      max(bb['maxX'] for bb in bounds),max(bb['maxY'] for bb in bounds))
    if part['layer']==2:
        y0,y1=-y1,-y0
    return translate(rotate(box(x0*mil,y0*mil,x1*mil,y1*mil),part['rot'],origin=(0,0)),part['x']*mil,part['y']*mil)


old_pads = []
new_pads = []
place = {}
for original,part in zip(origin, model['value']['comps']):
    ref = part['des']
    if ref not in spec['place']:
        continue
    x,y,angle,layer = spec['place'][ref]
    place[ref] = dict(x=x/mil,y=y/mil,rot=angle,layer=layer)
    flip=layer!=part['layer']
    old_angle=math.radians(part['rot'])
    new_angle=math.radians(angle)
    for pin in part['pins']:
        old_pads.append((pin['net'],pin['layer'],pad_shape(pin),f'{ref}.{pin["n"]}'))
        dx,dy=pin['x']-part['x'],pin['y']-part['y']
        local_x=dx*math.cos(old_angle)+dy*math.sin(old_angle)
        local_y=dy*math.cos(old_angle)-dx*math.sin(old_angle)
        if flip:
            local_y *= -1
        rx=local_x*math.cos(new_angle)-local_y*math.sin(new_angle)
        ry=local_x*math.sin(new_angle)+local_y*math.cos(new_angle)
        new_rotation=angle+(pin['rotation']-part['rot'])*(-1 if flip else 1)
        pin.update(x=x/mil+rx,y=y/mil+ry,layer=layer,rotation=new_rotation)
        new_pads.append((pin['net'],layer,pad_shape(pin),f'{ref}.{pin["n"]}'))
    part.update(place[ref])

overlap=[]
components=model['value']['comps']
for i,part in enumerate(components):
    for other in components[:i]:
        if part['des'] not in place and other['des'] not in place:
            continue
        if part['layer']!=other['layer'] and not any(pin['layer']==12 for obj in (part,other) for pin in obj['pins']):
            continue
        area=body(part).intersection(body(other)).area
        if area>.01:
            overlap.append((part['des'],other['des'],round(area,4)))
print('Assembly overlaps:',overlap)
edits = {'deleteLines':[], 'deleteVias':[]}
conflicts = []
for kind in ('lines','vias'):
    kept = []
    for item in state['value'][kind]:
        if kind=='vias':
            shape=Point(item['x']*mil,item['y']*mil).buffer(item['diameter']*mil/2)
            layers={1,2,15,16}
        else:
            shape=LineString([(item['x1']*mil,item['y1']*mil),(item['x2']*mil,item['y2']*mil)]).buffer(item['width']*mil/2)
            layers={item['layer']}
        reasons=[label for net,layer,geometry,label in new_pads if layer in layers and
                 (net!=item['net'] or kind=='vias') and shape.distance(geometry)<(.158 if net!=item['net'] else .055)]
        cut=(item['net'] in spec.get('drop',[]) or item['id'] in spec.get('remove',[]) or
             any(net==item['net'] and layer in layers and shape.intersects(geometry) and
                 label not in spec.get('keepContact',[]) for net,layer,geometry,label in old_pads))
        if reasons and not cut:
            if item['net'] in spec.get('release',[]):
                cut=True
            else:
                conflicts.append((item['net'],item['id'],reasons))
        if cut:
            edits['delete'+kind.capitalize()].append(dict(id=item['id'],net=item['net']))
        else:
            kept.append(item)
    state['value'][kind]=kept
print('Copper conflicts:',conflicts)
for name, obj in [('place',{'place':place}),('delete',edits),('model',model),('state',state)]:
    (target / f'{name}.json').write_text(json.dumps(obj))
