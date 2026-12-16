import json
import math
import sys
from pathlib import Path
from time import monotonic

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
from shapely.geometry import Point, Polygon, box
from shapely.affinity import translate


raw=json.loads(Path('reports/revc-board-model.json').read_text())['value']['comps']
parts={part['des']:part for part in raw}
fixed=set('U1 C1 C2 C3 C4 C5 C6 C7 C8 C9 C10 R1 R2 U6 L1 C20 C21 C22 C23 R19 J1 J3 J5 J7 J11 J12 J13 SW1 SW2 SW3 D1 D7 U2 U3'.split())
positions=json.loads(Path('design/revc-placement.json').read_text())['place']
if set(positions) != set(parts):
    raise SystemExit('Native geometry and placement inventory differ')
fixed.update(['Y1','R3','R9','R10','JP1','JP2','JP3','C13','C14','C15','C16','R11','R12','R13','R14'])
fixed.update('U4 U5 U8 U9 C17 C18 C19 C26 C27 C28 C29 D3 D5 D6 R15 R16 R17 R18'.split())
fixed.update(['R27','D4','U2','C13','C14','C15','C16','R11','R12'])
fixed.add('C11')
fixed.update(['R20','R21','R22'])


def shape(reference,position):
    part=parts[reference]
    envelopes=[part['geometry']['bodyBBox']]+[pad['bbox'] for pad in part['geometry']['pads']]
    bounds={key:operation(envelope[key] for envelope in envelopes) for key,operation in [('minX',min),('minY',min),('maxX',max),('maxY',max)]}
    angle=math.radians(position['rot'])
    points=[]
    for horizontal,vertical in [(bounds['minX'],bounds['minY']),(bounds['maxX'],bounds['minY']),
                                (bounds['maxX'],bounds['maxY']),(bounds['minX'],bounds['maxY'])]:
        if position['layer']==2:
            vertical=-vertical
        points.append(((position['x']+horizontal*math.cos(angle)-vertical*math.sin(angle))*.0254,
                       (position['y']+horizontal*math.sin(angle)+vertical*math.cos(angle))*.0254))
    return Polygon(points)


def layers(reference,position):
    return [1,2] if any(len(pad['layerIds'])>2 for pad in parts[reference]['geometry']['pads']) else [position['layer']]


board=box(-24.8,-19.8,24.8,19.8)
holes=[Point(horizontal,vertical).buffer(2.05) for horizontal,vertical in json.loads(Path('design/board-geometry.json').read_text())['mountingHoles']]
zones={}
for references,bounds in [
    ('C13 C14 C15 C16 R9 R10 R11 R12 R13 R14 R15',(-24.6,-.2,-7.2,14.2)),
    ('U8 D2 C26 C27 R23 R24 JP2',(8,0,24.6,13.8)),
    ('U9 D3 D4 D5 D6 C28 C29 R25 R26 R27 R39 JP3',(7.5,-14,24.6,4.2)),
    ('R6',(-19,-13,-8,1)),
    ('U4 U5 C17 C18 C19 R16 R17 R18',(-18.5,-4,0,8.5)),
    ('U7 C24 C25 R20 R21 R22',(-1,-13.8,8.5,-3)),
]:
    for reference in references.split():
        zones[reference]=box(*bounds)
legend_bands=[box(-19.1,12.4,19.1,14.2),box(-19.1,-14.2,19.1,-12.4)]
occupied={1:[],2:[]}
warnings=[]
for reference in sorted(fixed):
    polygon=shape(reference,positions[reference])
    for layer in layers(reference,positions[reference]):
        for other,obstacle in occupied[layer]:
            intersection=polygon.intersection(obstacle)
            if intersection.area>.01:
                warnings.append([reference,other,round(intersection.area,3)])
        occupied[layer].append((reference,polygon))

movable=sorted(set(parts)-fixed,key=lambda reference:(-shape(reference,positions[reference]).area,reference))
print(json.dumps(dict(fixedBodyOverlaps=warnings)),flush=True)
if warnings:
    Path('reports/revc-packing-failed.json').write_text(json.dumps(dict(failedReference='fixed',fixedBodyOverlaps=warnings,positions=positions),indent=2)+'\n')
    raise SystemExit('Fixed component envelopes overlap')
result=[]
started=monotonic()
for reference in movable:
    desired=positions[reference]
    rotations=list(dict.fromkeys([desired['rot'],(desired['rot']+90)%360,(desired['rot']+180)%360,(desired['rot']+270)%360]))
    rotated={rotation:shape(reference,dict(x=0,y=0,rot=rotation,layer=desired['layer'])) for rotation in rotations}
    obstacles=[obstacle for layer in layers(reference,desired) for other,obstacle in occupied[layer]]
    obstacle_bounds=[obstacle.bounds for obstacle in obstacles]
    candidates=[]
    for horizontal in range(-96,97):
        for vertical in range(-55,56):
            distance=math.hypot(horizontal*.25-desired['x']*.0254,vertical*.25-desired['y']*.0254)
            candidates.append((distance,horizontal*.25,vertical*.25))
    candidates.sort()
    chosen=None
    for distance,horizontal,vertical in candidates:
        if chosen and distance>chosen[0]+1:
            break
        for rotation in rotations:
            candidate=dict(x=horizontal/.0254,y=vertical/.0254,rot=rotation,layer=desired['layer'])
            bounds=rotated[rotation].bounds
            left,bottom,right,top=bounds[0]+horizontal,bounds[1]+vertical,bounds[2]+horizontal,bounds[3]+vertical
            if left<-24.8 or right>24.8 or bottom<-19.8 or top>19.8:
                continue
            if any(math.hypot(max(left-obstacle[2],obstacle[0]-right,0),max(bottom-obstacle[3],obstacle[1]-top,0))<.2 for obstacle in obstacle_bounds):
                continue
            polygon=translate(rotated[rotation],horizontal,vertical)
            if any(polygon.distance(hole)<.1 for hole in holes):
                continue
            if reference in zones and not zones[reference].covers(polygon):
                continue
            if desired['layer']==1 and any(polygon.intersects(band) for band in legend_bands):
                continue
            cost=distance+(0 if rotation==desired['rot'] else .5)
            if not chosen or cost<chosen[0]:
                chosen=(cost,candidate,polygon)
    if not chosen:
        Path('reports/revc-packing-failed.json').write_text(json.dumps(dict(failedReference=reference,fixedBodyOverlaps=warnings,placed=result,positions=positions),indent=2)+'\n')
        raise SystemExit(f'No body clearance placement for {reference}')
    cost,candidate,polygon=chosen
    positions[reference]=candidate
    for layer in layers(reference,candidate):
        occupied[layer].append((reference,polygon))
    result.append(dict(reference=reference,displacementMm=round(math.hypot(candidate['x']-desired['x'],candidate['y']-desired['y'])*.0254,3)))
Path('design/revc-placement-packed.json').write_text(json.dumps(dict(unit='mil',place=positions),indent=2)+'\n')
Path('reports/revc-packing.json').write_text(json.dumps(dict(fixedBodyOverlaps=warnings,packed=result,bodyGapMm=.2,boardMarginMm=.2,elapsedSeconds=round(monotonic()-started,2)),indent=2)+'\n')
print(json.dumps(dict(fixedBodyOverlaps=warnings,packed=len(result))))
