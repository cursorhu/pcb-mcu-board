import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('dsn')
parser.add_argument('session')
parser.add_argument('destination')
parser.add_argument('--drop-normal-net', action='append', default=[])
parser.add_argument('--release-signals', action='store_true')
parser.add_argument('--release-net', action='append', default=[])
parser.add_argument('--native-rules-state',default='reports/revc-completion-fanout-state.json')
parser.add_argument('--mechanical-guards',action='store_true')
parser.add_argument('--restore-native-seed')
parser.add_argument('--replace-net',action='append',default=[])
arguments = parser.parse_args()
if arguments.replace_net and not arguments.restore_native_seed:
    parser.error('--replace-net requires --restore-native-seed')
tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0, str(tool_root / 'free-router'))
from free_router.critical import _pcb, _splice, _tree, inject_wiring, read_copper
import re

source = Path(arguments.dsn).read_text()
board_geometry=json.loads(Path('design/board-geometry.json').read_text())
offset_x,offset_y=board_geometry['width']/2/.0254,board_geometry['height']/2/.0254
board = _pcb(_tree(source))
source = _splice(source, [(item.s, item.e, '') for item in board.kids('wiring')])
native_rules=json.loads(Path(arguments.native_rules_state).read_text())['value']
track_rules=native_rules['rules']['config']['Physics']['Track']
net_track_rules={item['name']:item.get('Track') for item in native_rules['netRules'] if item['type']=='net'}
minimum_widths={}
for net,name in net_track_rules.items():
    if name and name!='default':
        minimum_widths[net]=max(item['minValue'] for item in track_rules[name]['form']['data'].values())/.0254
network=_pcb(_tree(source)).kids('network')[0]
edits=[]
for item in network.kids('class'):
    block=source[item.s:item.e]
    name=re.match(r'\(class\s+("[^"]+"|[^\s)]+)',block)[1].strip('"')
    if name not in minimum_widths:
        continue
    value=max(float(re.search(r'\(width\s+([^\s)]+)',block)[1]),minimum_widths[name])
    block=re.sub(r'\(width\s+[^\s)]+\)',f'(width {value:.6f})',block)
    edits.append((item.s,item.e,block))
source=_splice(source,edits)
mechanical_guards=[]
if arguments.mechanical_guards:
    native_path=Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
    footprints={}
    document={}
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
        elif document.get('docType')=='FOOTPRINT' and data.get('layerId')==12:
            for contour in data['path']:
                if contour[0]=='CIRCLE':
                    footprints.setdefault(document['uuid'],[]).append(contour[1:])
    for part in json.loads(Path('reports/revc-board-model.json').read_text())['value']['comps']:
        for index,(horizontal,vertical,radius) in enumerate(footprints.get(part['fp'],[])):
            if part['layer']==2:
                vertical=-vertical
            angle=math.radians(part['rot'])
            center=(part['x']+horizontal*math.cos(angle)-vertical*math.sin(angle)+offset_x,
                    part['y']+horizontal*math.sin(angle)+vertical*math.cos(angle)+offset_y)
            diameter=2*(radius+(.3-.1524+.01)/.0254)
            mechanical_guards.append(f'(keepout MECH_{part["des"]}_{index} (circle signal {diameter:.5f} {center[0]:.5f} {center[1]:.5f}))')
    structure=_pcb(_tree(source)).kids('structure')[0]
    source=_splice(source,[(structure.e-1,structure.e-1,'\n'+'\n'.join(mechanical_guards)+'\n')])
copper = read_copper(Path(arguments.session).read_text())
protected_nets = {'GND', '+3V3', '+5V_SYS', '+5V_DUT', 'VBUS_USB', 'USB_3V3',
                  'VDDA_3V3', 'VREF_3V3', 'LIN_VSUP', 'LIN_12V_IN', 'USB_DP', 'USB_DM',
                  'HSE_CLK', 'HSE_SRC', 'BUCK_SW', 'BUCK_PG', 'CAN_H', 'CAN_L', 'CAN_RX', 'LIN_BUS'}
if set(arguments.release_net) & protected_nets:
    parser.error('--release-net cannot release critical copper')
groups = {'protect': {'wires': [], 'vias': []}, 'normal': {'wires': [], 'vias': []}}
dropped = []
for kind, items in copper.items():
    for item in items:
        if item['net'] in arguments.replace_net:
            continue
        fixed = item['type'] in ['protect', 'fix', 'shove_fixed']
        if item['net'] in arguments.drop_normal_net and not fixed:
            dropped.append(dict(kind=kind, **item))
            continue
        if (arguments.release_signals and item['net'] not in protected_nets) or item['net'] in arguments.release_net:
            fixed = False
        if kind=='wires' and item['net'] in minimum_widths:
            item['width']=max(item['width'],minimum_widths[item['net']])
        groups['protect' if fixed else 'normal'][kind].append(item)
restored_seed=None
if arguments.restore_native_seed:
    seed_path=Path(arguments.restore_native_seed)
    seed_result=json.loads(seed_path.read_text())
    if not seed_result.get('ok'):
        raise SystemExit('Native seed snapshot invocation failed')
    seed=seed_result['value']
    if seed.get('arcs'):
        raise SystemExit('Native seed contains arcs requiring explicit conversion')
    layer_names={1:'TopLayer',2:'BottomLayer',15:'Inner1',16:'Inner2'}
    for line in seed['lines']:
        if arguments.replace_net and line['net'] not in arguments.replace_net:
            continue
        groups['protect']['wires'].append(dict(net=line['net'],layer=layer_names[line['layer']],width=line['width'],
            pts=[(line['x1']+offset_x,line['y1']+offset_y),(line['x2']+offset_x,line['y2']+offset_y)]))
    for via in seed['vias']:
        if arguments.replace_net and via['net'] not in arguments.replace_net:
            continue
        if abs(via['diameter']-24)>.01 or abs(via['drill']-12)>.01:
            raise SystemExit('Native seed uses unqualified via dimensions')
        for group in groups.values():
            group['vias']=[item for item in group['vias'] if item['net']!=via['net'] or math.dist(
                (item['x'],item['y']),(via['x']+offset_x,via['y']+offset_y))>=.6048/.0254]
        groups['protect']['vias'].append(dict(net=via['net'],padstack='via0',x=via['x']+offset_x,y=via['y']+offset_y))
    restored_seed=dict(path=str(seed_path),sha256=hashlib.sha256(seed_path.read_bytes()).hexdigest(),
                       lines=len(seed['lines']),vias=len(seed['vias']))
for state, group in groups.items():
    source = inject_wiring(source, group, state)
destination = Path(arguments.destination)
destination.parent.mkdir(parents=True, exist_ok=True)
if destination.exists():
    raise SystemExit('Choose a new destination')
destination.write_text(source)
report = dict(options=vars(arguments), counts={state: {kind: len(items) for kind, items in group.items()}
                                             for state, group in groups.items()}, dropped=dropped,
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                            for path in [Path(arguments.dsn), Path(arguments.session), Path(__file__), Path(arguments.native_rules_state)]},
              enforcedNativeMinimumWidthsMil=minimum_widths,
              mechanicalGuards=len(mechanical_guards),
              restoredNativeSeed=restored_seed,
              sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
              nativeImportPerformed=False, fabricationReleased=False)
destination.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({key: value for key, value in report.items() if key != 'dropped'}, indent=2))
