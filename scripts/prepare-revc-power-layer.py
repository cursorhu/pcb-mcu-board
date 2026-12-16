import argparse
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path


parser=argparse.ArgumentParser()
parser.add_argument('source')
parser.add_argument('destination')
parser.add_argument('--allow-slow-signals',action='store_true',help=argparse.SUPPRESS)
arguments=parser.parse_args()
tool_root=Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
specification=importlib.util.spec_from_file_location('dsn_prep',tool_root/'easyeda-all-in-one-mcp/pcb-flow/dsn_prep.py')
prep=importlib.util.module_from_spec(specification)
specification.loader.exec_module(prep)
source=Path(arguments.source).read_text()
text=source.replace('(layer Inner2\n      (type power)','(layer Inner2\n      (type signal)')
if text==source:
    raise SystemExit('Expected Inner2 power declaration')
for match in reversed(list(re.finditer(r'\(plane\s+GND\s+\(polygon\s+Inner2\b',text))):
    end=prep.block_end(text,match.start())
    text=text[:match.start()]+text[end+1:]
allowlist_path=Path('design/revc-inner2-routing-allowlist.json')
allowlist=json.loads(allowlist_path.read_text())
allowed_nets=set(allowlist['approvedNets'])
if arguments.allow_slow_signals:
    raise SystemExit('Broad slow-signal routing is disabled; edit the persisted named allowlist')
available_nets={name.strip('"') for name in re.findall(r'\(class\s+(\S+)\s+',text)}
missing_nets=allowed_nets-available_nets
if missing_nets:
    raise SystemExit(f'Allowlist contains nets absent from DSN: {sorted(missing_nets)}')
edits=[]
for match in re.finditer(r'\(class\s+(\S+)\s+',text):
    end=prep.block_end(text,match.start())
    item=text[match.start():end+1]
    if '(use_layer' in item:
        raise SystemExit('Existing layer restrictions require explicit merge')
    layers='TopLayer Inner2 BottomLayer' if match[1].strip('"') in allowed_nets else 'TopLayer BottomLayer'
    revised=re.sub(r'\(circuit\s*',f'(circuit (use_layer {layers}) ',item,count=1)
    if revised==item:
        raise SystemExit('Class has no circuit declaration')
    edits.append((match.start(),end+1,revised))
for start,end,revised in reversed(edits):
    text=text[:start]+revised+text[end:]
if re.search(r'\(plane\s+GND\s+\(polygon\s+Inner2\b',text):
    raise SystemExit('Ground plane declaration remains on power routing layer')
destination=Path(arguments.destination)
destination.parent.mkdir(parents=True,exist_ok=True)
destination.write_text(text)
receipt=dict(source=arguments.source,sourceSha256=hashlib.sha256(source.encode()).hexdigest(),
             destination=arguments.destination,sha256=hashlib.sha256(text.encode()).hexdigest(),
             inner1='continuous GND',inner2='power routing with native GND pour clearance after import',
             inner2AllowedNets=sorted(allowed_nets),allowlistPath=str(allowlist_path),
             allowlistSha256=hashlib.sha256(allowlist_path.read_bytes()).hexdigest(),restrictedClasses=len(edits),
             status='routing_candidate_requires_native_and_return_path_verification')
for match in re.finditer(r'\(class\s+(\S+)\s+',text):
    end=prep.block_end(text,match.start())
    item=text[match.start():end+1]
    use=re.search(r'\(use_layer\s+([^)]*)\)',item)
    if not use:
        raise SystemExit(f'Missing layer restriction for {match[1]}')
    layers=use[1].split()
    should_have_inner2=match[1].strip('"') in allowed_nets
    if ('Inner2' in layers)!=should_have_inner2:
        raise SystemExit(f'Inner2 allowlist mismatch for {match[1]}: {layers}')
receipt['validatedLayerRestrictions']=len(edits)
destination.with_suffix('.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
