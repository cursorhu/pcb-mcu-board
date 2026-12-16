import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
from shapely.geometry import Point
from shapely.strtree import STRtree
from pcb_drill_geometry import component_drill_envelopes
from revc_floorplan_geometry import pad_shape

parser=argparse.ArgumentParser()
parser.add_argument('session')
parser.add_argument('--out',required=True)
parser.add_argument('--model',default='reports/revc-board-model.json')
arguments=parser.parse_args()
tool_root=Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(tool_root/'free-router'))
from free_router.critical import read_copper

model_path=Path(arguments.model)
rules_path=Path('design/fabrication-rules.json')
rules=json.loads(rules_path.read_text())
board_geometry=json.loads(Path('design/board-geometry.json').read_text())
offset_x,offset_y=board_geometry['width']/2,board_geometry['height']/2
pads=[]
parts=json.loads(model_path.read_text())['value']['comps']
component_drills=list(component_drill_envelopes(parts))
for part in parts:
    for pin in part['pins']:
        if pin['layer'] not in [1,2]:
            continue
        shape=pad_shape(pin)
        pads.append((part['des']+'.'+pin['n'],shape))
index=STRtree([shape for name,shape in pads])
copper=read_copper(Path(arguments.session).read_text())
issues=[]
minimum=None
for number,via in enumerate(copper['vias']):
    hole_center=Point(via['x']*.0254-offset_x,via['y']*.0254-offset_y)
    for drill in component_drills:
        separation=hole_center.distance(drill['shape'])-rules['viaDrillMm']/2
        if separation < .3-.004:
            issues.append(dict(check='via_to_component_drill',via=number,net=via['net'],
                               pad=drill['reference'],holeToHoleMm=round(separation,5),
                               conservativeSlotEnvelope=drill['conservative']))
    if via['padstack']!='via0':
        issues.append(dict(via=number,net=via['net'],check='unqualified_padstack',padstack=via['padstack']))
        continue
    center=Point(via['x']*.0254-offset_x,via['y']*.0254-offset_y)
    radius=rules['viaDiameterMm']/2
    nearby=index.query(center.buffer(radius+.3))
    for position in nearby:
        name,shape=pads[position]
        separation=center.distance(shape)
        finding=dict(via=number,net=via['net'],pad=name,copperToPadMm=round(max(0,separation-radius),5),holeToPadMm=round(max(0,separation-rules['viaDrillMm']/2),5))
        if minimum is None or finding['copperToPadMm']<minimum['copperToPadMm']:
            minimum=finding
        if separation<radius+rules['minimumViaCopperToSmdCopperMm']-.004 or separation<rules['viaDrillMm']/2+rules['minimumViaHoleToSmdCopperMm']-.004:
            issues.append(dict(check='via_to_smd_clearance',**finding))
report=dict(passed=not issues,session=arguments.session,viaCount=len(copper['vias']),issues=issues,minimumClearance=minimum,
            drillMapping='via0 requires 24mil copper / 12mil drill; actual native imported dimensions remain mandatory',
            sourceHashes={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in [Path(arguments.session),model_path,rules_path,Path(__file__),Path(__file__).with_name('pcb_drill_geometry.py'),Path(__file__).with_name('revc_floorplan_geometry.py')]})
Path(arguments.out).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
raise SystemExit(bool(issues))
