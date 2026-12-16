import argparse
import json
import math
from collections import Counter
from pathlib import Path


parser = argparse.ArgumentParser(description='Check the protection schematic netlist and synchronize the generated design model')
parser.add_argument('native', type=Path)
parser.add_argument('receipt', type=Path)
parser.add_argument('--update', action='store_true')
args = parser.parse_args()


def load(path):
    return json.loads(path.read_text())


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')


path = Path('design/board-design.json')
design = load(path)
circuit = load(Path('design/revc-protection-circuit.json'))
receipt = load(args.receipt)
native = load(args.native)
if not native['ok'] or not native['value']['passed'] or native['value']['violations']:
    raise SystemExit('Native ERC is not clean')
if not receipt['ok']:
    raise SystemExit('Native protection schematic receipt missing')
page_id = receipt['value']['pageId']
design['pages'] = [page for page in design['pages'] if page['uuid'] != page_id]
base = {part['ref']: part for page in design['pages'] for part in page['components']}
base['J3']['nets'].update(A4B9='VBUS_RAW', B4A9='VBUS_RAW')
base['D3']['nets']['2'] = 'LIN_FUSED'
for ref in ('R9', 'R10'):
    base[ref]['lcsc'] = circuit['rdReplacement']
    base[ref]['role'] = f'{ref} high-power 5.1k Type-C Rd'
parts = [dict(ref=ref, lcsc=supplier, x=x, y=y, rotation=0, nets=nets, role='Power entry protection')
         for ref, supplier, x, y, nets in circuit['devices']]
design['pages'].append(dict(uuid=page_id, title=circuit['title'], components=parts,
                            notes=[note[2] for note in circuit['notes']]))
expected = {part['ref']: part for page in design['pages'] for part in page['components']}
netlist = native['value']['netlist']
actual = {part['props']['Designator']: part for part in netlist['components'].values()}
if actual.keys() != expected.keys() or len(actual) != len(netlist['components']):
    raise SystemExit(f'Inventory mismatch: {expected.keys() ^ actual.keys()}')
for ref, part in expected.items():
    actual_pins = {number: pin['net'] or None for number, pin in actual[ref]['pinInfoMap'].items()}
    expected_pins = {number: part['nets'].get(number) for number in actual_pins.keys() | part['nets'].keys()}
    if ref[0] in 'RCL' and len(actual_pins) == 2:
        matched = Counter(actual_pins.values()) == Counter(expected_pins.values())
    else:
        matched = all(actual_pins.get(number) == net for number, net in expected_pins.items())
    if not matched or actual[ref]['props'].get('Supplier Part') != part['lcsc']:
        raise SystemExit(f'Pin map or exact part differs for {ref}: {actual_pins}, expected {part["nets"]}')
    if ref in {'R9', 'R10'} or ref not in base:
        part['nets'] = actual_pins

if args.update:
    write(path, design)
    write(Path('output/review/native-netlist.json'), netlist)
print(json.dumps(dict(ERC='pass', components=len(actual), protectionPage=page_id, updated=args.update)))
