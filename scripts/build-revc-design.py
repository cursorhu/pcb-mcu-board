import json
from pathlib import Path


baseline = Path('output/checkpoints/2026-12-11-before-perimeter-redesign/design/board-design.json')
project = json.loads(baseline.read_text())
old = {part['ref']: part for sheet in project['pages'] for part in sheet['components']}
old['U2']['nets'].update({'1':'GND'})
for reference in ['SW1', 'SW2', 'SW3']:
    old[reference]['lcsc'] = 'C139797'
gpio = [net for part in [old['J11'], old['J12'], old['J13']] for net in part['nets'].values() if net and net.startswith('GPIO_')]
if len(gpio) != 54 or len(set(gpio)) != 54:
    raise SystemExit('GPIO inventory mismatch')
core = old['U1']['nets']
pin_numbers = {net: int(number) for number, net in core.items() if net}
ordered = sorted(gpio, key=lambda net: pin_numbers[net])
top = [net for net in ordered if pin_numbers[net] >= 50]
top += [net for net in ordered if net not in top][:28-len(top)]
bottom = [net for net in ordered if net not in top]
if len(top) != 28 or len(bottom) != 26:
    raise SystemExit('Header partition mismatch')
header_nets = {
    'J11': ['GND', '+3V3'] + top,
    'J12': ['GND', '+3V3'] + bottom + ['JNTRST', '+5V_DUT'],
    'J13': ['SPI_SCK', 'SPI_MOSI', 'SPI_MISO', 'SPI_CS0', 'SPI_CS1', 'GND',
            'UART_TX', 'UART_RX', 'UART_RTS', 'UART_CTS', 'I2C_SCL', 'I2C_SDA'],
}
optimized_path=Path('design/revc-header-optimized.json')
if optimized_path.is_file():
    assignments=json.loads(optimized_path.read_text())['mapping']
    if len(assignments)!=54 or {assignment['net'] for assignment in assignments}!=set(gpio):
        raise SystemExit('Optimized GPIO assignment inventory mismatch')
    seen=set()
    for assignment in assignments:
        header=assignment['header']
        index=int(assignment['pin'])-1
        if (header,index) in seen or header not in ['J11','J12'] or not header_nets[header][index].startswith('GPIO_'):
            raise SystemExit('Optimized assignment targets fixed power/debug pin')
        seen.add((header,index))
        header_nets[header][index]=assignment['net']
removed = {'J2', 'J4', 'J6', 'J8', 'J9', 'J10', 'J11', 'J12', 'J13'}
for sheet in project['pages']:
    sheet['components'] = [part for part in sheet['components'] if part['ref'] not in removed]
lin = next(part for part in project['pages'][3]['components'] if part['ref'] == 'J7')
lin.update(lcsc='C2904944', nets={'1':'LIN_BUS', '2':'GND', '3':'LIN_VSUP', '4':'LIN_12V_IN'},
           role='LIN cable and 9-16V input; pin 3 protected VSUP, pin 4 input')
can = next(part for part in project['pages'][3]['components'] if part['ref'] == 'J5')
can.update(lcsc='C2932698', nets={'1':'CAN_H','2':'CAN_L','3':'GND'},role='CAN 2.54mm independent header')
for reference, nets in header_nets.items():
    project['pages'][5]['components'].append(dict(ref=reference,
        lcsc='C19630934' if reference == 'J13' else 'C19630943',
        x={'J11':350,'J12':850,'J13':1350}[reference], y=650, rotation=0,
        nets={str(index+1):net for index, net in enumerate(nets)},
        role='2.54mm GPIO and peripheral expansion ' + reference))
project['pages'][0]['components'].extend([
    dict(ref='R40', lcsc='C4190', x=1090, y=80, rotation=0,
         nets={'1':'+3V3','2':'PWR_LED_A'}, role='PWR LED 2.2k series resistor'),
    dict(ref='D7', lcsc='C2289', x=1270, y=80, rotation=180,
         nets={'1':'PWR_LED_A','2':'GND'}, role='PWR yellow-green 0603 LED'),
])
project['revision'] = 'RevC'
project['pages'][5]['title'] = '2.54mm GPIO / UART / SPI / I2C / DUT POWER'
project['pages'][5]['notes'] = ['J11/J12: 2x15, J13: 2x6; 2.54mm; 54 GPIO; 3.3V logic',
    'J12.30: switched DUT 5V, 100mA maximum; GPIO pins are 3.3V',
    'J13: SPI, UART, I2C; use short ground-referenced cables']
project['pages'][3]['notes'].append('J7.4: 9-16V LIN input; J7.3: protected VSUP; common GND')
project['pages'][0]['notes'].append('D7 PWR: 3.3V present; D1 RUN: firmware heartbeat after initialization')
project['pages'][1]['notes'].append('U2 DCD input tied to GND; RI/CLK left unconnected; EP routed to an external ordinary through via')
Path('design/board-design.json').write_text(json.dumps(project, indent=2) + '\n')
mapping = [dict(header=reference, pin=index+1, net=net) for reference, nets in header_nets.items() for index, net in enumerate(nets)]
Path('design/revc-header-map.json').write_text(json.dumps(dict(pitchMm=2.54, gpioCount=54, pins=mapping), indent=2) + '\n')
print(json.dumps(dict(components=sum(len(page['components']) for page in project['pages']), headerPins=len(mapping), gpio=54)))
