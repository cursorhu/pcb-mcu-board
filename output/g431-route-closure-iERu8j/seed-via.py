import os
import sys
from pathlib import Path

source, dest, net, horizontal, vertical = sys.argv[1:]
tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0, str(tool_root / 'free-router'))
from free_router.critical import _pcb, _splice, _tree

source = Path(source).read_text()
entries = _pcb(_tree(source)).kids('routes')[0].kids('network_out')[0].kids('net')
entry = next(item for item in entries if source[item.s:item.e].split()[1].strip('"') == net)
center = (round((float(horizontal) + 24) / .0254 * 1000), round((float(vertical) + 19.5) / .0254 * 1000))
Path(dest).write_text(_splice(source, [(entry.e - 1, entry.e - 1, f'  (via via0 {center[0]} {center[1]} (type protect))\n      ')]))
