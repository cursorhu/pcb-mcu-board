import argparse
import ctypes
import hashlib
import heapq
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

sys.path[:0]=[str(Path('output/tools/python-deps').resolve()),str(Path('scripts').resolve())]
import numpy as np
from shapely import contains_xy, make_valid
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
parser.add_argument('--lock-net',action='append',default=[])
parser.add_argument('--reserve-vias',action='store_true')
parser.add_argument('--native-rules-state',default='reports/revc-completion-fanout-state.json')
parser.add_argument('--power-spec',default='design/revc-power-pours.json')
parser.add_argument('--try-all-clusters',action='store_true')
parser.add_argument('--diagnostics',action='store_true')
parser.add_argument('--model',default='reports/revc-board-model.json')
parser.add_argument('--ground-backbone',action='store_true')
parser.add_argument('--ground-pours')
parser.add_argument('--prune-orphans',action='store_true')
parser.add_argument('--signal-width-mm',type=float,default=.1524)
parser.add_argument('--grid-engine')
parser.add_argument('--via-cost-mm',type=float,default=2.75)
parser.add_argument('--move-window',type=float,nargs=4,metavar=('X0','Y0','X1','Y1'))
parser.add_argument('--connect-nearest',action='store_true')
parser.add_argument('--congestion-memory',action='store_true')
parser.add_argument('--transactional',action='store_true')
parser.add_argument('--repair-depth',type=int,choices=[0,1,2],default=0)
arguments=parser.parse_args()
if not .025<=arguments.pitch<=.2 or arguments.iterations<1:
    parser.error('pitch must be 0.025..0.2 mm and iterations must be positive')
if not .1397<=arguments.signal_width_mm<=.254:
    parser.error('signal width must be 0.1397..0.254 mm')
if Path(arguments.destination).exists():
    parser.error('Choose a new destination to preserve the existing candidate')
grid_library=grid_search=None
if arguments.grid_engine:
    grid_library=ctypes.CDLL(str(Path(arguments.grid_engine).resolve()))
    grid_search=grid_library.search_grid
    grid_search.argtypes=[ctypes.c_int]*4+[ctypes.c_void_p]*5+[ctypes.c_float]+[ctypes.c_void_p]*2
    grid_search.restype=ctypes.c_int
tool_root=Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(tool_root/'free-router'))
from free_router.critical import _pcb, _splice, _tree, read_copper

model=json.loads(Path(arguments.model).read_text())['value']['comps']
component_drills=list(component_drill_envelopes(model))
pins={part['des']+'.'+pin['n']:pin for part in model for pin in part['pins']}
layer_names=['TopLayer','Inner1' if arguments.ground_backbone else 'Inner2','BottomLayer']
layer_ids=[1,15 if arguments.ground_backbone else 16,2]
if arguments.ground_pours:
    layer_names.append('Inner2')
    layer_ids.append(16)
layer_count=len(layer_names)
copper=read_copper(Path(arguments.session).read_text())
for kind,items in copper.items():
    copper[kind]=[item for item in items if item['net'] not in arguments.drop_net and (item['net'] not in arguments.drop_normal_net or item['type'] in ['protect','fix','shove_fixed'])]
protected_nets={'GND','+3V3','+5V_SYS','+5V_DUT','VBUS_USB','USB_3V3','VDDA_3V3','VREF_3V3','LIN_VSUP','LIN_12V_IN','USB_DP','USB_DM','HSE_CLK','HSE_SRC','BUCK_SW','BUCK_PG','CAN_H','CAN_L','CAN_RX','LIN_BUS'}
protected_nets.update(arguments.lock_net)
if set(arguments.move_net)&protected_nets or (arguments.move_net and not arguments.negotiate):
    parser.error('--move-net requires negotiation and cannot unlock protected nets')
passthrough_wires=[wire for wire in copper['wires'] if wire['layer'] not in layer_names]
inner2_allowlist=set(json.loads(Path('design/revc-inner2-routing-allowlist.json').read_text())['approvedNets'])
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
move_window=box(*arguments.move_window) if arguments.move_window else None
board_geometry=json.loads(Path('design/board-geometry.json').read_text())
offset_x,offset_y=board_geometry['width']/2,board_geometry['height']/2
coordinates_x=np.arange(-offset_x+.4,offset_x-.3999,pitch)
coordinates_y=np.arange(-offset_y+.4,offset_y-.3999,pitch)
grid_x,grid_y=np.meshgrid(coordinates_x,coordinates_y)
rows,columns=grid_x.shape
grid_history=np.zeros((layer_count,rows,columns),dtype=np.float32) if arguments.congestion_memory else None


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
    layers=list(range(4 if arguments.ground_pours else 3)) if pin['layer']==12 else [layer_ids.index(pin['layer'])]
    objects.append(dict(net=pin['net'],layers=layers,shape=shape,pin=reference,fixed=True))
    if pin['layer'] in [1,2]:
        pad_shapes.append(shape)
for wire in copper['wires']:
    if wire['layer'] not in layer_names:
        continue
    points=[(horizontal*.0254-offset_x,vertical*.0254-offset_y) for horizontal,vertical in wire['pts']]
    shape=LineString(points).buffer(wire['width']*.0254/2)
    objects.append(dict(net=wire['net'],layers=[layer_names.index(wire['layer'])],shape=shape,
                        fixed=fixed_copper(wire) or (move_window is not None and not move_window.covers(shape)),wire=wire))
for via in copper['vias']:
    shape=Point(via['x']*.0254-offset_x,via['y']*.0254-offset_y).buffer(via_radius)
    objects.append(dict(net=via['net'],layers=list(range(4 if arguments.ground_pours else 3)),shape=shape,
                        fixed=fixed_copper(via) or (move_window is not None and not move_window.covers(shape)),via=via))
    via_shapes.append(shape)
if arguments.ground_pours:
    if not arguments.ground_backbone:
        parser.error('--ground-pours requires --ground-backbone')
    from filled_ground import polygons, fill_ring
    for pour in json.loads(Path(arguments.ground_pours).read_text())['value']['pours']:
        if pour['net']!='GND':
            continue
        for fill in pour['fills']:
            rings=[ring for contour in fill['path']['complexPolygon'] if not (ring:=fill_ring(contour)).is_empty]
            if not rings:
                continue
            region=make_valid(Polygon(rings[0].exterior.coords,[ring.exterior.coords for ring in rings[1:]]))
            objects.extend(dict(net='GND',layers=[{1:0,15:1,2:2,16:3}[pour['layer']]],
                                shape=polygon,fixed=True,fill=True) for polygon in polygons(region))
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
extra_wires=[]
extra_vias=[]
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
    return [group for group in groups.values() if any(not item.get('fill') for item in group)]


def prune_orphans(net):
    if not arguments.prune_orphans or net in protected_nets:
        return
    abandoned={id(item) for group in clusters(net)
               if not any('pin' in item or item['fixed'] for item in group) for item in group}
    if abandoned:
        objects[:]=[item for item in objects if id(item) not in abandoned]
        via_shapes[:]=[item['shape'] for item in objects if 'via' in item]


def solve(net,groups,negotiate=False,source_index=-1):
    allowed_layers=[0,2]
    if net=='GND' and arguments.ground_backbone:
        allowed_layers.append(1)
    elif net in inner2_allowlist and 16 in layer_ids:
        allowed_layers.append(layer_ids.index(16))
    groups.sort(key=lambda group:sum(item['shape'].area for item in group),reverse=True)
    target=groups[0]
    source=groups[source_index]
    if arguments.connect_nearest:
        target=[item for group in groups if group is not source for item in group]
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
    target_polygons=[unary_union([item['shape'] for item in target if layer in item['layers']]).buffer(.002) for layer in range(layer_count)]
    source_polygons=[unary_union([item['shape'] for item in source if layer in item['layers']]).buffer(-width/2+.002) for layer in range(layer_count)]
    blocked=[]
    block_polygons=[]
    foreign=[]
    soft=[]
    for layer in range(layer_count):
        shapes=[item['shape'] for item in objects if item['net']!=net and not item.get('fill') and layer in item['layers'] and (not negotiate or item['fixed'])]
        soft_cost=np.ones_like(grid_x)
        if negotiate:
            selected_shapes=[item['shape'] for item in objects if item['net']!=net and layer in item['layers'] and not item['fixed']]
            occupied=contains_xy(unary_union(selected_shapes).buffer(width/2+clearance+geometry_margin),grid_x,grid_y)
            soft_cost[occupied]=35
            if grid_history is not None:
                soft_cost+=grid_history[layer]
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
    if negotiate and arguments.reserve_vias:
        movable_obstacles=[item['shape'] for item in objects if item['net']!=net and not item['fixed']]
        via_block=via_block.union(unary_union(movable_obstacles).buffer(via_radius+clearance+geometry_margin))
    via_block=via_block.union(unary_union(holes).buffer(via_radius+geometry_margin))
    via_block=via_block.union(unary_union([drill['shape'] for drill in component_drills]).buffer(.1524+.3+geometry_margin))
    via_block=via_block.union(unary_union(pad_shapes).buffer(via_radius+.05+geometry_margin))
    existing_drills=[item['shape'] for item in objects if 'via' in item and
                     (not negotiate or item['fixed'] or item['net']==net)]
    via_block=via_block.union(unary_union(existing_drills).buffer(.3+geometry_margin))
    via_allowed=~contains_xy(via_block,grid_x,grid_y)
    via_edge_margin=via_radius+.3+geometry_margin
    via_allowed &= (np.abs(grid_x)<=offset_x-via_edge_margin)&(np.abs(grid_y)<=offset_y-via_edge_margin)
    via_allowed &= np.sum(np.logical_not(np.array(blocked)[allowed_layers]),axis=0)>=2
    targets=np.array([contains_xy(polygon,grid_x,grid_y) for polygon in target_polygons])
    starts=np.array([contains_xy(polygon,grid_x,grid_y)&~blocked[layer] if layer in allowed_layers else np.zeros_like(blocked[layer]) for layer,polygon in enumerate(source_polygons)])
    targets[[layer for layer in range(layer_count) if layer not in allowed_layers]]=False
    target_points=np.argwhere(targets)
    if not len(target_points) or not starts.any():
        return None,'no legal grid terminal'
    minimum_row,minimum_column=target_points[:,1:].min(axis=0)
    maximum_row,maximum_column=target_points[:,1:].max(axis=0)

    def heuristic(row,column):
        return math.hypot(max(minimum_row-row,row-maximum_row,0),max(minimum_column-column,column-maximum_column,0))

    if grid_search:
        shape=(layer_count,rows,columns)
        storage=np.empty(np.prod(shape),dtype=np.int32)
        reach=np.zeros((layer_count,6),dtype=np.int32)
        masks=[np.ascontiguousarray(mask,dtype=np.uint8) for mask in (blocked,via_allowed,starts,targets)]
        costs_grid=np.ascontiguousarray(soft,dtype=np.float32)
        solution,message=None,'no path'
        for retry in range(12):
            length=grid_search(rows,columns,layer_count,sum(1<<layer for layer in allowed_layers),
                               *(mask.ctypes.data for mask in masks),costs_grid.ctypes.data,
                               arguments.via_cost_mm/pitch,storage.ctypes.data,reach.ctypes.data)
            if not length:
                break
            nodes=[tuple(int(value) for value in node) for node in zip(*np.unravel_index(storage[:length],shape))]
            solution,message=simplify(net,nodes,block_polygons,negotiate)
            if message!='new via drill spacing check failed':
                return solution,message
            changes=[node[1:] for first,node in zip(nodes,nodes[1:]) if first[0]!=node[0]]
            earlier,later=next((first,second) for index,second in enumerate(changes) for first in changes[:index]
                               if math.dist(first,second)*pitch<.615)
            row,column=(earlier,later)[retry%2]
            masks[1][(grid_x-coordinates_x[column])**2+(grid_y-coordinates_y[row])**2<(.25**2)]=0
        if not length:
            if arguments.diagnostics:
                reachable={layer_names[layer]:dict(count=int(info[0]),boundsMm=[float(coordinates_x[info[1]]),
                           float(coordinates_y[info[2]]),float(coordinates_x[info[3]]),float(coordinates_y[info[4]])],
                           viaSites=int(info[5])) for layer,info in enumerate(reach) if info[0]}
                print(json.dumps(dict(net=net,sourcePins=[item['pin'] for item in source if 'pin' in item],
                                      targetPins=[item['pin'] for item in target if 'pin' in item],reachable=reachable)),flush=True)
            return None,f'no path after {sum(reach[:,0])} nodes'
        return solution,message

    queue=[]
    costs={}
    parents={}
    for layer,row,column in np.argwhere(starts):
        key=(int(layer),int(row),int(column))
        costs[key]=0
        heapq.heappush(queue,(heuristic(row,column),0,key))
    moves=[(vertical,horizontal) for vertical in [-1,0,1] for horizontal in [-1,0,1] if horizontal or vertical]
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
            neighbors.append(((layer,next_row,next_column),math.hypot(vertical,horizontal)*penalty))
        if via_allowed[row,column]:
            neighbors.extend(((next_layer,row,column),arguments.via_cost_mm/pitch) for next_layer in allowed_layers if next_layer!=layer and not blocked[next_layer][row,column])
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
    return simplify(net,path,block_polygons,negotiate)


def simplify(net,path,block_polygons,negotiate):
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
    if any(math.dist(first,last)<.615 for index,first in enumerate(vias) for last in vias[:index]):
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
    return (simplified,vias),'ok'


issues=json.loads(Path(arguments.analysis).read_text())['issues']
queue_nets=list(dict.fromkeys(issue['nets'][0] for issue in issues if issue['kind']=='unrouted'))
queue_nets=list(dict.fromkeys(arguments.net+queue_nets+arguments.drop_normal_net+arguments.drop_net))
queue_nets=[net for net in queue_nets if (net!='GND' or arguments.ground_backbone) and (not arguments.net or net in arguments.net)]
if arguments.ground_backbone and 'GND' not in queue_nets:
    parser.error('--ground-backbone requires --net GND and unresolved ground connectivity')


def append_solution(net, solution):
    segments, stitches = solution
    for layer, points in segments:
        shape = LineString(points).buffer(width / 2)
        wire = dict(net=net, layer=layer_names[layer], width=width/.0254,
                    pts=[((horizontal+offset_x)/.0254,(vertical+offset_y)/.0254) for horizontal,vertical in points],
                    type='protect')
        objects.append(dict(net=net, layers=[layer], shape=shape, fixed=True, wire=wire))
    for horizontal, vertical in stitches:
        shape = Point(horizontal, vertical).buffer(via_radius)
        via = dict(net=net, x=(horizontal+offset_x)/.0254, y=(vertical+offset_y)/.0254,
                   padstack='via0', type='protect')
        objects.append(dict(net=net, layers=list(range(layer_count)), shape=shape, fixed=True, via=via))


def cut_list(net, solution):
    segments, stitches = solution
    paths = [(layer, LineString(points).buffer(width/2+clearance+geometry_margin)) for layer,points in segments]
    holes = [Point(*position) for position in stitches]
    return [item for item in objects if item['net'] != net and not item['fixed'] and
            (any(layer in item['layers'] and path.intersects(item['shape']) for layer,path in paths) or
             any(hole.distance(item['shape']) < via_radius+(0.3 if 'via' in item else clearance)+geometry_margin
                 for hole in holes))]


def restore_group(scope, depth):
    global width
    while incomplete := [name for name, count in scope.items() if len(clusters(name)) > count]:
        net = max(incomplete, key=lambda name: len(clusters(name))-scope[name])
        groups = clusters(net)
        width = net_width(net)
        repair, _ = solve(net, groups)
        if repair:
            append_solution(net, repair)
            if len(clusters(net)) >= len(groups):
                return [net]
            continue
        if not depth:
            return [net]
        repair, _ = solve(net, groups, negotiate=True)
        if repair is None:
            return [net]
        neighbors = cut_list(net, repair)
        related = {item['net'] for item in neighbors}
        if not related or len(related) > 4:
            return [net]
        snapshot = list(objects)
        target_counts = {name: min(scope.get(name, float('inf')),len(clusters(name))) for name in related}
        selected = {id(item) for item in neighbors}
        objects[:] = [item for item in objects if id(item) not in selected]
        append_solution(net, repair)
        if len(clusters(net)) >= len(groups) or restore_group(target_counts, depth-1):
            objects[:] = snapshot
            return [net]
    return []


if arguments.transactional:
    initial_queue = list(queue_nets)
    queue_nets.clear()
    for net in initial_queue:
        width = net_width(net)
        attempts = 0
        while len(groups := clusters(net)) > 1:
            first_count = len(groups)
            accepted, locked = False, set()
            for source_index in range(first_count-1, 0, -1) if arguments.try_all_clusters else range(first_count-1, first_count):
                locked.clear()
                for retry in range(4):
                    width = net_width(net)
                    attempts += 1
                    if attempts > arguments.iterations:
                        break
                    temporarily_fixed = [item for item in objects if not item['fixed'] and item['net'] in locked]
                    for item in temporarily_fixed:
                        item['fixed'] = True
                    solution, reason = solve(net, groups, negotiate=arguments.negotiate, source_index=source_index)
                    for item in temporarily_fixed:
                        item['fixed'] = False
                    if solution is None:
                        print('Transaction blocked', net, source_index, reason, flush=True)
                        break
                    removals = cut_list(net, solution)
                    touched = sorted({item['net'] for item in removals})
                    before = {other:len(clusters(other)) for other in touched}
                    if len(touched) > 7:
                        locked.add(next((other for other in touched if other not in locked), touched[0]))
                        continue
                    baseline_objects = list(objects)
                    exclude = {id(item) for item in removals}
                    objects[:] = [item for item in objects if id(item) not in exclude]
                    append_solution(net, solution)
                    for other in touched:
                        prune_orphans(other)
                    failed = restore_group(before, arguments.repair_depth)
                    if not failed and len(clusters(net)) < first_count:
                        print('Committed', net, first_count, 'restored', touched, flush=True)
                        results.append(dict(net=net, components=first_count, message='transaction ok', restored=touched))
                        accepted = True
                        break
                    print('Rolled back', net, 'unable to restore', failed, flush=True)
                    objects[:] = baseline_objects
                    locked.update(failed)
                    if not failed:
                        break
                if accepted or attempts > arguments.iterations:
                    break
            if not accepted:
                results.append(dict(net=net, components=first_count, message='no non-regressive transaction'))
                break
iterations=0
while queue_nets and iterations<arguments.iterations:
    net=queue_nets.pop(0)
    prune_orphans(net)
    width=net_width(net)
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
        proposed.extend((layer,Point(horizontal,vertical).buffer(via_radius+.3+geometry_margin)) for horizontal,vertical in vias for layer in range(layer_count))
        for item in objects:
            if item['net']!=net and not item['fixed'] and any(layer in item['layers'] and shape.intersects(item['shape']) for layer,shape in proposed):
                intruders.add(item['net'])
                removed_objects.append(item)
        if intruders:
            if not arguments.negotiate:
                results.append(dict(net=net,message='unnegotiated route touches foreign copper',intruders=sorted(intruders)))
                break
            print('ripup',net,sorted(intruders),flush=True)
            if grid_history is not None:
                for layer,shape in proposed:
                    collisions=[shape.intersection(item['shape'].buffer(.25)) for item in removed_objects
                                if layer in item['layers'] and shape.distance(item['shape'])<.01]
                    if collisions:
                        region=unary_union(collisions).buffer(.35)
                        grid_history[layer][contains_xy(region,grid_x,grid_y)]+=20
            removed_ids={id(item) for item in removed_objects}
            objects[:]=[item for item in objects if item['fixed'] or (id(item) not in removed_ids if arguments.ripup_scope=='object' else item['net'] not in intruders)]
            via_shapes[:]=[item['shape'] for item in objects if 'via' in item]
            for other_net in sorted(intruders,key=lambda name:rip_counts[name]):
                rip_counts[other_net]+=1
                prune_orphans(other_net)
                if other_net not in queue_nets:
                    queue_nets.append(other_net)
        for layer,points in segments:
            shape=LineString(points).buffer(width/2)
            wire=dict(net=net,layer=layer_names[layer],width=width/.0254,pts=[((horizontal+offset_x)/.0254,(vertical+offset_y)/.0254) for horizontal,vertical in points],type='protect' if arguments.protect_repairs else None)
            objects.append(dict(net=net,layers=[layer],shape=shape,fixed=arguments.protect_repairs or net in protected_nets,wire=wire))
            extra_wires.append(wire)
        for horizontal,vertical in vias:
            shape=Point(horizontal,vertical).buffer(via_radius)
            via_shapes.append(shape)
            via=dict(net=net,x=(horizontal+offset_x)/.0254,y=(vertical+offset_y)/.0254,padstack='via0',type='protect' if arguments.protect_repairs else None)
            objects.append(dict(net=net,layers=list(range(4 if arguments.ground_pours else 3)),shape=shape,fixed=arguments.protect_repairs or net in protected_nets,via=via))
            extra_vias.append(via)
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
source_paths=[Path(arguments.session),Path(arguments.analysis),Path(__file__),Path(__file__).with_name('pcb_drill_geometry.py'),Path(arguments.model),Path('design/board-geometry.json'),Path(arguments.power_spec),Path(arguments.native_rules_state),native_path]
destination.with_suffix('.json').write_text(json.dumps(dict(results=results,wires=len(extra_wires),vias=len(extra_vias),pendingNets=queue_nets,ripCounts=dict(rip_counts),options=vars(arguments),sourceHashes={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths},nativeImportPerformed=False,fabricationReleased=False,sha256=hashlib.sha256(result.encode()).hexdigest()),indent=2)+'\n')
