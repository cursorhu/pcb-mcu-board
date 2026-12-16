import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

tool_root=Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(tool_root/'free-router'))
from free_router.critical import _pcb, _splice, _tree, read_copper

parser=argparse.ArgumentParser()
parser.add_argument('session')
parser.add_argument('via_audit')
parser.add_argument('destination')
parser.add_argument('--escape-analysis')
arguments=parser.parse_args()
source_path=Path(arguments.session)
source=source_path.read_text()
audit=json.loads(Path(arguments.via_audit).read_text())
if audit['sourceHashes'][str(source_path)]!=hashlib.sha256(source_path.read_bytes()).hexdigest():
    raise SystemExit('Via audit does not match input session')
copper=read_copper(source)
rules=json.loads(Path('design/fabrication-rules.json').read_text())
radius=rules['viaDiameterMm']/2
clearance=rules['minimumCopperClearanceMm']
pads=[]
pin_geometry={}
parts=json.loads(Path('reports/revc-board-model.json').read_text())['value']['comps']
for part in parts:
    for pin in part['pins']:
        pad=pin['pad']
        if pad[0]=='POLYGON':
            values=[value*.0254 for value in pad[1] if isinstance(value,(int,float))]
            shape=Polygon(list(zip(values[::2],values[1::2])))
        else:
            width,height=pad[1]*.0254,pad[2]*.0254
            if pad[0]=='OVAL':
                pad_radius=min(width,height)/2
                extent=abs(width-height)/2
                shape=LineString([(-extent,0),(extent,0)] if width>=height else [(0,-extent),(0,extent)]).buffer(pad_radius)
            elif pad[0]=='ELLIPSE':
                shape=scale(Point(0,0).buffer(1),width/2,height/2)
            else:
                shape=box(-width/2,-height/2,width/2,height/2)
            shape=translate(rotate(shape,pin['rotation'],origin=(0,0)),pin['x']*.0254,pin['y']*.0254)
        pads.append(dict(net=pin['net'],layers=[1,2,15,16] if pin['layer']==12 else [pin['layer']],shape=shape,smd=pin['layer'] in [1,2]))
        pin_geometry[part['des']+'.'+pin['n']]=(part,pin,shape)
layers={'TopLayer':1,'BottomLayer':2,'Inner1':15,'Inner2':16}
holes=[Point(*center).buffer(1.1) for center in json.loads(Path('design/board-geometry.json').read_text())['mountingHoles']]
escapes=[]
if arguments.escape_analysis:
    analysis=json.loads(Path(arguments.escape_analysis).read_text())
    references={reference for issue in analysis['issues'] if issue['kind']=='unrouted'
                for reference in [issue['detail']['from'],issue['detail']['to']]}
    for reference in references:
        part,pin,shape=pin_geometry[reference]
        if part['des'] not in ['U1','U2'] or pin['layer'] not in [1,2]:
            continue
        center=(pin['x']*.0254,pin['y']*.0254)
        delta=((pin['x']-part['x'])*.0254,(pin['y']-part['y'])*.0254)
        if abs(delta[0])>abs(delta[1]):
            end=(shape.bounds[2]+.8 if delta[0]>0 else shape.bounds[0]-.8,center[1])
        else:
            end=(center[0],shape.bounds[3]+.8 if delta[1]>0 else shape.bounds[1]-.8)
        escapes.append(dict(net=pin['net'],layer=pin['layer'],shape=LineString([center,end]).buffer(.0762+clearance),pin=reference))
escape_vias={number for number,via in enumerate(copper['vias'])
             if any(escape['net']!=via['net'] and escape['shape'].distance(Point(via['x']*.0254-25,via['y']*.0254-20))<radius
                    for escape in escapes)}
records=[]
for number in sorted({issue['via'] for issue in audit['issues']}|escape_vias):
    via=copper['vias'][number]
    if via['type'] in ['protect','fix','shove_fixed'] or via['padstack']!='via0':
        records.append(dict(via=number,net=via['net'],status='fixed_or_unqualified'))
        continue
    original=Point(via['x']*.0254-25,via['y']*.0254-20)
    wire_obstacles=[]
    incident_layers={}
    for wire in copper['wires']:
        shape=LineString([(horizontal*.0254-25,vertical*.0254-20) for horizontal,vertical in wire['pts']])
        if wire['net']==via['net']:
            if shape.distance(original)<=wire['width']*.0254/2+.006:
                incident_layers[wire['layer']]=max(wire['width'],incident_layers.get(wire['layer'],0))
        else:
            wire_obstacles.append(dict(layer=layers[wire['layer']],shape=shape.buffer(wire['width']*.0254/2)))
    foreign_pads=[pad for pad in pads if pad['net']!=via['net']]
    foreign_vias=[Point(other['x']*.0254-25,other['y']*.0254-20).buffer(radius) for index,other in enumerate(copper['vias']) if index!=number and other['net']!=via['net']]
    all_vias=[(Point(other['x']*.0254-25,other['y']*.0254-20),other['net']) for index,other in enumerate(copper['vias']) if index!=number]
    forbidden=unary_union([item['shape'] for item in wire_obstacles]+[pad['shape'] for pad in foreign_pads]+foreign_vias+holes)
    smd=unary_union([pad['shape'] for pad in pads if pad['smd']])
    escape_obstacles=unary_union([escape['shape'] for escape in escapes if escape['net']!=via['net']])
    chosen=None
    chosen_replacements=None
    for step in range(1,251):
        distance=step*.01
        for angle_index in range(16):
            angle=angle_index*math.pi/8
            proposed=Point(round(original.x+distance*math.cos(angle),4),round(original.y+distance*math.sin(angle),4))
            if abs(proposed.x)>24.38 or abs(proposed.y)>19.38:
                continue
            if proposed.distance(forbidden)<radius+clearance:
                continue
            if proposed.distance(smd)<radius+rules['minimumViaCopperToSmdCopperMm']+.007:
                continue
            if proposed.distance(escape_obstacles)<radius+.015:
                continue
            if any(proposed.distance(other)<(rules['viaDrillMm']+.305 if net==via['net'] else 2*radius+clearance) for other,net in all_vias):
                continue
            legal=True
            for layer,width in incident_layers.items():
                stub=LineString([original,proposed]).buffer(width*.0254/2)
                obstacles=[item['shape'] for item in wire_obstacles if item['layer']==layers[layer]]
                obstacles += [pad['shape'] for pad in foreign_pads if layers[layer] in pad['layers']]
                obstacles += foreign_vias+holes
                if stub.distance(unary_union(obstacles))<clearance:
                    legal=False
                    break
            replacements=[]
            for wire in copper['wires']:
                if wire['net']!=via['net']:
                    continue
                points=[(horizontal*.0254-25,vertical*.0254-20) for horizontal,vertical in wire['pts']]
                if LineString(points).distance(original)>wire['width']*.0254/2+.006:
                    continue
                if wire['type'] in ['protect','fix','shove_fixed'] or min(Point(points[0]).distance(original),Point(points[-1]).distance(original))>.006:
                    replacements=None
                    break
                reverse=Point(points[0]).distance(original)<.006
                ordered=list(reversed(points)) if reverse else points
                start=ordered[-2]
                delta=(proposed.x-start[0],proposed.y-start[1])
                diagonal=min(abs(delta[0]),abs(delta[1]))
                first=(start[0]+math.copysign(diagonal,delta[0]),start[1]+math.copysign(diagonal,delta[1]))
                last=(proposed.x-math.copysign(diagonal,delta[0]),proposed.y-math.copysign(diagonal,delta[1]))
                obstacles=[item['shape'] for item in wire_obstacles if item['layer']==layers[wire['layer']]]
                obstacles += [pad['shape'] for pad in foreign_pads if layers[wire['layer']] in pad['layers']]
                obstacles += foreign_vias+holes
                obstacle=unary_union(obstacles)
                replacement=None
                for middle in [first,last]:
                    tail=[start,middle,(proposed.x,proposed.y)]
                    tail=[point for index,point in enumerate(tail) if index==0 or math.dist(point,tail[index-1])>.00001]
                    if LineString(tail).buffer(wire['width']*.0254/2).distance(obstacle)>=clearance:
                        replacement=ordered[:-2]+tail
                        break
                if replacement is None:
                    replacements=None
                    break
                if reverse:
                    replacement.reverse()
                replacements.append((wire,replacement))
            if replacements or legal:
                chosen=proposed
                chosen_replacements=replacements
                break
        if chosen is not None:
            break
    if chosen is None:
        records.append(dict(via=number,net=via['net'],status='no_legal_shift'))
        continue
    via['x'],via['y']=(chosen.x+25)/.0254,(chosen.y+20)/.0254
    if chosen_replacements:
        for wire,points in chosen_replacements:
            wire['pts']=[((horizontal+25)/.0254,(vertical+20)/.0254) for horizontal,vertical in points]
    else:
        for layer,width in incident_layers.items():
            copper['wires'].append(dict(net=via['net'],layer=layer,width=width,pts=[((original.x+25)/.0254,(original.y+20)/.0254),(via['x'],via['y'])],type=None))
    records.append(dict(via=number,net=via['net'],status='shifted',oldMm=[original.x,original.y],newMm=[chosen.x,chosen.y],layers=list(incident_layers),method='endpoint_reroute' if chosen_replacements else 'connecting_stub'))
network=_pcb(_tree(source)).kids('routes')[0].kids('network_out')[0]
blocks=[]
for net in sorted({item['net'] for items in copper.values() for item in items}):
    blocks.append(f'(net {json.dumps(net)}')
    for wire in copper['wires']:
        if wire['net']==net:
            coordinates=' '.join(f'{round(horizontal*1000)} {round(vertical*1000)}' for horizontal,vertical in wire['pts'])
            locked=f' (type {wire["type"]})' if wire['type'] else ''
            blocks.append(f'(wire (path {wire["layer"]} {round(wire["width"]*1000)} {coordinates}){locked})')
    for via in copper['vias']:
        if via['net']==net:
            locked=f' (type {via["type"]})' if via['type'] else ''
            blocks.append(f'(via {via["padstack"]} {round(via["x"]*1000)} {round(via["y"]*1000)}{locked})')
    blocks.append(')')
result=_splice(source,[(network.s,network.e,'(network_out\n'+'\n'.join(blocks)+'\n)')])
destination=Path(arguments.destination)
destination.parent.mkdir(parents=True,exist_ok=True)
if destination.exists():
    raise SystemExit('Choose a new destination')
destination.write_text(result)
report=dict(source=str(source_path),sourceSha256=hashlib.sha256(source_path.read_bytes()).hexdigest(),repairs=records,sessionSha256=hashlib.sha256(destination.read_bytes()).hexdigest(),nativeImportPerformed=False,fabricationReleased=False)
destination.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
