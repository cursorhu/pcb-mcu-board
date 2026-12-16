import json
import math
from pathlib import Path


inventory = json.loads(Path('reports/pcb-pad-audit.json').read_text())
if not inventory.get('ok'):
    raise SystemExit('Native component inventory failed')
model_path = Path('output/pcb-work/work/board.json')
native = json.loads(Path('reports/revc-board-model.json').read_text())
if not native.get('ok'):
    raise SystemExit('Native footprint geometry invocation failed')
geometries = {component['des']: component for component in native['value']['comps']}
placement = {}
components = []
for part in inventory['value']['parts']:
    reference = part['ref']
    source = geometries[reference]
    if source['id'] != part['id'] or abs(source['x']-part['x'])>.01 or abs(source['y']-part['y'])>.01:
        raise SystemExit(f'Native inventory and geometry differ: {reference}')
    angle = math.radians(part['rotation'])
    envelopes = [source['geometry']['bodyBBox']] + [pad['bbox'] for pad in source['geometry']['pads']]
    local = {key:operation(envelope[key] for envelope in envelopes) for key,operation in [('minX',min),('minY',min),('maxX',max),('maxY',max)]}
    corners = [(local[horizontal], local[vertical]*(-1 if part['layer']==2 else 1))
               for horizontal in ['minX', 'maxX'] for vertical in ['minY', 'maxY']]
    transformed = [(part['x'] + horizontal * math.cos(angle) - vertical * math.sin(angle),
                    part['y'] + horizontal * math.sin(angle) + vertical * math.cos(angle))
                   for horizontal, vertical in corners]
    bbox = dict(minX=min(point[0] for point in transformed), maxX=max(point[0] for point in transformed),
                minY=min(point[1] for point in transformed), maxY=max(point[1] for point in transformed))
    components.append({'id':part['id'],'des':reference,'fp':source['fp'],'layer':part['layer'], 'x': part['x'], 'y': part['y'], 'rot': part['rotation'], 'bbox': bbox,
                       'pins': [dict(n=pin['number'], net=pin['net'], x=pin['x'], y=pin['y'],pad=pin['pad'],rotation=pin['rotation'],layer=pin['layer']) for pin in part['pins']]})
    placement[reference] = dict(id=part['id'], x=part['x'], y=part['y'], rot=part['rotation'],layer=part['layer'])
model_path.write_text(json.dumps({'comps': components}, indent=2) + '\n')
Path('design/placement.json').write_text(json.dumps(dict(unit='mil', place=placement), indent=2) + '\n')
floorplan_path = Path('output/pcb-work/floorplan.json')
floorplan = json.loads(floorplan_path.read_text())
floorplan['fixed'] = placement
geometry=json.loads(Path('design/board-geometry.json').read_text())
floorplan['board_half_x']=geometry['width']/2/.0254
floorplan['board_half_y']=geometry['height']/2/.0254
floorplan['optimize']={'lock':sorted(placement),'free':[]}
floorplan['pours']=[dict(net='GND',layers=[15,16],x0=-(geometry['width']/2-.4)/.0254,
                       x1=(geometry['width']/2-.4)/.0254,y0=-(geometry['height']/2-.4)/.0254,y1=(geometry['height']/2-.4)/.0254)]
floorplan['net_rules']['USB_DP']={'width':5.5,'clearance':6}
floorplan['net_rules']['USB_DM']={'width':5.5,'clearance':6}
floorplan_path.write_text(json.dumps(floorplan, indent=2) + '\n')
print(json.dumps(dict(components=len(components), pads=sum(len(component['pins']) for component in components))))
