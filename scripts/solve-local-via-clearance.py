import json
import math
from pathlib import Path


state = json.loads(Path('reports/pcb-state-revb-repaired.json').read_text())['value']
parts = json.loads(Path('reports/pcb-pad-audit.json').read_text())['value']['parts']


def point_segment(point, first, second):
    delta = [second[axis]-first[axis] for axis in [0, 1]]
    squared = sum(value*value for value in delta)
    fraction = max(0, min(1, sum((point[axis]-first[axis])*delta[axis] for axis in [0, 1])/squared)) if squared else 0
    return math.dist(point, [first[axis]+fraction*delta[axis] for axis in [0, 1]])


def segment_distance(first, second, third, fourth):
    delta, other = [second[axis]-first[axis] for axis in [0, 1]], [fourth[axis]-third[axis] for axis in [0, 1]]
    cross = delta[0]*other[1]-delta[1]*other[0]
    if abs(cross)>1e-10:
        offset = [third[axis]-first[axis] for axis in [0, 1]]
        fraction = (offset[0]*other[1]-offset[1]*other[0])/cross
        other_fraction = (offset[0]*delta[1]-offset[1]*delta[0])/cross
        if 0<=fraction<=1 and 0<=other_fraction<=1:
            return 0
    return min(point_segment(first,third,fourth), point_segment(second,third,fourth),
               point_segment(third,first,second), point_segment(fourth,first,second))


def inside(point, polygon):
    contained = False
    for first, second in zip(polygon, polygon[1:]+polygon[:1]):
        if (first[1]>point[1]) != (second[1]>point[1]):
            intercept = first[0]+(point[1]-first[1])*(second[0]-first[0])/(second[1]-first[1])
            if point[0]<intercept:
                contained = not contained
    return contained


def pad_polygon(pin):
    shape = pin['pad']
    if shape[0]=='POLYGON':
        numbers = [value for value in shape[1] if isinstance(value, (float, int))]
        return list(zip(numbers[::2],numbers[1::2]))
    width, height = shape[1:3]
    angle = math.radians(pin['rotation'])
    return [(pin['x']+horizontal*math.cos(angle)-vertical*math.sin(angle),
             pin['y']+horizontal*math.sin(angle)+vertical*math.cos(angle))
            for horizontal, vertical in [(-width/2,-height/2),(width/2,-height/2),(width/2,height/2),(-width/2,height/2)]]


def polygon_distance(first, second, polygon):
    if inside(first,polygon) or inside(second,polygon):
        return 0
    return min(segment_distance(first,second,third,fourth) for third,fourth in zip(polygon,polygon[1:]+polygon[:1]))


pads = [{**pin, 'polygon':pad_polygon(pin)} for part in parts for pin in part['pins']]
solutions = []
for via_id in ['a2339f1d851b0090']:
    via = next(item for item in state['vias'] if item['id']==via_id)
    origin = [via['x'],via['y']]
    attached = [line for line in state['lines'] if line['net']==via['net'] and
                min(math.dist(origin,[line['x1'],line['y1']]),math.dist(origin,[line['x2'],line['y2']]))<0.05]
    reach = max([math.dist(origin,[line[key_x],line[key_y]]) for line in attached for key_x,key_y in [('x1','y1'),('x2','y2')]]+[0])+100
    obstacles = [line for line in state['lines'] if line['net']!=via['net'] and point_segment(origin,[line['x1'],line['y1']],[line['x2'],line['y2']])<reach]
    other_vias = [item for item in state['vias'] if item['id']!=via_id and math.dist(origin,[item['x'],item['y']])<reach]
    relevant_pads = [pad for pad in pads if math.dist(origin,[pad['x'],pad['y']])<250]
    offsets = sorted([(horizontal,vertical) for horizontal in range(-100,101) for vertical in range(-100,101)], key=lambda item:item[0]**2+item[1]**2)
    solution = None
    for horizontal,vertical in offsets:
        candidate = [origin[0]+horizontal/5,origin[1]+vertical/5]
        if any(point_segment(candidate,[line['x1'],line['y1']],[line['x2'],line['y2']]) < (via['diameter']+line['width'])/2+6.1 for line in obstacles):
            continue
        if any(math.dist(candidate,[item['x'],item['y']]) < (via['drill']+item['drill'])/2+12.1 or
               (item['net']!=via['net'] and math.dist(candidate,[item['x'],item['y']]) < (via['diameter']+item['diameter'])/2+6.1) for item in other_vias):
            continue
        if any((pad['net']!=via['net'] and polygon_distance(candidate,candidate,pad['polygon']) < via['diameter']/2+6.1) or
               (pad['hole'] and math.dist(candidate,[pad['x'],pad['y']]) < via['drill']/2+max(pad['hole'][1:])/2+12.1) for pad in relevant_pads):
            continue
        updated = []
        valid = True
        for line in attached:
            first,second = [line['x1'],line['y1']],[line['x2'],line['y2']]
            if math.dist(first,origin)<0.05:
                first=candidate
            if math.dist(second,origin)<0.05:
                second=candidate
            if any(other['layer']==line['layer'] and segment_distance(first,second,[other['x1'],other['y1']],[other['x2'],other['y2']]) < (line['width']+other['width'])/2+4.1 for other in obstacles):
                valid=False
                break
            if any(other['net']!=via['net'] and point_segment([other['x'],other['y']],first,second) < (line['width']+other['diameter'])/2+6.1 for other in other_vias):
                valid=False
                break
            if any(pad['net']!=via['net'] and pad['layer'] in [12,line['layer']] and polygon_distance(first,second,pad['polygon']) < line['width']/2+6.1 for pad in relevant_pads):
                valid=False
                break
            updated.append({'id':line['id'],'net':line['net'],'startX':first[0],'startY':first[1],'endX':second[0],'endY':second[1]})
        if valid:
            solution={'id':via_id,'net':via['net'],'before':origin,'x':candidate[0],'y':candidate[1],'lines':updated}
            break
    if solution is None:
        raise SystemExit(f'No local via-clearance solution: {via_id}')
    solutions.append(solution)
Path('design/local-via-clearance-fix.json').write_text(json.dumps({'moves':solutions},indent=2)+'\n')
print(json.dumps(solutions,indent=2))
