import json
from pathlib import Path


project = json.loads(Path('design/board-design.json').read_text())
netlist = json.loads(Path('output/review/native-netlist.json').read_text())
mcu = next(part for part in netlist['components'].values() if part['props']['Designator'] == 'U1')
unused = [pin for pin in mcu['pinInfoMap'].values() if not pin['net'] and pin['name'].startswith('P')]
if len(unused) != 50:
    raise SystemExit('Expected initial 50 unused GPIO for expansion migration')
core = project['pages'][0]
core_mcu = next(part for part in core['components'] if part['ref'] == 'U1')
added = {}
for pin in unused:
    net = 'GPIO_' + pin['name'].split('-')[0]
    core_mcu['nets'][pin['number']] = net
    added[pin['number']] = net
pins = {int(pin['number']): pin for pin in unused}
left = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 79, 80, 81, 84, 89, 96, 97, 98]
right = [30, 31, 32, 33, 34, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 50, 53, 54]
remaining = sorted(set(pins) - set(left) - set(right))
if len(remaining) != 14 or set(left) & set(right):
    raise SystemExit('Expansion partition mismatch')
groups = {'J11': right, 'J12': left, 'J13': remaining + [65, 66, 67, 68]}
io = project['pages'][4]
io['components'] = [part for part in io['components'] if part['ref'] != 'J11']
io['notes'].append('PC6-PC9 moved to J13; J11-J13 expose all 50 formerly unused GPIO')
page_uuid = json.loads(Path('reports/expansion-page-created.json').read_text())['value']['uuid']
sheet = {'uuid': page_uuid, 'title': 'MCU GPIO EXPANSION / 3.3V', 'notes': [
    'J11-J13: 2x10 2.54mm through-hole headers; 3.3V logic; no 5V connection',
    '50 additional GPIO plus PC6-PC9; PF1 available with HSE bypass; PC14/PC15 available without LSE',
    '+3V3 header pins are powered outputs; total USB and 3.3V rail budgets apply'], 'components': []}
mapping = []
for index, (reference, gpio) in enumerate(groups.items()):
    nets = {'1': 'GND', '2': '+3V3'}
    for header_pin, mcu_pin in enumerate(gpio, 3):
        net = core_mcu['nets'][str(mcu_pin)]
        nets[str(header_pin)] = net
        mapping.append({'header': reference, 'headerPin': header_pin, 'mcuPin': mcu_pin,
                        'port': mcu['pinInfoMap'][str(mcu_pin)]['name'], 'net': net})
    sheet['components'].append({'ref': reference, 'lcsc': 'C193453', 'x': 350 + index * 500,
                                 'y': 650, 'rotation': 0, 'nets': nets, 'role': 'GPIO expansion 2x10 2.54mm 3.3V'})
project['pages'].append(sheet)
project['revision'] = 'RevB'
Path('design/board-design.json').write_text(json.dumps(project, ensure_ascii=False, indent=2) + '\n')
Path('design/gpio-expansion.json').write_text(json.dumps({'addedPins': added, 'mapping': mapping,
      'upgradedHeader': 'J11', 'addedHeaders': ['J12', 'J13'], 'logicVoltage': 3.3}, indent=2) + '\n')
print(json.dumps({'addedGpio': len(added), 'headerGpio': len(mapping), 'headers': len(groups)}))
