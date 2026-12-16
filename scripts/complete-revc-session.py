import argparse
import hashlib
import heapq
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
import numpy as np
from shapely import contains_xy
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from pcb_drill_geometry import component_drill_envelopes

parser=argparse.ArgumentParser()
parser.add_argument('session')
parser.add_argument('analysis')
parser.add_argument('destination')
parser.add_argument('--negotiate',action='store_true')
parser.add_argument('--pitch',type=float,default=.05)
parser.add_argument('--net',action='append',default=[])
parser.add_argument('--drop-normal-net',action='append',default=[])
parser.add_argument('--drop-net',action='append',default=[])
parser.add_argument('--iterations',type=int,default=55)
parser.add_argument('--ripup-scope',choices=['net','object'],default='object')
parser.add_argument('--protect-repairs',action='store_true')
parser.add_argument('--release-seed-signals',action='store_true')
parser.add_argument('--move-net',action='append',default=[],help='Allow negotiation to move seed copper only on this additional signal net')
parser.add_argument('--native-rules-state',default='reports/revc-completion-fanout-state.json')
parser.add_argument('--power-spec',default='design/revc-power-pours.json')
parser.add_argument('--try-all-clusters',action='store_true')
parser.add_argument('--diagnostics',action='store_true')
parser.add_argument('--model',default='reports/revc-board-model.json')
parser.add_argument('--ground-backbone',action='store_true')
parser.add_argument('--prune-orphans',action='store_true')
parser.add_argument('--signal-width-mm',type=float,default=.1524)
parser.add_argument('--inner2-policy',type=Path,default=Path('design/revc-inner2-routing-allowlist.json'))
parser.add_argument('--top-cost',type=float,default=1)
parser.add_argument('--inner2-cost',type=float,default=1)
parser.add_argument('--via-cost-mm',type=float)
parser.add_argument('--max-detour',type=float,help='Reject a new point-to-point route longer than this multiple of the terminal distance')
parser.add_argument('--rework-net',action='append',default=[],help='Try this connected two-pad net and keep its original copper if the result is not an improvement')
parser.add_argument('--preserve-escapes-mm',type=float,default=0,help='Keep the existing SMD escapes of negotiable nets within this radius')
parser.add_argument('--via-retries',type=int,default=0,help='Replan a local path with conflicting new via sites excluded')
parser.add_argument('--attach-existing',action='append',default=[],metavar='NET:REF.PIN[,REF.PIN]',
                    help='Connect listed new pads to existing copper on a split-by-pour net')
arguments=parser.parse_args()
if not .025<=arguments.pitch<=.2 or arguments.iterations<1:
    parser.error('pitch must be 0.025..0.2 mm and iterations must be positive')
if not .1397<=arguments.signal_width_mm<=.254:
    parser.error('signal width must be 0.1397..0.254 mm')
if min(arguments.top_cost, arguments.inner2_cost) < 1 or (arguments.via_cost_mm is not None and arguments.via_cost_mm <= 0):
    parser.error('Layer costs must be >= 1 and via cost must be positive')
if (arguments.rework_net and (arguments.negotiate or arguments.ground_backbone)) or (arguments.max_detour is not None and arguments.max_detour < 1):
    parser.error('Rework requires fixed obstacles; maximum detour must be >= 1')
if arguments.preserve_escapes_mm < 0 or not 0 <= arguments.via_retries <= 12:
    parser.error('Escape radius must be nonnegative and via retries must be between 0 and 12')
if Path(arguments.destination).exists():
    parser.error('Choose a new destination to preserve the existing candidate')
tool_root=Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(tool_root/'free-router'))
from free_router.critical import _pcb, _splice, _tree, read_copper

model=json.loads(Path(arguments.model).read_text())['value']['comps']
component_drills=list(component_drill_envelopes(model))
pins={part['des']+'.'+pin['n']:pin for part in model for pin in part['pins']}
attachments={}
for item in arguments.attach_existing:
    net,separator,references=item.partition(':')
    terminals=set(references.split(','))
    if not separator or net not in {'GND','+3V3'} or any(pins.get(pin,{}).get('net')!=net for pin in terminals):
        parser.error('--attach-existing requires GND or +3V3 and valid pad references')
    attachments[net]=terminals
layer_names=['TopLayer','Inner1' if arguments.ground_backbone else 'Inner2','BottomLayer']
layer_ids=[1,15 if arguments.ground_backbone else 16,2]
copper=read_copper(Path(arguments.session).read_text())
for kind,items in copper.items():
    copper[kind]=[item for item in items if item['net'] not in arguments.drop_net and (item['net'] not in arguments.drop_normal_net or item['type'] in ['protect','fix','shove_fixed'])]
protected_nets={'GND','+3V3','+5V_SYS','+5V_DUT','VBUS_USB','USB_3V3','VDDA_3V3','VREF_3V3','LIN_VSUP','LIN_12V_IN','USB_DP','USB_DM','HSE_CLK','HSE_SRC','BUCK_SW','BUCK_PG','CAN_H','CAN_L','CAN_RX','LIN_BUS'}
if set(arguments.move_net)&protected_nets or (arguments.move_net and not arguments.negotiate):
    parser.error('--move-net requires negotiation and cannot unlock protected nets')
if set(arguments.rework_net)&protected_nets:
    parser.error('--rework-net cannot unlock protected nets')
passthrough_wires=[wire for wire in copper['wires'] if wire['layer'] not in layer_names]
inner2_allowlist=set(json.loads(arguments.inner2_policy.read_text())['approvedNets'])
objects=[]
pad_shapes=[]
via_shapes=[]
pitch=arguments.pitch
clearance=.1524
geometry_margin=.004
width=.1524
native_rules=json.loads(Path(arguments.native_rules_state).read_text())['value']
track_rules=native_rules['rules']['config']['Physics']['Track']
net_track_rules={item['name']:item.get('Track') for item in native_rules['netRules'] if item['type']=='net'}


def net_width(net):
    name=net_track_rules.get(net)
    if not name or name=='default':
        return arguments.signal_width_mm
    data=track_rules[name]['form']['data']
    return max(arguments.signal_width_mm,max(item['minValue'] for item in data.values()))


def fixed_copper(item):
    return item['net'] in protected_nets or (not arguments.release_seed_signals and
            item['net'] not in arguments.move_net and item['type'] in ['protect','fix','shove_fixed'])

via_radius=.3048
board_geometry=json.loads(Path('design/board-geometry.json').read_text())
offset_x,offset_y=board_geometry['width']/2,board_geometry['height']/2
coordinates_x=np.arange(-offset_x+.4,offset_x-.3999,pitch)
coordinates_y=np.arange(-offset_y+.4,offset_y-.3999,pitch)
grid_x,grid_y=np.meshgrid(coordinates_x,coordinates_y)
rows,columns=grid_x.shape


def pad_shape(pin):
    pad=pin['pad']
    if pad[0]=='POLYGON':
        values=[value*.0254 for value in pad[1] if isinstance(value,(float,int))]
        return Polygon(list(zip(values[::2],values[1::2])))
    horizontal,vertical=pad[1]*.0254,pad[2]*.0254
    if pad[0]=='OVAL':
        radius=min(horizontal,vertical)/2
        distance=abs(horizontal-vertical)/2
        geometry=LineString([(-distance,0),(distance,0)] if horizontal>=vertical else [(0,-distance),(0,distance)]).buffer(radius)
    elif pad[0]=='ELLIPSE':
        geometry=scale(Point(0,0).buffer(1),horizontal/2,vertical/2)
    else:
        geometry=box(-horizontal/2,-vertical/2,horizontal/2,vertical/2)
    return translate(rotate(geometry,pin['rotation'],origin=(0,0)),pin['x']*.0254,pin['y']*.0254)


for reference,pin in pins.items():
    shape=pad_shape(pin)
    layers=[0,1,2] if pin['layer']==12 else [layer_ids.index(pin['layer'])]
    objects.append(dict(net=pin['net'],layers=layers,shape=shape,pin=reference,fixed=True))
    if pin['layer'] in [1,2]:
        pad_shapes.append(shape)

escapes=defaultdict(list)
if arguments.preserve_escapes_mm:
    for pin in pins.values():
        if pin['layer'] in [1,2]:
            escapes[pin['net']].append(Point(pin['x']*.0254,pin['y']*.0254))


def preserve_escape(net, centerline):
    return any(centerline.distance(point)<arguments.preserve_escapes_mm for point in escapes[net])


for wire in copper['wires']:
    if wire['layer'] not in layer_names:
        continue
    points=[(horizontal*.0254-offset_x,vertical*.0254-offset_y) for horizontal,vertical in wire['pts']]
    centerline=LineString(points)
    objects.append(dict(net=wire['net'],layers=[layer_names.index(wire['layer'])],shape=centerline.buffer(wire['width']*.0254/2),fixed=fixed_copper(wire) or preserve_escape(wire['net'],centerline),wire=wire))
for via in copper['vias']:
    center=Point(via['x']*.0254-offset_x,via['y']*.0254-offset_y)
    shape=center.buffer(via_radius)
    objects.append(dict(net=via['net'],layers=[0,1,2],shape=shape,fixed=fixed_copper(via) or preserve_escape(via['net'],center),via=via))
    via_shapes.append(shape)
holes=[Point(*position).buffer(board_geometry['mountingKeepoutDiameter']/2) for position in board_geometry['mountingHoles']]
native_path=Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
document={}
footprint_holes=defaultdict(list)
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
    elif data.get('layerId')==12 and document.get('docType')=='FOOTPRINT':
        for contour in data['path']:
            if contour[0]=='CIRCLE':
                footprint_holes[document['uuid']].append(contour[1:])
for part in model:
    for horizontal,vertical,radius in footprint_holes[part['fp']]:
        if part['layer']==2:
            vertical=-vertical
        angle=math.radians(part['rot'])
        center=((part['x']+horizontal*math.cos(angle)-vertical*math.sin(angle))*.0254,
                (part['y']+horizontal*math.sin(angle)+vertical*math.cos(angle))*.0254)
        holes.append(Point(*center).buffer(radius*.0254+.3))
power_pours=json.loads(Path(arguments.power_spec).read_text())['pours']
results=[]
rip_counts=defaultdict(int)


def clusters(net):
    selected=[item for item in objects if item['net']==net]
    parent=list(range(len(selected)))

    def root(index):
        while parent[index]!=index:
            parent[index]=parent[parent[index]]
            index=parent[index]
        return index

    tree=STRtree([item['shape'].buffer(.004) for item in selected])
    for first,item in enumerate(selected):
        for second in tree.query(item['shape'],predicate='intersects'):
            if set(item['layers'])&set(selected[second]['layers']):
                parent[root(int(second))]=root(first)
    groups=defaultdict(list)
    for index,item in enumerate(selected):
        groups[root(index)].append(item)
    if net in attachments:
        existing, pending = [], []
        for group in groups.values():
            if any(('pin' not in item and item['fixed']) or
                   ('pin' in item and item['pin'] not in attachments[net]) for item in group):
                existing.extend(group)
            else:
                pending.append(group)
        if not existing:
            raise ValueError(f'{net} has no existing attachment anchor')
        return [existing, *pending]
    return list(groups.values())


def prune_orphans(net):
    if not arguments.prune_orphans or net in protected_nets:
        return
    abandoned={id(item) for group in clusters(net)
               if not any('pin' in item or item['fixed'] for item in group) for item in group}
    if abandoned:
        objects[:]=[item for item in objects if id(item) not in abandoned]
        via_shapes[:]=[item['shape'] for item in objects if 'via' in item]


def solve(net,groups,negotiate=False,source_index=-1,via_exclusions=()):
    allowed_layers=[0,1,2] if net in inner2_allowlist or (net=='GND' and arguments.ground_backbone) else [0,2]
    groups.sort(key=lambda group:sum(item['shape'].area for item in group),reverse=True)
    target=groups[0]
    source=groups[source_index]
    if net=='GND' and arguments.ground_backbone:
        plane_obstacles=unary_union([item['shape'] for item in objects
                                     if item['net']!=net and 1 in item['layers']]).buffer(width/2+clearance+geometry_margin)
        plane_obstacles=plane_obstacles.union(unary_union(holes).buffer(width/2+geometry_margin))
        pairs=sorted((first['shape'].distance(second['shape']),
                      first['shape'].representative_point().coords[0],second['shape'].representative_point().coords[0])
                     for first in source if 1 in first['layers']
                     for second in target if 1 in second['layers'])
        for _,start,finish in pairs:
            horizontal,vertical=finish[0]-start[0],finish[1]-start[1]
            diagonal=min(abs(horizontal),abs(vertical))
            sign_horizontal=math.copysign(1,horizontal)
            sign_vertical=math.copysign(1,vertical)
            elbows=([(finish[0]-sign_horizontal*diagonal,start[1]),
                     (start[0]+sign_horizontal*diagonal,finish[1])] if abs(horizontal)>=abs(vertical)
                    else [(start[0],finish[1]-sign_vertical*diagonal),
                          (finish[0],start[1]+sign_vertical*diagonal)])
            for elbow in elbows:
                points=[start]+([elbow] if elbow not in [start,finish] else [])+[finish]
                if len(set(points))<2:
                    continue
                if not LineString(points).intersects(plane_obstacles):
                    return ([(1,points)],[]),'ground-plane direct connection'
    target_polygons=[unary_union([item['shape'] for item in target if layer in item['layers']]).buffer(.002) for layer in range(3)]
    source_polygons=[unary_union([item['shape'] for item in source if layer in item['layers']]).buffer(-width/2+.002) for layer in range(3)]
    blocked=[]
    block_polygons=[]
    foreign=[]
    soft=[]
    for layer in range(3):
        shapes=[item['shape'] for item in objects if item['net']!=net and layer in item['layers'] and (not negotiate or item['fixed'])]
        soft_cost=np.ones_like(grid_x)
        if negotiate:
            soft_nets={item['net'] for item in objects if item['net']!=net and layer in item['layers'] and not item['fixed']}
            for soft_net in soft_nets:
                selected_shapes=[item['shape'] for item in objects if item['net']==soft_net and layer in item['layers'] and not item['fixed']]
                occupied=contains_xy(unary_union(selected_shapes).buffer(width/2+clearance+geometry_margin),grid_x,grid_y)
                soft_cost[occupied]=np.maximum(soft_cost[occupied],35+8*rip_counts[soft_net])
        soft.append(soft_cost)
        if layer==2:
            shapes += [box(pour['x0'],pour['y0'],pour['x1'],pour['y1']) for pour in power_pours if pour['net']!=net]
        foreign.extend(shapes)
        polygon=unary_union(shapes).buffer(width/2+clearance+geometry_margin)
        polygon=polygon.union(unary_union(holes).buffer(width/2+geometry_margin))
        block_polygons.append(polygon)
        blocked.append(contains_xy(polygon,grid_x,grid_y))
    foreign.extend(LineString([((horizontal*.0254-offset_x),(vertical*.0254-offset_y))
                              for horizontal,vertical in wire['pts']]).buffer(wire['width']*.0254/2)
                   for wire in passthrough_wires if wire['net']!=net)
    via_block=unary_union(foreign).buffer(via_radius+clearance+geometry_margin)
    via_block=via_block.union(unary_union(holes).buffer(via_radius+geometry_margin))
    via_block=via_block.union(unary_union([drill['shape'] for drill in component_drills]).buffer(.1524+.3+geometry_margin))
    via_block=via_block.union(unary_union(pad_shapes).buffer(via_radius+.05+geometry_margin))
    if not negotiate:
        via_block=via_block.union(unary_union(via_shapes).buffer(via_radius+.165))
    via_allowed=~contains_xy(via_block,grid_x,grid_y)
    for center in via_exclusions:
        via_allowed &= ~contains_xy(Point(*center).buffer(.16),grid_x,grid_y)
    via_edge_margin=via_radius+.3+geometry_margin
    via_allowed &= (np.abs(grid_x)<=offset_x-via_edge_margin)&(np.abs(grid_y)<=offset_y-via_edge_margin)
    via_allowed &= np.sum(np.logical_not(np.array(blocked)[allowed_layers]),axis=0)>=2
    targets=np.array([contains_xy(polygon,grid_x,grid_y) for polygon in target_polygons])
    starts=np.array([contains_xy(polygon,grid_x,grid_y)&~blocked[layer] if layer in allowed_layers else np.zeros_like(blocked[layer]) for layer,polygon in enumerate(source_polygons)])
    targets[[layer for layer in range(3) if layer not in allowed_layers]]=False
    target_points=np.argwhere(targets)
    if not len(target_points) or not starts.any():
        return None,'no legal grid terminal'
    minimum_row,minimum_column=target_points[:,1:].min(axis=0)
    maximum_row,maximum_column=target_points[:,1:].max(axis=0)

    def heuristic(row,column):
        vertical=max(minimum_row-row,row-maximum_row,0)
        horizontal=max(minimum_column-column,column-maximum_column,0)
        return max(vertical,horizontal)+(math.sqrt(2)-1)*min(vertical,horizontal)

    queue=[]
    costs={}
    parents={}
    for layer,row,column in np.argwhere(starts):
        key=(int(layer),int(row),int(column))
        costs[key]=0
        heapq.heappush(queue,(heuristic(row,column),0,key))
    moves=[(vertical,horizontal) for vertical in [-1,0,1] for horizontal in [-1,0,1] if horizontal or vertical]
    layer_costs=[arguments.top_cost,1 if arguments.ground_backbone else arguments.inner2_cost,1]
    via_cost=55 if arguments.via_cost_mm is None else arguments.via_cost_mm/pitch
    finish=None
    while queue and len(costs)<1800000:
        _,current_cost,current=heapq.heappop(queue)
        if current_cost>costs[current]+1e-7:
            continue
        layer,row,column=current
        if targets[layer,row,column]:
            finish=current
            break
        neighbors=[]
        for vertical,horizontal in moves:
            next_row,next_column=row+vertical,column+horizontal
            if not (0<=next_row<rows and 0<=next_column<columns) or blocked[layer][next_row,next_column]:
                continue
            if vertical and horizontal and (blocked[layer][row+vertical,column] or blocked[layer][row,column+horizontal]):
                continue
            penalty=soft[layer][next_row,next_column] if negotiate else 1
            penalty*=layer_costs[layer]
            neighbors.append(((layer,next_row,next_column),math.hypot(vertical,horizontal)*penalty))
        if via_allowed[row,column]:
            neighbors.extend(((next_layer,row,column),via_cost) for next_layer in allowed_layers if next_layer!=layer and not blocked[next_layer][row,column])
        for neighbor,distance in neighbors:
            candidate=current_cost+distance
            if candidate<costs.get(neighbor,math.inf):
                costs[neighbor]=candidate
                parents[neighbor]=current
                heapq.heappush(queue,(candidate+heuristic(neighbor[1],neighbor[2]),candidate,neighbor))
    if finish is None:
        if arguments.diagnostics:
            reachable={}
            for selected_layer in allowed_layers:
                nodes=[(row,column) for layer,row,column in costs if layer==selected_layer]
                if nodes:
                    reachable[layer_names[selected_layer]]=dict(count=len(nodes),
                        boundsMm=[float(coordinates_x[min(node[1] for node in nodes)]),
                                  float(coordinates_y[min(node[0] for node in nodes)]),
                                  float(coordinates_x[max(node[1] for node in nodes)]),
                                  float(coordinates_y[max(node[0] for node in nodes)])],
                        viaSites=sum(bool(via_allowed[row,column]) for row,column in nodes))
            print(json.dumps(dict(net=net,sourcePins=[item['pin'] for item in source if 'pin' in item],
                                  targetPins=[item['pin'] for item in target if 'pin' in item],
                                  reachable=reachable)),flush=True)
        return None,f'no path after {len(costs)} nodes'
    path=[finish]
    while path[-1] in parents:
        path.append(parents[path[-1]])
    path.reverse()
    segments=[]
    vias=[]
    chunk=[]
    for index,node in enumerate(path):
        layer,row,column=node
        point=(float(coordinates_x[column]),float(coordinates_y[row]))
        if chunk and layer!=path[index-1][0]:
            segments.append((path[index-1][0],chunk))
            vias.append(point)
            chunk=[point]
        else:
            chunk.append(point)
    if len(chunk)>1:
        segments.append((path[-1][0],chunk))
    conflict=next((first for index,first in enumerate(vias) for last in vias[:index] if math.dist(first,last)<.615),None)
    if conflict is not None:
        if len(via_exclusions)<arguments.via_retries:
            return solve(net,groups,negotiate,source_index,(*via_exclusions,conflict))
        return None,'new via drill spacing check failed'
    simplified=[]
    for layer,points in segments:
        if len(points)<2:
            continue
        shortcut_obstacles=block_polygons[layer]
        if negotiate:
            raw_path=LineString(points).buffer(width/2+clearance+geometry_margin)
            untouched=[item['shape'] for item in objects if item['net']!=net and not item['fixed']
                       and layer in item['layers'] and not raw_path.intersects(item['shape'])]
            shortcut_obstacles=shortcut_obstacles.union(unary_union(untouched).buffer(width/2+clearance+geometry_margin))
        corners=[points[0]]
        start_index=0
        while start_index<len(points)-1:
            start=points[start_index]
            selected=None
            for end_index in range(len(points)-1,start_index,-1):
                finish=points[end_index]
                horizontal,vertical=finish[0]-start[0],finish[1]-start[1]
                diagonal=min(abs(horizontal),abs(vertical))
                sign_horizontal=math.copysign(1,horizontal)
                sign_vertical=math.copysign(1,vertical)
                if abs(horizontal)>=abs(vertical):
                    elbows=[(finish[0]-sign_horizontal*diagonal,start[1]),
                            (start[0]+sign_horizontal*diagonal,finish[1])]
                else:
                    elbows=[(start[0],finish[1]-sign_vertical*diagonal),
                            (finish[0],start[1]+sign_vertical*diagonal)]
                for elbow in elbows:
                    route=[start]
                    if math.dist(start,elbow)>1e-8 and math.dist(elbow,finish)>1e-8:
                        route.append(elbow)
                    route.append(finish)
                    if not LineString(route).intersects(shortcut_obstacles):
                        selected=(end_index,route)
                        break
                if selected:
                    break
            if selected is None:
                return None,'octilinear simplification failed'
            start_index,route=selected
            corners.extend(route[1:])
        if any(LineString([first,last]).intersects(block_polygons[layer]) for first,last in zip(corners,corners[1:])):
            return None,'continuous geometry check failed'
        simplified.append((layer,corners))
    terminal_pads=[item['shape'].centroid for group in groups for item in group if 'pin' in item]
    if arguments.max_detour and len(terminal_pads)==2:
        distance=terminal_pads[0].distance(terminal_pads[1])
        length=sum(LineString(points).length for _,points in simplified)
        if length>arguments.max_detour*distance:
            return None,f'detour limit exceeded ({length:.2f} mm / {distance:.2f} mm)'
    return (simplified,vias),'ok'


def add_route(net, solution, fixed):
    segments,vias=solution
    route_type='protect' if fixed else None
    for layer,points in segments:
        wire=dict(net=net,layer=layer_names[layer],width=width/.0254,
                  pts=[((horizontal+offset_x)/.0254,(vertical+offset_y)/.0254) for horizontal,vertical in points],type=route_type)
        objects.append(dict(net=net,layers=[layer],shape=LineString(points).buffer(width/2),fixed=fixed,wire=wire))
    for horizontal,vertical in vias:
        via=dict(net=net,x=(horizontal+offset_x)/.0254,y=(vertical+offset_y)/.0254,padstack='via0',type=route_type)
        shape=Point(horizontal,vertical).buffer(via_radius)
        objects.append(dict(net=net,layers=[0,1,2],shape=shape,fixed=fixed,via=via))
        via_shapes.append(shape)


issues=json.loads(Path(arguments.analysis).read_text())['issues']
queue_nets=list(dict.fromkeys(issue['nets'][0] for issue in issues if issue['kind']=='unrouted'))
queue_nets=list(dict.fromkeys(arguments.net+queue_nets+arguments.drop_normal_net+arguments.drop_net))
queue_nets=[net for net in queue_nets if (net!='GND' or arguments.ground_backbone or net in attachments) and (not arguments.net or net in arguments.net)]
if arguments.ground_backbone and queue_nets != ['GND']:
    parser.error('--ground-backbone requires --net GND and unresolved ground connectivity')
iterations=0
while queue_nets and iterations<arguments.iterations:
    net=queue_nets.pop(0)
    prune_orphans(net)
    width=net_width(net)
    fixed_repair=arguments.protect_repairs or net in protected_nets
    iterations+=1
    while True:
        groups=clusters(net)
        if len(groups)<=1:
            break
        source_indices=range(len(groups)-1,0,-1) if arguments.try_all_clusters else [-1]
        solution=None
        for source_index in source_indices:
            solution,message=solve(net,groups,source_index=source_index)
            if solution is None and arguments.negotiate:
                solution,message=solve(net,groups,True,source_index=source_index)
            if solution is not None:
                break
        print(net,len(groups),message,flush=True)
        results.append(dict(net=net,components=len(groups),message=message))
        if solution is None:
            break
        segments,vias=solution
        intruders=set()
        removed_objects=[]
        proposed=[(layer,LineString(points).buffer(width/2+clearance+geometry_margin)) for layer,points in segments]
        proposed.extend((layer,Point(horizontal,vertical).buffer(via_radius+clearance+geometry_margin)) for horizontal,vertical in vias for layer in range(3))
        for item in objects:
            if item['net']!=net and not item['fixed'] and any(layer in item['layers'] and shape.intersects(item['shape']) for layer,shape in proposed):
                intruders.add(item['net'])
                removed_objects.append(item)
        if intruders:
            if not arguments.negotiate:
                results.append(dict(net=net,message='unnegotiated route touches foreign copper',intruders=sorted(intruders)))
                break
            print('ripup',net,sorted(intruders),flush=True)
            removed_ids={id(item) for item in removed_objects}
            objects[:]=[item for item in objects if item['fixed'] or (id(item) not in removed_ids if arguments.ripup_scope=='object' else item['net'] not in intruders)]
            via_shapes[:]=[item['shape'] for item in objects if 'via' in item]
            for other_net in sorted(intruders,key=lambda name:rip_counts[name]):
                rip_counts[other_net]+=1
                prune_orphans(other_net)
                if other_net not in queue_nets:
                    queue_nets.append(other_net)
        add_route(net,solution,fixed_repair)

for net in dict.fromkeys(arguments.rework_net):
    if any(wire['net']==net for wire in passthrough_wires):
        continue
    groups=clusters(net)
    if len(groups)!=1 or sum('pin' in item for item in groups[0])!=2:
        continue
    width=net_width(net)
    original=[item for item in groups[0] if 'pin' not in item]
    objects[:]=[item for item in objects if item['net']!=net or 'pin' in item]
    via_shapes[:]=[item['shape'] for item in objects if 'via' in item]
    solution,message=solve(net,clusters(net))
    accepted=False
    if solution:
        segments,vias=solution
        old_lengths=defaultdict(float)
        for item in original:
            if 'wire' in item:
                old_lengths[item['layers'][0]]+=LineString(item['wire']['pts']).length*.0254
        new_lengths=defaultdict(float)
        for layer,points in segments:
            new_lengths[layer]+=LineString(points).length
        costs=[arguments.top_cost,arguments.inner2_cost,1]
        price=arguments.via_cost_mm or 55*pitch
        old_score=sum(costs[layer]*span for layer,span in old_lengths.items())+price*sum('via' in item for item in original)
        new_score=sum(costs[layer]*span for layer,span in new_lengths.items())+price*len(vias)
        old_length=sum(old_lengths.values())
        accepted=new_score<old_score-.10 and sum(new_lengths.values())<=old_length+min(1,old_length*.06)
        if accepted:
            add_route(net,solution,False)
        else:
            message='original route scored better'
    if not accepted:
        objects.extend(original)
    via_shapes[:]=[item['shape'] for item in objects if 'via' in item]
    results.append(dict(net=net,reworked=accepted,message=message))
    print(net,'reworked' if accepted else 'retained',message,flush=True)

source=Path(arguments.session).read_text()
network=_pcb(_tree(source)).kids('routes')[0].kids('network_out')[0]
additions=[]
extra_wires=[item['wire'] for item in objects if 'wire' in item]+passthrough_wires
nets=list(dict.fromkeys([item['net'] for item in objects if 'wire' in item or 'via' in item]+[wire['net'] for wire in passthrough_wires]))
extra_vias=[item['via'] for item in objects if 'via' in item]
for net in nets:
    additions.append(f'      (net {net}')
    for wire in extra_wires:
        if wire['net']==net:
            coordinates=' '.join(f'{round(horizontal*1000)} {round(vertical*1000)}' for horizontal,vertical in wire['pts'])
            fixed=f' (type {wire["type"]})' if wire.get('type') else ''
            additions.append(f'        (wire (path {wire["layer"]} {round(wire["width"]*1000)} {coordinates}){fixed})')
    for via in extra_vias:
        if via['net']==net:
            fixed=f' (type {via["type"]})' if via.get('type') else ''
            additions.append(f'        (via via0 {round(via["x"]*1000)} {round(via["y"]*1000)}{fixed})')
    additions.append('      )')
result=_splice(source,[(network.s,network.e,'(network_out\n'+'\n'.join(additions)+'\n    )')])
destination=Path(arguments.destination)
destination.parent.mkdir(parents=True,exist_ok=True)
destination.write_text(result)
source_paths=[Path(arguments.session),Path(arguments.analysis),Path(__file__),Path(__file__).with_name('pcb_drill_geometry.py'),Path(arguments.model),Path('design/board-geometry.json'),Path(arguments.power_spec),Path(arguments.native_rules_state),arguments.inner2_policy,native_path]
destination.with_suffix('.json').write_text(json.dumps(dict(results=results,wires=len(extra_wires),vias=len(extra_vias),pendingNets=queue_nets,ripCounts=dict(rip_counts),options=vars(arguments),sourceHashes={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths},nativeImportPerformed=False,fabricationReleased=False,sha256=hashlib.sha256(result.encode()).hexdigest()),indent=2,default=str)+'\n')
