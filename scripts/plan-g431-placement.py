import itertools
import json
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, translate
from shapely.geometry import Point, Polygon, box


source = json.loads(Path('reports/g431-before-placement-model.json').read_text())['value']['comps']
parts = {part['des']:part for part in source}
width, height = 48, 39
board = box(-width/2+.2,-height/2+.2,width/2-.2,height/2-.2)
holes = [Point(horizontal,vertical).buffer(2.05) for horizontal in [-21.7,21.7] for vertical in [-16.5,16.5]]
positions = {}
occupied = {1:[],2:[]}


def envelope(reference,position):
    geometry = parts[reference]['geometry']
    bounds = [geometry['bodyBBox']] + [pad['bbox'] for pad in geometry['pads']]
    limits = {key:operation(item[key] for item in bounds) for key,operation in
              [('minX',min),('minY',min),('maxX',max),('maxY',max)]}
    polygon = box(limits['minX']*.0254,limits['minY']*.0254,limits['maxX']*.0254,limits['maxY']*.0254)
    if position['layer'] == 2:
        polygon = Polygon([(horizontal,-vertical) for horizontal,vertical in polygon.exterior.coords])
    return translate(rotate(polygon,position['rot'],origin=(0,0)),position['x'],position['y'])


def layers(reference,position):
    return [1,2] if any(len(pad['layerIds'])>2 for pad in parts[reference]['geometry']['pads']) else [position['layer']]


def allowed(reference,position):
    polygon = envelope(reference,position)
    boundary = box(-26,-height/2+.2,width/2-.2,height/2-.2) if reference == 'J3' else board
    if not boundary.covers(polygon) or any(polygon.intersects(hole) for hole in holes):
        return False
    return all(polygon.distance(other)>=.2-1e-6 for layer in layers(reference,position) for other in occupied[layer])


def put(reference,position):
    if not allowed(reference,position):
        conflicts = [other_ref for other_ref,other_position in positions.items()
                     if set(layers(reference,position)) & set(layers(other_ref,other_position))
                     and envelope(reference,position).distance(envelope(other_ref,other_position)) < .2]
        raise ValueError(f'Fixed placement rejected: {reference}, conflicts={conflicts}, bounds={envelope(reference,position).bounds}')
    positions[reference] = position
    for layer in layers(reference,position):
        occupied[layer].append(envelope(reference,position))


fixed = {
    'U1':(0,-1,45,1),'J11':(0,16.56,180,1),'J12':(0,-16.56,0,1),
    'J3':(-20.3,8.6,270,1),'J13':(-21.17,-5.9,270,1),
    'J5':(21,8.5,90,1),'J7':(20.2,-6.1,90,1),
    'SW2':(-3.7,12.05,0,1),'SW1':(4.3,12.05,0,1),'SW3':(12.3,12.05,0,1),
    'D1':(17.5,9.2,0,1),'D7':(17.5,11.2,0,1),
    'D4':(13.5,-11,0,1),
    'U2':(-9.45,9.45,0,1),'U3':(-14.85,9.9,90,1),
    'R11':(-5.5,7.45,90,1),
    'C15':(-11.8,4.9,0,1),'C14':(-15.8,1,0,1),'C16':(-14.7,5.1,90,1),
}
lin_group = ['U9','D3','D4','D5','D6','C28','C29','R25','R26','R27','R39','JP3']
for reference in lin_group:
    part = parts[reference]
    fixed[reference] = (part['x']*.0254-.5,part['y']*.0254,part['rot'],part['layer'])
fixed['JP3'] = (15.3,1.7,90,1)
fixed['D5'] = (16.6,-6,90,2)
fixed['U9'] = (12.8,-5.5,0,2)
fixed['D6'] = (8.7,-10.5,90,2)
fixed['C28'] = (8.9,-6.4,90,2)
fixed['R39'] = (8.5,-2.5,0,2)
for reference,values in fixed.items():
    put(reference,dict(zip(['x','y','rot','layer'],values)))


def desired_pin(number):
    pin = next(pin for pin in parts['U1']['pins'] if pin['n'] == str(number))
    horizontal,vertical = pin['x']*.0254,pin['y']*.0254+2
    return ((horizontal-vertical)/math.sqrt(2),(horizontal+vertical)/math.sqrt(2)-1)


desired = {}
for reference,part in parts.items():
    horizontal,vertical = part['x']*.0254,part['y']*.0254
    if horizontal < -10:
        horizontal += 1
    elif horizontal > 10:
        horizontal -= 1
    desired[reference] = dict(x=horizontal,y=vertical,rot=part['rot'],layer=part['layer'])
for reference,number in [('C1',100),('C2',75),('C3',64),('C4',49),('C5',24),('C6',6),('C7',37),('C9',36)]:
    horizontal,vertical = desired_pin(number)
    distance = math.hypot(horizontal,vertical+1)
    desired[reference] = dict(x=horizontal*(1-1.1/distance),y=-1+(vertical+1)*(1-1.1/distance),rot=0,layer=2)
for reference,values in {
    'Y1':(4,-7.5,45,2),'C11':(2,-9,0,2),'R3':(5.6,-6.8,45,2),
    'U7':(-4,-8,180,2),'C24':(-1,-8,90,2),'C25':(-7,-8,90,2),
    'R20':(-2.5,-11,90,2),'R21':(-5,-11,90,2),'R22':(-7,-10,0,2),
    'C8':(4,5.2,0,2),'C10':(5.8,3.8,0,2),'R1':(3.8,6.8,0,2),'R2':(5.7,5.5,0,2),
    'D5':(14.5,-8,90,1),
    'C29':(10.5,-10,90,2),
    'R32':(-11.7,-3,90,1),'R33':(-13.5,-3.5,90,1),
    'R34':(-12,-8,90,1),'R36':(-14,-8,90,1),
}.items():
    desired[reference] = dict(zip(['x','y','rot','layer'],values))
buck_group = ['U6','L1','C21','C20','C22','C23','R19']
for reference in buck_group:
    part = parts[reference]
    desired[reference] = dict(x=part['x']*.0254,y=part['y']*.0254,rot=part['rot'],layer=part['layer'])
priority = ['J1','JP1','JP2','JP3','C1','C2','C3','C4','C5','C6','C7','C9','C8','C10','R1','R2','Y1','C11','R3','BUCK_GROUP',
            'U5','C18','C19','U4','C17','D5','R27','U8','C26','C27','U9','C28','C29','D3','D6','U7','C14','C15','C16']
priority = [reference for reference in priority if reference not in fixed]
priority += sorted(set(parts)-set(priority)-set(fixed)-set(buck_group),key=lambda reference:-envelope(reference,desired[reference]).area)
offsets = sorted([(horizontal*.25,vertical*.25) for horizontal in range(-32,33) for vertical in range(-32,33)],
                 key=lambda offset:math.hypot(*offset))
changes = []
for reference in priority:
    if reference == 'BUCK_GROUP':
        chosen_group = None
        for delta_x,delta_y in offsets:
            for rotation in [0,90,180,270]:
                angle=math.radians(rotation)
                origin=desired['U6']
                trial={}
                for member in buck_group:
                    target=desired[member]
                    horizontal,vertical=target['x']-origin['x'],target['y']-origin['y']
                    trial[member]={**target,'x':origin['x']+horizontal*math.cos(angle)-vertical*math.sin(angle)+delta_x,
                                   'y':origin['y']+horizontal*math.sin(angle)+vertical*math.cos(angle)+delta_y,
                                   'rot':(target['rot']+rotation)%360}
                if all(allowed(member,position) for member,position in trial.items()):
                    chosen_group = trial
                    break
            if chosen_group:
                break
        if chosen_group is None:
            raise ValueError('No placement for intact buck power loop')
        for member,position in chosen_group.items():
            put(member,position)
            changes.append(dict(reference=member,target=desired[member],placed=position,displacementMm=round(math.hypot(delta_x,delta_y),3)))
        continue
    nearby = {'C26':('U8','3'),'C27':('U8','5'),'C28':('U9','7'),
              'C14':('U2','7'),'C15':('U2','6'),'C16':('U2','6'),
              'C18':('U5','1'),'C19':('U5','6'),'C17':('U4','8'),
              'C24':('U7','1'),'C25':('U7','6')}
    if reference in nearby:
        parent,number = nearby[reference]
        pin = next(pin for pin in parts[parent]['pins'] if pin['n'] == number)
        old = parts[parent]
        new = positions[parent]
        angle = math.radians(new['rot']-old['rot'])
        delta_x,delta_y = (pin['x']-old['x'])*.0254,(pin['y']-old['y'])*.0254
        desired[reference] = dict(x=new['x']+delta_x*math.cos(angle)-delta_y*math.sin(angle),
                                  y=new['y']+delta_x*math.sin(angle)+delta_y*math.cos(angle),rot=0,layer=2)
    target = desired[reference]
    chosen = None
    rotations = list(dict.fromkeys([target['rot'],(target['rot']+90)%360,(target['rot']+180)%360,(target['rot']+270)%360]))
    for delta_x,delta_y in offsets:
        for rotation in rotations:
            candidate = dict(x=target['x']+delta_x,y=target['y']+delta_y,rot=rotation,layer=target['layer'])
            if reference in ['U8','U9'] and candidate['x']<9:
                continue
            if reference in ['U4','U5'] and candidate['x']>-6:
                continue
            if reference in ['C1','C2','C3','C4','C5','C6','C7','C9'] and math.hypot(delta_x,delta_y)>3:
                continue
            if allowed(reference,candidate):
                chosen = candidate
                break
        if chosen:
            break
    if not chosen and reference.startswith(('R','D','C')):
        for delta_x,delta_y in offsets:
            for rotation in rotations:
                candidate = dict(x=target['x']+delta_x,y=target['y']+delta_y,rot=rotation,layer=3-target['layer'])
                if allowed(reference,candidate):
                    chosen = candidate
                    break
            if chosen:
                break
    if not chosen and reference.startswith(('R','D','C')):
        candidates = sorted([(horizontal*.5,vertical*.5) for horizontal in range(-44,45) for vertical in range(-26,27)],
                            key=lambda point:math.dist(point,(target['x'],target['y'])))
        for horizontal,vertical in candidates:
            for layer in [target['layer'],3-target['layer']]:
                for rotation in rotations:
                    candidate = dict(x=horizontal,y=vertical,rot=rotation,layer=layer)
                    if allowed(reference,candidate):
                        chosen = candidate
                        break
                if chosen:
                    break
            if chosen:
                break
    if not chosen:
        raise ValueError(f'No manufacturable placement for {reference}')
    put(reference,chosen)
    changes.append(dict(reference=reference,target=target,placed=chosen,displacementMm=round(math.dist((chosen['x'],chosen['y']),(target['x'],target['y'])),3)))

output = dict(unit='mil',place={reference:dict(x=round(position['x']/.0254,6),y=round(position['y']/.0254,6),
                   rot=position['rot'],layer=position['layer']) for reference,position in positions.items()})
Path('design/g431-placement.json').write_text(json.dumps(output,indent=2)+'\n')
report = dict(passed=True,mcu='STM32G431VBT6',mcuRotation=45,boardSizeMm=[width,height],componentCount=len(positions),
              minimumEnvelopeSpacingMm=.2,mountingHoles=[[-21.7,-16.5],[-21.7,16.5],[21.7,-16.5],[21.7,16.5]],
              packingChanges=changes,humanVisualReview='pending')
Path('reports/g431-placement-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(passed=True,boardSizeMm=[width,height],components=len(positions),maximumDisplacementMm=max(item['displacementMm'] for item in changes))))
