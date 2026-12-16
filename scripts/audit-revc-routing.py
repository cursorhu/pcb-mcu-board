import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge, unary_union


parser=argparse.ArgumentParser()
parser.add_argument('--state',default='reports/revc-critical-state.json')
parser.add_argument('--layer-policy',choices=['ground-only','mixed'],default='ground-only')
parser.add_argument('--supplemental-receipt',action='append',default=[])
parser.add_argument('--superseded-route', action='append', default=[])
parser.add_argument('--model', default='reports/revc-board-model.json')
parser.add_argument('--out',default='reports/revc-routing-audit.json')
parser.add_argument('--receipt',default='reports/revc-critical-routes-applied.json')
parser.add_argument('--plan',default='design/revc-critical-routes.json')
parser.add_argument('--power-spec',default='design/revc-power-pours.json')
arguments=parser.parse_args()
state_path=Path(arguments.state)
model_path=Path(arguments.model)
receipt_path=Path(arguments.receipt)
state=json.loads(state_path.read_text())['value']
parts={part['des']:part for part in json.loads(model_path.read_text())['value']['comps']}
receipt=json.loads(receipt_path.read_text())['value']
receipt={key:list(receipt[key]) for key in ['made','madeVias']}
superseded = set(arguments.superseded_route)
if superseded - {segment['name'] for segment in receipt['made']}:
    raise SystemExit('Unknown route cannot be superseded')
original_kelvin = [segment for segment in receipt['made'] if segment['name'] == 'buck-vos-kelvin']
receipt['made'] = [segment for segment in receipt['made'] if segment['name'] not in superseded]
replacement_names = set()
supplemental_paths=[Path(path) for path in arguments.supplemental_receipt]
for path in supplemental_paths:
    result=json.loads(path.read_text())
    if not result.get('ok'):
        raise SystemExit(f'Route receipt failed: {path}')
    replacement_names.update(segment['name'] for segment in result['value']['made'])
    for key in receipt:
        receipt[key].extend(result['value'][key])
if superseded - replacement_names:
    raise SystemExit('Each superseded route requires a same-name replacement receipt')
issues=[]
checks={}


def check(name,passed,details):
    checks[name]=dict(passed=bool(passed),details=details)
    if not passed:
        issues.append(name)


def pad_geometry(pin):
    pad=pin['pad']
    if pad[0]=='POLYGON':
        values=[value*.0254 for value in pad[1] if isinstance(value,(int,float))]
        return Polygon(zip(values[::2],values[1::2]))
    width,height=pad[1]*.0254,pad[2]*.0254
    if pad[0]=='OVAL':
        radius=min(width,height)/2
        distance=abs(width-height)/2
        geometry=LineString([(-distance,0),(distance,0)] if width>=height else [(0,-distance),(0,distance)]).buffer(radius)
    elif pad[0]=='ELLIPSE':
        from shapely.affinity import scale
        geometry=scale(Point(0,0).buffer(1),width/2,height/2)
    else:
        geometry=box(-width/2,-height/2,width/2,height/2)
    return translate(rotate(geometry,pin['rotation'],origin=(0,0)),pin['x']*.0254,pin['y']*.0254)


copper=defaultdict(list)
for part in parts.values():
    for pin in part['pins']:
        for layer in [1,2,15,16] if pin['layer']==12 else [pin['layer']]:
            copper[(pin['net'],layer)].append(pad_geometry(pin))
for line in state['lines']:
    geometry=LineString([(line['x1']*.0254,line['y1']*.0254),(line['x2']*.0254,line['y2']*.0254)])
    copper[(line['net'],line['layer'])].append(geometry.buffer(line['width']*.0254/2))
for via in state['vias']:
    for layer in [1,2,15,16]:
        copper[(via['net'],layer)].append(Point(via['x']*.0254,via['y']*.0254).buffer(via['diameter']*.0254/2))
unions={key:unary_union(shapes).buffer(.004) for key,shapes in copper.items()}
missing=[]
for segment in receipt['made']:
    centerline=LineString([[value*.0254 for value in segment[endpoint]] for endpoint in ['start','end']])
    required=centerline.buffer(segment['widthMil']*.0254/2)
    uncovered=required.difference(unions.get((segment['net'],segment['layer']),Polygon()))
    if uncovered.area>.00001:
        missing.append(dict(name=segment['name'],areaMm2=round(uncovered.area,7)))
for via in receipt['madeVias']:
    if not any(actual['net']==via['net'] and math.dist([actual['x'],actual['y']],[via['x'],via['y']])<.15
               and abs(actual['diameter']-via['diameterMil'])<.01 and abs(actual['drill']-via['drillMil'])<.01
               for actual in state['vias']):
        missing.append(dict(via=via['name']))
check('critical_copper_full_width_coverage',not missing,missing)
drc_counts=dict(Counter(violation['errorType'] for violation in state['drc']['violations']))
check('native_drc_zero',not state['drc']['violations'] and not state['drc'].get('failedItems'),drc_counts)
inner=[line for line in state['lines'] if line['layer'] in [15,16]]
forbidden={'GND','USB_DP','USB_DM','HSE_CLK','HSE_SRC','BUCK_SW','BUCK_PG','VDDA_3V3','VREF_3V3','CAN_H','CAN_L','LIN_BUS'}
inner_violations=[line['id'] for line in inner
                  if (line['net']!='GND' if arguments.layer_policy=='ground-only'
                      else (line['net']!='GND' if line['layer']==15 else line['net'] in forbidden))]
check('inner_layer_policy',not inner_violations,dict(policy=arguments.layer_policy,innerTrackCount=len(inner),violations=inner_violations))
order=[layer['layerId'] for layer in sorted(state['stackup']['layers'],key=lambda layer:layer['zIndex']) if layer['kind']=='copper']
check('four_layer_order',order==[1,15,16,2],order)
fills=state['pouredFillCounts']
check('two_filled_ground_planes',all(any(fill['layer']==layer and fill['net']=='GND' and fill['fillCount']>0 for fill in fills) for layer in [15,16]),fills)
power_specifications=json.loads(Path(arguments.power_spec).read_text())['pours']
missing_power=[specification['name'] for specification in power_specifications if not any(
    fill['name'].startswith(specification['name']) and fill['net']==specification['net'] and fill['layer']==specification['layer'] and fill['fillCount']>0
    for fill in fills)]
check('local_power_pours_filled',not missing_power,missing_power)
drill_pad_intersections=[]
via_copper_pad_clearances=[]
fabrication_rules=json.loads(Path('design/fabrication-rules.json').read_text())
via_process_violations=[]
for via in state['vias']:
    hole=Point(via['x']*.0254,via['y']*.0254).buffer(via['drill']*.0254/2)
    via_copper=Point(via['x']*.0254,via['y']*.0254).buffer(via['diameter']*.0254/2)
    annulus=(via['diameter']-via['drill'])*.0254/2
    if via['drill']*.0254<fabrication_rules['viaDrillMm']-.002 or annulus<fabrication_rules['minimumViaAnnularRingMm']-.002:
        via_process_violations.append(dict(via=via['id'],drillMm=via['drill']*.0254,annulusMm=annulus))
    for reference,part in parts.items():
        for pin in part['pins']:
            if pin['layer'] in [1,2]:
                separation=hole.distance(pad_geometry(pin))
                if separation<fabrication_rules['minimumViaHoleToSmdCopperMm']-.004:
                    drill_pad_intersections.append(dict(via=via['id'],pad=reference+'.'+pin['n'],holeToPadMm=round(separation,5)))
                copper_separation=via_copper.distance(pad_geometry(pin))
                if copper_separation<fabrication_rules['minimumViaCopperToSmdCopperMm']-.004:
                    via_copper_pad_clearances.append(dict(via=via['id'],pad=reference+'.'+pin['n'],copperToPadMm=round(copper_separation,5)))
check('no_via_holes_near_smd_pads',not drill_pad_intersections,drill_pad_intersections)
check('via_copper_clear_of_smd_pads',not via_copper_pad_clearances,via_copper_pad_clearances)
check('standard_through_via_dimensions',not via_process_violations,via_process_violations)

kelvin=[segment for segment in receipt['made'] if segment['name']=='buck-vos-kelvin']
check('kelvin_sense_route_present',bool(kelvin),len(kelvin))
capacitor=next(pin for pin in parts['C23']['pins'] if pin['n']=='1')
join=pad_geometry(capacitor).buffer(.25)


def kelvin_centerline(segment):
    return LineString([[value*.0254 for value in segment[endpoint]] for endpoint in ['start','end']])


def kelvin_copper(segments):
    return unary_union([kelvin_centerline(segment).buffer(segment['widthMil']*.0254/2) for segment in segments])


sense=kelvin_copper(kelvin)
if 'buck-vos-kelvin' in superseded:
    topology=linemerge(MultiLineString([kelvin_centerline(segment) for segment in kelvin]))
    source=next(pin for pin in parts['U6']['pins'] if pin['n']=='6')
    source_pad, target_pad = pad_geometry(source), pad_geometry(capacitor)
    endpoints=list(topology.boundary.geoms) if topology.geom_type=='LineString' else []
    check('kelvin_replacement_is_single_bottom_sense_path',
          len(endpoints)==2 and topology.is_simple and
          any(source_pad.covers(first) and target_pad.covers(last)
              for first,last in (endpoints,endpoints[::-1])) and
          all(segment['net']=='+3V3' and segment['layer']==2 and abs(segment['widthMil']-6)<.01 for segment in kelvin),
          dict(source='U6.6', target='C23.1', lengthMm=round(topology.length,4)))
    switch_copper=unions.get(('BUCK_SW',2),Polygon())
    old_gap=kelvin_copper(original_kelvin).distance(switch_copper)
    new_gap=sense.distance(switch_copper)
    check('kelvin_replacement_switch_clearance_preserved',not switch_copper.is_empty and new_gap+.004>=old_gap,
          dict(oldMm=round(old_gap,4),newMm=round(new_gap,4)))
protected_sense=sense.difference(join)
taps=[]
for line in state['lines']:
    if line['net']!='+3V3' or line['layer']!=2:
        continue
    geometry=LineString([(line['x1']*.0254,line['y1']*.0254),(line['x2']*.0254,line['y2']*.0254)]).buffer(line['width']*.0254/2)
    if line['width']<=6.01 and sense.buffer(.004).covers(geometry):
        continue
    if geometry.distance(protected_sense)<.152:
        taps.append(dict(track=line['id']))
for via in state['vias']:
    if via['net']=='+3V3' and Point(via['x']*.0254,via['y']*.0254).buffer(via['diameter']*.0254/2).distance(protected_sense)<.152:
        taps.append(dict(via=via['id']))
check('kelvin_no_load_taps',not taps,taps)
pour_taps=[]
for specification in power_specifications:
    if specification['net']=='+3V3' and specification['layer']==2:
        geometry=box(specification['x0'],specification['y0'],specification['x1'],specification['y1'])
        if geometry.distance(protected_sense)<.152:
            pour_taps.append(specification['name'])
check('kelvin_power_pour_separation',not pour_taps,pour_taps)

net_metrics=defaultdict(lambda:dict(lengthMm=0,tracks=0,vias=0,non45Tracks=0,segmentsBelowPoint2Mm=0))
for line in state['lines']:
    metric=net_metrics[line['net']]
    horizontal=abs(line['x2']-line['x1'])*.0254
    vertical=abs(line['y2']-line['y1'])*.0254
    length=math.hypot(horizontal,vertical)
    metric['lengthMm']+=length
    metric['tracks']+=1
    metric['non45Tracks']+=int(min(horizontal,vertical)>.01 and abs(horizontal-vertical)>.01)
    metric['segmentsBelowPoint2Mm']+=int(length<.2)
for via in state['vias']:
    net_metrics[via['net']]['vias']+=1
for metric in net_metrics.values():
    metric['lengthMm']=round(metric['lengthMm'],4)
sources=[state_path,model_path,receipt_path,*supplemental_paths,Path(arguments.plan),Path(arguments.power_spec),Path('design/fabrication-rules.json')]
report=dict(revision='RevC',programmaticChecksPassed=not issues,checks=checks,issues=issues,
            supersededRoutes=sorted(superseded),
            counts=dict(tracks=len(state['lines']),vias=len(state['vias']),pours=len(fills)),
            nativeDrcCounts=drc_counts,netMetrics=dict(sorted(net_metrics.items())),
            sourceHashes={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in sources},
            fabricationProcess=fabrication_rules,
            humanVisualReview='pending_required_before_fabrication',fabricationReleased=False,
            scope='Native routing, critical copper coverage and Kelvin branch geometry; length matching, coupled routing, impedance and assembly remain separate gates')
Path(arguments.out).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({key:report[key] for key in ['programmaticChecksPassed','counts','nativeDrcCounts','issues']},indent=2))
raise SystemExit(bool(issues))
