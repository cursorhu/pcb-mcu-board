import heapq
import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
import numpy as np
from shapely import contains_xy
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union


parser=argparse.ArgumentParser()
parser.add_argument('--profile',choices=['revc','g431'],default='revc')
parser.add_argument('--model',default='reports/revc-board-model.json')
parser.add_argument('--out',default='design/revc-critical-routes.json')
parser.add_argument('--usb-topology',choices=['legacy','balanced'],default='legacy')
parser.add_argument('--usb-only',action='store_true')
arguments=parser.parse_args()
g431=arguments.profile=='g431'
mechanical=json.loads(Path('design/board-geometry.json').read_text())
model=json.loads(Path(arguments.model).read_text())['value']['comps']
parts={part['des']:part for part in model}
pins={f'{part["des"]}.{pin["n"]}':pin for part in model for pin in part['pins']}
routes=[]
vias=[]
traces=[]
pitch=.05
clearance=.16
via_radius=12*.0254
wide_clearance_nets={'CAN_H','CAN_L','LIN_BUS','BUCK_SW'}


def pad_shape(pin):
    pad=pin['pad']
    if pad[0]=='POLYGON':
        coordinates=[value*.0254 for value in pad[1] if isinstance(value,(int,float))]
        return Polygon(list(zip(coordinates[::2],coordinates[1::2])))
    horizontal,vertical=pad[1]*.0254,pad[2]*.0254
    polygon=box(-horizontal/2,-vertical/2,horizontal/2,vertical/2)
    return translate(rotate(polygon,pin['rotation'],origin=(0,0)),pin['x']*.0254,pin['y']*.0254)


pads=[dict(reference=reference,net=pin['net'],layer=pin['layer'],shape=pad_shape(pin)) for reference,pin in pins.items()]
holes=[Point(horizontal,vertical).buffer(2.05) for horizontal,vertical in json.loads(Path('design/board-geometry.json').read_text())['mountingHoles']]
document=None
footprint_holes={}
native_path=Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
for line in native_path.read_text().splitlines():
    if '||' not in line:
        continue
    header,payload=line.split('||',1)
    record=json.loads(header)
    if record['type'] not in ['DOCHEAD','FILL']:
        continue
    data=json.loads(payload.rstrip('|'))
    if record['type']=='DOCHEAD':
        document=data
    if record['type']=='FILL' and data.get('layerId')==12 and document.get('docType')=='FOOTPRINT':
        for contour in data['path']:
            if contour[0]!='CIRCLE':
                raise ValueError('Unsupported embedded mechanical hole contour')
            footprint_holes.setdefault(document['uuid'],[]).append(contour[1:])
for part in model:
    for horizontal,vertical,radius in footprint_holes.get(part['fp'],[]):
        if part['layer']==2:
            vertical=-vertical
        angle=math.radians(part['rot'])
        center=((part['x']+horizontal*math.cos(angle)-vertical*math.sin(angle))*.0254,
                (part['y']+horizontal*math.sin(angle)+vertical*math.cos(angle))*.0254)
        holes.append(Point(*center).buffer(radius*.0254+.04))


def coordinate(endpoint):
    if isinstance(endpoint,list):
        return endpoint
    if endpoint in pins:
        return [pins[endpoint]['x']*.0254,pins[endpoint]['y']*.0254]
    via=next(via for via in vias if via['name']==endpoint)
    return [via['xMm'],via['yMm']]


def obstacles(net,layer):
    def extra(other_net):
        return .055 if net in wide_clearance_nets or other_net in wide_clearance_nets else 0
    result=[pad['shape'].buffer(extra(pad['net'])) for pad in pads if pad['net']!=net and pad['layer'] in [layer,12]]
    result.extend(trace['shape'].buffer(extra(trace['net'])) for trace in traces if trace['net']!=net and trace['layer']==layer)
    result.extend(Point(via['xMm'],via['yMm']).buffer(via_radius+extra(via['net'])) for via in vias if via['net']!=net)
    result.extend(holes)
    return result


def add_via(name,net,desired):
    existing=next((via for via in vias if via['name']==name),None)
    if existing:
        if existing['net']!=net:
            raise ValueError(f'Via name/net mismatch: {name}')
        return name
    other_obstacles=obstacles(net,1)+obstacles(net,2)
    candidates=[]
    for horizontal in range(-20,21):
        for vertical in range(-20,21):
            candidates.append((math.hypot(horizontal,vertical),desired[0]+horizontal*.1,desired[1]+vertical*.1))
    for _,horizontal,vertical in sorted(candidates):
        point=Point(horizontal,vertical)
        if abs(horizontal)>mechanical['width']/2-.8 or abs(vertical)>mechanical['height']/2-.8:
            continue
        if any(point.distance(obstacle)<via_radius+clearance+.02 for obstacle in other_obstacles):
            continue
        if any(point.distance(pad['shape'])<via_radius+.08 for pad in pads if pad['layer'] in [1,2]):
            continue
        if any(point.distance(Point(via['xMm'],via['yMm']))<.62 for via in vias):
            continue
        vias.append(dict(name=name,net=net,xMm=round(horizontal,4),yMm=round(vertical,4),diameterMil=24,drillMil=12))
        return name
    if net=='GND':
        nearby=sorted((via for via in vias if via['net']==net),key=lambda via:math.dist(desired,[via['xMm'],via['yMm']]))
        if nearby and math.dist(desired,[nearby[0]['xMm'],nearby[0]['yMm']])<3.5:
            return nearby[0]['name']
    raise ValueError(f'No safe via position for {name} at {desired}')


def route(name,net,layer,width,start,finish):
    for endpoint in [start,finish]:
        if isinstance(endpoint,str) and endpoint in pins and pins[endpoint]['net']!=net:
            raise ValueError(f'Wrong pin net: {endpoint}')
    first,last=coordinate(start),coordinate(finish)
    radius=width*.0254/2
    blocking=unary_union(obstacles(net,layer)).buffer(radius+clearance+.003)
    direct=LineString([first,last])
    if not direct.intersects(blocking):
        path=[first,last]
    else:
        minimum_x=max(-mechanical['width']/2+.6,min(first[0],last[0])-5)
        maximum_x=min(mechanical['width']/2-.6,max(first[0],last[0])+5)
        minimum_y=max(-mechanical['height']/2+.6,min(first[1],last[1])-5)
        maximum_y=min(mechanical['height']/2-.6,max(first[1],last[1])+5)
        xs=np.arange(math.floor(minimum_x/pitch)*pitch,maximum_x+pitch/2,pitch)
        ys=np.arange(math.floor(minimum_y/pitch)*pitch,maximum_y+pitch/2,pitch)
        grid_x,grid_y=np.meshgrid(xs,ys)
        blocked=contains_xy(blocking.buffer(.02),grid_x,grid_y)

        def grid_index(point):
            return round((point[1]-ys[0])/pitch),round((point[0]-xs[0])/pitch)

        origin,destination=grid_index(first),grid_index(last)
        for endpoint,index in [(first,origin),(last,destination)]:
            if blocked[index]:
                raise ValueError(f'Blocked route endpoint {name}: {endpoint}')
        origin_state=(*origin,-1)
        queue=[(0,origin_state)]
        costs={origin_state:0}
        parents={}
        moves=[(vertical,horizontal) for vertical in [-1,0,1] for horizontal in [-1,0,1] if horizontal or vertical]
        destination_state=None
        while queue:
            _,current=heapq.heappop(queue)
            if current[:2]==destination:
                destination_state=current
                break
            for direction,(vertical,horizontal) in enumerate(moves):
                neighbor=(current[0]+vertical,current[1]+horizontal,direction)
                if not (0<=neighbor[0]<len(ys) and 0<=neighbor[1]<len(xs)) or blocked[neighbor[:2]]:
                    continue
                if horizontal and vertical and (blocked[current[0]+vertical,current[1]] or blocked[current[0],current[1]+horizontal]):
                    continue
                bend_cost=4 if current[2] not in [-1,direction] else 0
                candidate=costs[current]+math.hypot(horizontal,vertical)+bend_cost
                if candidate<costs.get(neighbor,math.inf):
                    costs[neighbor]=candidate
                    parents[neighbor]=current
                    heuristic=math.hypot(neighbor[0]-destination[0],neighbor[1]-destination[1])
                    heapq.heappush(queue,(candidate+heuristic,neighbor))
        if destination_state is None:
            raise ValueError(f'No local route: {name}')
        indices=[destination_state]
        while indices[-1]!=origin_state:
            indices.append(parents[indices[-1]])
        indices.reverse()
        indices=[index[:2] for index in indices]
        corners=[indices[0]]
        for previous,current,following in zip(indices,indices[1:],indices[2:]):
            if (current[0]-previous[0],current[1]-previous[1])!=(following[0]-current[0],following[1]-current[1]):
                corners.append(current)
        corners.append(indices[-1])
        path=[first]+[[float(xs[column]),float(ys[row])] for row,column in corners]+[last]
        for previous,following in zip(path,path[1:]):
            if LineString([previous,following]).intersects(blocking):
                raise ValueError(f'Raster route segment clearance failed: {name}')
    simplified=[path[0]]
    position=0
    while position<len(path)-1:
        candidate=len(path)-1
        while candidate>position+1:
            delta_x=abs(path[candidate][0]-path[position][0])
            delta_y=abs(path[candidate][1]-path[position][1])
            aligned=min(delta_x,delta_y)<.006 or abs(delta_x-delta_y)<.006
            if aligned and not LineString([path[position],path[candidate]]).intersects(blocking):
                break
            candidate-=1
        simplified.append(path[candidate])
        position=candidate
    path=simplified
    route_path=[start]+[[round(value,5) for value in point] for point in path[1:-1]]+[finish]
    routes.append(dict(name=name,net=net,layer=layer,widthMil=width,path=route_path))
    traces.append(dict(net=net,layer=layer,shape=LineString(path).buffer(radius)))
    print(name,round(LineString(path).length,3),flush=True)


def connect(name,first,last,width=8):
    net=pins[first]['net']
    if pins[last]['net']!=net:
        raise ValueError(f'Net mismatch: {name}')
    first_layer=parts[first.split('.')[0]]['layer']
    last_layer=parts[last.split('.')[0]]['layer']
    if pins[first]['layer']==12:
        first_layer=last_layer
    if pins[last]['layer']==12:
        last_layer=first_layer
    if first_layer==last_layer:
        route(name,net,first_layer,width,first,last)
    else:
        desired=coordinate(last)
        desired=[desired[0],desired[1]-.7]
        if name in ['VDDA-bulk','VREF-bulk']:
            first_position=coordinate(first)
            desired=[first_position[0]+1.4,first_position[1]]
        via=add_via(name+'-VIA',net,desired)
        route(name+'-primary',net,first_layer,width,first,via)
        route(name+'-secondary',net,last_layer,width,via,last)


def local_position(reference,position):
    if not g431:
        return position
    baseline={'U2':[-9.9,9.45],'U3':[-15.28,9.9],'J3':[-20.9,9.3]}
    return [position[0]+parts[reference]['x']*.0254-baseline[reference][0],
            position[1]+parts[reference]['y']*.0254-baseline[reference][1]]


if g431:
    for reference in ['C15','C16']:
        ground=next(pin for pin in parts[reference]['pins'] if pin['net']=='GND')
        name=reference+'-GND'
        via=add_via(name,'GND',[ground['x']*.0254,ground['y']*.0254])
        route(name,'GND',parts[reference]['layer'],8,reference+'.'+ground['n'],via)
ground_escape=add_via('CP2102N_EP_GND','GND',local_position('U2',[-13.3,11.4]))
route('CP2102N-ground-escape','GND',1,8,'U2.1',ground_escape)
route('CP2102N-unused-DCD','GND',1,8,'U2.1','U2.29')
route('CP2102N-ground-pad','GND',1,8,'U2.3','U2.29')
vbus_escape=add_via('USB_ESD_VBUS','VBUS_USB',local_position('U3',[-15.45,9.5]))
route('USB-ESD-power-escape','VBUS_USB',1,8,'U3.5',vbus_escape)
esd_ground=add_via('U3-GND','GND',local_position('U3',[-14.95,10.3]))
route('U3-GND','GND',1,8,'U3.2',esd_ground)
balanced_usb=g431 and arguments.usb_topology=='balanced'
if balanced_usb:
    dp_branch=add_via('USB_DP_B6','USB_DP',[-19.3,7.4])
    dp_flow=add_via('USB_DP_FLOW','USB_DP',[-19.3,9.1])
    dm_branch=add_via('USB_DM_B7','USB_DM',[-20.1,9.8])
    dm_flow=add_via('USB_DM_FLOW','USB_DM',[-20.1,8.2])
    route('USB-DM-B7','USB_DM',1,5.5,'J3.B7',dm_branch)
    route('USB-DM-bottom','USB_DM',2,5.5,dm_branch,dm_flow)
    route('USB-DM-return','USB_DM',1,5.5,dm_flow,'J3.A7')
route('USB-DP-ESD-flow','USB_DP',1,5.5,'U3.4','U3.3')
route('USB-DM-ESD-flow','USB_DM',1,5.5,'U3.6','U3.1')
route('USB-DP-bridge','USB_DP',1,5.5,'U3.3','U2.4')
if g431:
    route('USB-DM-bridge','USB_DM',1,5.5,'U3.1','U2.5')
for index,(first,last) in enumerate([] if g431 else zip(
    ['U3.1',[-14.13,8.165],[-13.83,7.865],[-13.75,7.865],[-13.45,8.165],[-13.45,8.951]],
    [[-14.13,8.165],[-13.83,7.865],[-13.75,7.865],[-13.45,8.165],[-13.45,8.951],'U2.5'],
)):
    route(f'USB-DM-bridge-{index}','USB_DM',1,5.5,first,last)
dp_branch=add_via('USB_DP_B6','USB_DP',[-16.5,7.4] if balanced_usb else local_position('J3',[-17.1,8.1]))
dp_flow=add_via('USB_DP_FLOW','USB_DP',[-19.3,9.1] if balanced_usb else local_position('U3',[-15.28,10.85]))
for name,net,layer,start,finish in [
    ('USB-DP-A6','USB_DP',1,'J3.A6','U3.4'),
    ('USB-DP-B6','USB_DP',1,'J3.B6',dp_branch),
    ('USB-DP-duplicate','USB_DP',2,dp_branch,dp_flow),
    ('USB-DP-flow-via','USB_DP',1,dp_flow,'J3.A6' if balanced_usb else [next(via['xMm'] for via in vias if via['name']==dp_flow),pins['U3.3']['y']*.0254]),
    ('USB-DM-A7','USB_DM',1,'J3.A7','U3.6'),
    ('USB-DM-duplicate-high','USB_DM',1,'J3.B7',local_position('J3',[-19.996,10.0508])),
    ('USB-DM-duplicate-fall','USB_DM',1,local_position('J3',[-19.996,10.0508]),local_position('J3',[-19.996,9.05])),
    ('USB-DM-duplicate-low','USB_DM',1,local_position('J3',[-19.996,9.05]),'J3.A7'),
]:
    if g431 and name.startswith('USB-DM-duplicate'):
        continue
    route(name,net,layer,5.5,start,finish)
if g431 and not balanced_usb:
    route('USB-DM-duplicate','USB_DM',1,5.5,'J3.B7','J3.A7')

if arguments.usb_only:
    Path(arguments.out).write_text(json.dumps(dict(unit='mm_for_waypoints_mil_for_width',routes=routes,vias=vias),indent=2)+'\n')
    raise SystemExit(0)

for reference in ['C8','C10','C27','C28','U8','U9','D2','D5']:
    ground=next(pin for pin in parts[reference]['pins'] if pin['net']=='GND')
    name=reference+'-GND'
    desired=[ground['x']*.0254,ground['y']*.0254+.9]
    if reference in ['C8','C10']:
        desired=[ground['x']*.0254+1.1,ground['y']*.0254]
    if reference=='C10':
        desired=[ground['x']*.0254-1.1,ground['y']*.0254]
    via=add_via(name,'GND',desired)
    route(name,'GND',parts[reference]['layer'],8,reference+'.'+ground['n'],via)

for name,first,last,width in [
    ('buck-input-local','U6.2','C21.1',8),('buck-enable','U6.3','C21.1',8),
    ('buck-input-bulk','C21.1','C20.1',16),('buck-switch','U6.7','L1.1',8),
    ('buck-output-filter','L1.2','C22.1',24),('buck-output-bulk','L1.2','C23.1',24),
    ('buck-vos-kelvin','U6.6','C23.1',6),('buck-input-return','U6.1','C21.2',8),
    ('buck-bulk-return','C21.2','C20.2',16),('buck-agnd','U6.4','U6.9',8),
    ('buck-fb-ground','U6.5','U6.9',8),('buck-power-good','U6.8','R19.1',6),
    ('VDD100-local','U1.100','C1.1',8),('VDD75-local','U1.75','C2.1',8),
    ('VDD64-local','U1.64','C3.1',8),('VDD49-local','U1.49','C4.1',8),
    ('VDD24-local','U1.24','C5.1',8),('VDD6-local','U1.6','C6.1',8),
    ('VDDA-local','U1.37','C7.1',8),('VREF-local','U1.36','C9.1',8),
    ('VDDA-bulk','C7.1','C8.1',8),('VREF-bulk','C9.1','C10.1',8),
    ('VDDA-filter','R1.2','C8.1',8),('VDDA-link','R2.1','C8.1',8),('VREF-filter','R2.2','C10.1',8),
    ('HSE-source','Y1.3','R3.1',6),('HSE-clock','R3.2','U1.12',6),
    ('HSE-decoupling','Y1.4','C11.1',8),('HSE-enable','Y1.1','Y1.4',8),
    ('CP2102N-decoupling','U2.6','C15.1',6),('CP2102N-input','U2.7','C14.1',8),
    ('CAN-VCC-decoupling','U8.3','C26.1',8),('CAN-VIO-decoupling','U8.5','C27.1',8),
    ('LIN-VSUP-decoupling','U9.7','C28.1',8),
    ('CAN-H-entry','J5.1','D2.1',10),('CAN-L-entry','J5.2','D2.2',10),
    ('CAN-H-transceiver','D2.1','U8.7',10),('CAN-L-transceiver','D2.2','U8.6',10),
    ('LIN-entry','J7.1','D5.1',10),('LIN-transceiver','D5.1','U9.6',10),
]:
    if g431 and name in ['CAN-H-entry','CAN-L-entry','CAN-H-transceiver','CAN-L-transceiver','LIN-entry','LIN-transceiver']:
        continue
    connect(name,first,last,width)

for reference in ['C1','C2','C3','C4','C5','C6','C7','C9','C11','C15','C16','C20','C21','C22','C23','C26']:
    ground=next(pin for pin in parts[reference]['pins'] if pin['net']=='GND')
    name=reference+'-GND'
    if g431 and reference in ['C15','C16']:
        continue
    desired=[ground['x']*.0254,ground['y']*.0254+.9]
    if reference in ['C8','C10']:
        desired=[ground['x']*.0254-1.1,ground['y']*.0254]
    if reference=='U3':
        desired=[-14.7,9.9]
    via=add_via(name,'GND',desired)
    route(name,'GND',parts[reference]['layer'],8,reference+'.'+ground['n'],via)

for number,offset,shift in ([] if g431 else [('77',2.2,.3),('78',1.3,0),('79',2.2,-.3),('84',1.3,0),('38',1.3,-.2),('40',1.3,.2),('32',2.2,-.3),('33',3.2,0)]):
    pin=pins['U1.'+number]
    horizontal,vertical=pin['x']*.0254,pin['y']*.0254
    name='U1_ESCAPE_'+number
    via=add_via(name,pin['net'],[horizontal-math.copysign(offset,horizontal),vertical+shift])
    route(name,pin['net'],1,6,'U1.'+number,via)

debug_return=add_via('SWCLK_RETURN_GND','GND',local_position('U2',[-4.9,4.5]) if not g431 else coordinate('U1.74'))
route('SWCLK-return-ground','GND',1,8,'U1.74',debug_return)

for number,target,desired in ([] if g431 else [('82','U8.4',[-6.45,1.1])]):
    net=pins['U1.'+number]['net']
    source_via=add_via('CAN_LOGIC_'+number,net,desired)
    target_position=coordinate(target)
    target_via=add_via('CAN_LOGIC_'+number+'_DEST',net,[target_position[0],target_position[1]+1.0])
    route('CAN-logic-'+number+'-escape',net,1,6,'U1.'+number,source_via)
    route('CAN-logic-'+number+'-trunk',net,16,6,source_via,target_via)
    route('CAN-logic-'+number+'-receiver',net,2,6,target_via,target)

for number,desired in ([] if g431 else [('87',[-6.5,-1.5]),('71',[-4.0,4.4]),('41',[9.2,-.5]),('31',[6.4,-5.5])]):
    net=pins['U1.'+number]['net']
    escape=add_via('U1_COMPLETION_'+number,net,desired)
    route('MCU-completion-'+number,net,1,6,'U1.'+number,escape)

Path(arguments.out).write_text(json.dumps(dict(unit='mm_for_waypoints_mil_for_width',routes=routes,vias=vias),indent=2)+'\n')
print(json.dumps(dict(routes=len(routes),vias=len(vias))))
