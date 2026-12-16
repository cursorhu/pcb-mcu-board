import json
import os
import sys
from pathlib import Path

root=Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(root/'free-router'))
from free_router.critical import _pcb, _splice, _tree, read_copper

base,other,destination,*nets=sys.argv[1:]
source=Path(base).read_text()
before=read_copper(source)
after=read_copper(Path(other).read_text())
copper={kind:[item for item in before[kind] if item['net'] not in nets]+[item for item in after[kind] if item['net'] in nets] for kind in before}
network=_pcb(_tree(source)).kids('routes')[0].kids('network_out')[0]
entries=['(network_out']
for net in sorted({item['net'] for objects in copper.values() for item in objects}):
    entries.append(f'  (net {json.dumps(net)}')
    for wire in copper['wires']:
        if wire['net']!=net:
            continue
        points=' '.join(f'{round(x*1000)} {round(y*1000)}' for x,y in wire['pts'])
        entries.append(f'    (wire (path {wire["layer"]} {round(wire["width"]*1000)} {points}) (type protect))')
    for via in copper['vias']:
        if via['net']==net:
            entries.append(f'    (via {via["padstack"]} {round(via["x"]*1000)} {round(via["y"]*1000)} (type protect))')
    entries.append('  )')
entries.append(')')
Path(destination).write_text(_splice(source,[(network.s,network.e,'\n'.join(entries))]))
