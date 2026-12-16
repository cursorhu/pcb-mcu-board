import argparse
import heapq
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box


parser=argparse.ArgumentParser()
parser.add_argument('--state',default='reports/revc-critical-state.json')
parser.add_argument('--out',default='reports/revc-usb-audit.json')
parser.add_argument('--plan',default='design/revc-critical-routes.json')
parser.add_argument('--model',default='reports/revc-board-model.json')
arguments=parser.parse_args()
state_result=json.loads(Path(arguments.state).read_text())
state=state_result['value']
planned_only=state_result.get('plannedOnly',False)
parts={part['des']:part for part in json.loads(Path(arguments.model).read_text())['value']['comps']}
epsilon=.006


def shape(pin):
    pad=pin['pad']
    if pad[0]=='POLYGON':
        values=[value*.0254 for value in pad[1] if isinstance(value,(float,int))]
        return Polygon(list(zip(values[::2],values[1::2])))
    width,height=pad[1]*.0254,pad[2]*.0254
    polygon=box(-width/2,-height/2,width/2,height/2)
    return translate(rotate(polygon,pin['rotation'],origin=(0,0)),pin['x']*.0254,pin['y']*.0254)


def measure(net):
    lines=[line for line in state['lines'] if line['net']==net]
    geometries=[LineString([(line['x1']*.0254,line['y1']*.0254),(line['x2']*.0254,line['y2']*.0254)]) for line in lines]
    points=[set([0,geometry.length]) for geometry in geometries]
    for first,geometry in enumerate(geometries):
        for second in range(first):
            if lines[first]['layer']!=lines[second]['layer']:
                continue
            other=geometries[second]
            intersection=geometry.intersection(other)
            if not intersection.is_empty:
                if intersection.geom_type=='Point':
                    crossing=[intersection]
                elif intersection.geom_type=='LineString':
                    crossing=[Point(intersection.coords[0]),Point(intersection.coords[-1])]
                elif hasattr(intersection,'geoms'):
                    crossing=[item for item in intersection.geoms if item.geom_type=='Point']
                else:
                    crossing=[]
                for point in crossing:
                    points[first].add(geometry.project(point))
                    points[second].add(other.project(point))
            for point in [Point(geometry.coords[0]),Point(geometry.coords[-1])]:
                if point.distance(other)<epsilon:
                    points[second].add(other.project(point))
            for point in [Point(other.coords[0]),Point(other.coords[-1])]:
                if point.distance(geometry)<epsilon:
                    points[first].add(geometry.project(point))
    graph={}
    nodes={}

    def add_node(horizontal,vertical,layer):
        key=round(horizontal/epsilon),round(vertical/epsilon),layer
        if key not in nodes:
            nodes[key]=(horizontal,vertical)
            graph[key]={}
        return key

    def edge(first,second,length):
        graph.setdefault(first,{})[second]=min(length,graph.get(first,{}).get(second,math.inf))
        graph.setdefault(second,{})[first]=min(length,graph.get(second,{}).get(first,math.inf))

    for index,geometry in enumerate(geometries):
        previous=None
        previous_position=0
        for distance in sorted(points[index]):
            point=geometry.interpolate(distance)
            node=add_node(point.x,point.y,lines[index]['layer'])
            if previous is not None:
                edge(previous,node,distance-previous_position)
            previous,previous_position=node,distance
    copper_nodes=list(nodes)
    for index,first in enumerate(copper_nodes):
        for second in copper_nodes[:index]:
            if first[2]==second[2] and math.dist(nodes[first],nodes[second])<epsilon:
                edge(first,second,math.dist(nodes[first],nodes[second]))
    for reference,part in parts.items():
        for pin in part['pins']:
            if pin['net']!=net:
                continue
            pad=shape(pin).buffer(epsilon)
            label=reference+'.'+pin['n']
            graph[label]={}
            contacts=[]
            center=(pin['x']*.0254,pin['y']*.0254)
            for node,coordinate in nodes.items():
                if node[2] in [pin['layer'],12] and pad.covers(Point(coordinate)):
                    edge(label,node,math.dist(center,coordinate))
                    contacts.append(node)
            for index,first in enumerate(contacts):
                for second in contacts[:index]:
                    if pad.covers(LineString([nodes[first],nodes[second]])):
                        edge(first,second,math.dist(nodes[first],nodes[second]))
    for index,via in enumerate(via for via in state['vias'] if via['net']==net):
        center=Point(via['x']*.0254,via['y']*.0254)
        for layer in [1,2]:
            label=f'via-{index}-{layer}'
            graph[label]={}
            for node,coordinate in nodes.items():
                if node[2]==layer and center.distance(Point(coordinate))<=via['diameter']*.0254/2+epsilon:
                    edge(label,node,center.distance(Point(coordinate)))
        edge(f'via-{index}-1',f'via-{index}-2',1.6)

    def shortest(start,finish):
        distances={start:0}
        queue=[(0,str(start),start)]
        while queue:
            distance,_,current=heapq.heappop(queue)
            if current==finish:
                return round(distance,4)
            if distance>distances[current]:
                continue
            for neighbor,length in graph[current].items():
                proposed=distance+length
                if proposed<distances.get(neighbor,math.inf):
                    distances[neighbor]=proposed
                    heapq.heappush(queue,(proposed,str(neighbor),neighbor))
        return None

    endpoints={'USB_DP':['J3.A6','J3.B6'],'USB_DM':['J3.A7','J3.B7']}[net]
    receiver='U2.4' if net=='USB_DP' else 'U2.5'
    return dict(totalTrackMm=round(sum(geometry.length for geometry in geometries),4),
                endpointPathsMm={endpoint:shortest(endpoint,receiver) for endpoint in endpoints},
                trackPrimitives=len(lines),vias=sum(via['net']==net for via in state['vias']))


positive,negative=measure('USB_DP'),measure('USB_DM')
issues=[]
paths=[]
for orientation,positive_pin,negative_pin in [('A','J3.A6','J3.A7'),('B','J3.B6','J3.B7')]:
    positive_length=positive['endpointPathsMm'][positive_pin]
    negative_length=negative['endpointPathsMm'][negative_pin]
    mismatch=round(abs(positive_length-negative_length),4) if positive_length is not None and negative_length is not None else None
    passed=mismatch is not None and mismatch<=.254
    paths.append(dict(orientation=orientation,positiveLengthMm=positive_length,negativeLengthMm=negative_length,mismatchMm=mismatch,passed=passed))
    if not passed:
        issues.append(dict(check='usb_endpoint_length_mismatch',orientation=orientation,mismatchMm=mismatch))
native_differential=[violation for violation in state['drc']['violations'] if violation['errorType']=='Differential Pair Error'] if not planned_only else []
if planned_only:
    issues.append(dict(check='planned_geometry_requires_native_drc'))
if native_differential:
    issues.append(dict(check='native_differential_pair',count=len(native_differential)))
sources=[arguments.state,arguments.model,arguments.plan]
report=dict(revision='RevC',passed=not issues,issues=issues,positive=positive,negative=negative,paths=paths,
            plannedOnly=planned_only,nativeDrcVerified=not planned_only,
            endpointLengthMismatchMaxMm=.254,viaLengthModelMm=1.6,
            scope='Centerline shortest-path geometry including intersections, pad copper nodes and through-via transitions; impedance and coupled geometry require separate verification',
            couplingVerified=False,manufacturerImpedanceConfirmed=False,
            sourceHashes={source:hashlib.sha256(Path(source).read_bytes()).hexdigest() for source in sources})
Path(arguments.out).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
raise SystemExit(bool(issues))
