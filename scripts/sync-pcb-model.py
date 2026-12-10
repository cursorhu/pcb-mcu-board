import json
import math
from pathlib import Path


inventory = json.loads(Path('reports/pcb-pad-audit.json').read_text())
if not inventory.get('ok'):
    raise SystemExit('Native component inventory failed')
model_path = Path('output/pcb-work/work/board.json')
model = json.loads(model_path.read_text())
previous = {component['des']: component for component in model['comps']}
placement = {}
components = []
for part in inventory['value']['parts']:
    reference = part['ref']
    old = previous[reference]
    angle = math.radians(part['rotation'] - old['rot'])
    corners = [(old['bbox'][horizontal], old['bbox'][vertical])
               for horizontal in ['minX', 'maxX'] for vertical in ['minY', 'maxY']]
    transformed = [(part['x'] + (horizontal - old['x']) * math.cos(angle) - (vertical - old['y']) * math.sin(angle),
                    part['y'] + (horizontal - old['x']) * math.sin(angle) + (vertical - old['y']) * math.cos(angle))
                   for horizontal, vertical in corners]
    bbox = dict(minX=min(point[0] for point in transformed), maxX=max(point[0] for point in transformed),
                minY=min(point[1] for point in transformed), maxY=max(point[1] for point in transformed))
    components.append({**old, 'x': part['x'], 'y': part['y'], 'rot': part['rotation'], 'bbox': bbox,
                       'pins': [dict(n=pin['number'], net=pin['net'], x=pin['x'], y=pin['y']) for pin in part['pins']]})
    placement[reference] = dict(id=part['id'], x=part['x'], y=part['y'], rot=part['rotation'])
model_path.write_text(json.dumps({**model, 'comps': components}, indent=2) + '\n')
Path('design/placement.json').write_text(json.dumps(dict(unit='mil', place=placement), indent=2) + '\n')
floorplan_path = Path('output/pcb-work/floorplan.json')
floorplan = json.loads(floorplan_path.read_text())
floorplan['fixed'] = placement
floorplan_path.write_text(json.dumps(floorplan, indent=2) + '\n')
print(json.dumps(dict(components=len(components), pads=sum(len(component['pins']) for component in components))))
