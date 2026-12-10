import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep


state = json.loads(Path('reports/pcb-state-routed.json').read_text())['value']
parts = json.loads(Path('reports/pcb-pad-audit.json').read_text())['value']['parts']
analysis = json.loads(Path('output/pcb-work/revB-finalize/analysis/report.json').read_text())
obstacles = []
hole_centers = []
radius = 12
clearance = 6.2
for line in state['lines']:
    if line['net']!='GND':
        obstacles.append(LineString([(line['x1'],line['y1']),(line['x2'],line['y2'])]).buffer(line['width']/2+radius+clearance))
for via in state['vias']:
    hole_centers.append((via['x'],via['y'],via['drill']/2))
    if via['net']!='GND':
        obstacles.append(Point(via['x'],via['y']).buffer(via['diameter']/2+radius+clearance))
for part in parts:
    for pin in part['pins']:
        shape = pin['pad']
        if shape[0]=='POLYGON':
            numbers = [value for value in shape[1] if isinstance(value,(int,float))]
            geometry = Polygon(list(zip(numbers[::2],numbers[1::2])))
        else:
            width,height = shape[1:3]
            if shape[0]=='ELLIPSE':
                geometry = affinity.scale(Point(0,0).buffer(1),width/2,height/2)
            else:
                geometry = box(-width/2,-height/2,width/2,height/2)
            geometry = affinity.translate(affinity.rotate(geometry,pin['rotation'],origin=(0,0)),pin['x'],pin['y'])
        if pin['net']!='GND':
            obstacles.append(geometry.buffer(radius+clearance))
        if pin['hole']:
            hole_centers.append((pin['x'],pin['y'],max(pin['hole'][1:])/2))
blocked = prep(unary_union(obstacles))
selected = []
for issue in analysis['issues']:
    if issue['kind']!='si_return_path':
        continue
    for missing in issue['detail']['vias']:
        if not missing['missing']:
            continue
        source = missing['at']
        candidates = sorted([(horizontal,vertical) for horizontal in range(-150,151) for vertical in range(-150,151)
                             if 34<=math.hypot(horizontal,vertical)<=150],key=lambda offset:math.hypot(*offset))
        chosen = None
        for horizontal,vertical in candidates:
            center = [source[0]+horizontal,source[1]+vertical]
            point = Point(*center)
            if blocked.intersects(point):
                continue
            if any(math.dist(center,[hole_x,hole_y]) < 6+hole_radius+12.2 for hole_x,hole_y,hole_radius in hole_centers):
                continue
            if any(math.dist(center,[horizontal/0.0254,vertical/0.0254]) < 3.25/0.0254+radius+clearance for horizontal,vertical in [(-45,35),(45,35),(-45,-35),(45,-35)]):
                continue
            chosen = center
            break
        if chosen is None:
            raise SystemExit(f'No GND return via site for {missing["net"]} at {source}')
        specification = {'name':f'RETURN_{missing["net"]}_{len(selected)+1}','net':'GND','xMm':chosen[0]*0.0254,'yMm':chosen[1]*0.0254,'diameterMil':24,'drillMil':12,
                         'signalViaMil':source,'distanceMil':math.dist(source,chosen)}
        selected.append(specification)
        hole_centers.append((*chosen,6))
Path('design/return-path-vias.json').write_text(json.dumps({'routes':[],'vias':selected},indent=2)+'\n')
print(json.dumps({'returnVias':selected},indent=2))
