import argparse
import csv
import hashlib
import json
import math
import runpy
from collections import Counter, defaultdict
from pathlib import Path

from revc_floorplan_geometry import MIL, LineString
from shapely.ops import unary_union

route_path = runpy.run_path(str(Path(__file__).with_name('audit-revc-gpio-paths.py')))['route_path']


def read(path):
    return json.loads(path.read_text())


def native(directory, name):
    result = read(directory / f'final-native-{name}.json')
    if not result.get('ok'):
        raise ValueError(f'Native query failed: {name}')
    return result['value']


def paths(state, model):
    pins, tracks, vias = defaultdict(dict), defaultdict(list), defaultdict(list)
    for part in model.values():
        for pad in part['pins']:
            pins[pad['net']][f'{part["des"]}.{pad["n"]}'] = pad
    for line in state['lines']:
        tracks[line['net']].append(((line['x1'] * MIL, line['y1'] * MIL), (line['x2'] * MIL, line['y2'] * MIL),
                                    line['layer'], line['width'] * MIL / 2))
    for via in state['vias']:
        vias[via['net']].append(((via['x'] * MIL, via['y'] * MIL), via['diameter'] * MIL / 2))

    def measure(net, start, end):
        endpoints = pins[net]
        result = route_path(tracks[net], vias[net], [endpoints[start], endpoints[end], *(
            pad for name, pad in endpoints.items() if name not in (start, end))])
        if result is None:
            raise ValueError(f'Missing path: {net} {start} → {end}')
        layers, transitions = result
        return dict(start=start, end=end, mm=round(sum(layers.values()), 3),
                    layersMm={layer: round(span, 3) for layer, span in layers.items()}, vias=transitions)

    grouped = {}
    for test in ('SPI_SCK', 'SPI_MOSI', 'SPI_MISO', 'SPI_CS0', 'SPI_CS1', 'UART_TX', 'UART_RX', 'UART_RTS', 'UART_CTS', 'I2C_SCL', 'I2C_SDA'):
        destination, = (name for name in pins[test] if name.split('.')[0] in {'J11', 'J12', 'J13'})
        if test.startswith('I2C_'):
            source, = (name for name in pins[test] if name.startswith('U1.'))
            pull_up, = (name for name in pins[test] if name.startswith('R'))
            grouped[test] = dict(main=measure(test, source, destination), pullUp=measure(test, source, pull_up))
        else:
            before_resistor = f'{test}_MCU'
            mcu, = (name for name in pins[before_resistor] if name.startswith('U1.'))
            near, = (name for name in pins[before_resistor] if name.startswith('R'))
            far = near.split('.')[0] + '.2'
            first, second = measure(before_resistor, mcu, near), measure(test, far, destination)
            grouped[test] = dict(source=first, connector=second, totalMm=round(first['mm']+second['mm'], 3))
    for name, net, start, end in (('BOOT', 'BOOT0', 'U1.95', 'SW2.3'), ('RESET', 'NRST', 'U1.14', 'SW1.1'),
                                  ('SWD_RESET', 'NRST', 'U1.14', 'J1.10'), ('DUT_EN', 'DUT_EN', 'U1.59', 'U7.3'),
                                  ('USB_RUN_ACTIVE', 'USB_ACTIVE', 'U2.11', 'JP1.1'), ('USB_RUN_ENABLE', 'SYS_EN', 'U5.3', 'JP1.2')):
        grouped[name] = measure(net, start, end)
    if model['J1']['layer'] == 1:
        for net, mcu, header in (('SWDIO_TMS', '76', '2'), ('SWCLK_TCK', '77', '4'),
                                 ('SWO_JTDO', '90', '6'), ('JTDI', '78', '8')):
            grouped[net] = measure(net, f'U1.{mcu}', f'J1.{header}')
    return grouped


def main():
    parser = argparse.ArgumentParser()
    for key in ('before', 'after', 'specification', 'report', 'pinout'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--balanced', action='store_true')
    parser.add_argument('--front-service', action='store_true')
    parser.add_argument('--module-alignment', action='store_true')
    parser.add_argument('--substitution', type=Path)
    args = parser.parse_args()
    if args.front_service and not args.balanced:
        parser.error('--front-service requires --balanced')
    if args.module_alignment and not args.front_service:
        parser.error('--module-alignment requires --front-service')
    spec = read(args.specification)
    old_state, current_state = (native(directory, 'state') for directory in (args.before, args.after))
    old_parts, current_parts = ({part['des']: part for part in native(directory, 'model')['comps']}
                                for directory in (args.before, args.after))
    if args.substitution:
        reference = read(args.substitution)['reference']
        for inventory in (old_parts, current_parts):
            inventory[reference].pop('id')
    before, after = paths(old_state, old_parts), paths(current_state, current_parts)
    gpio_before, gpio_after = (read(directory / 'final-native-paths.json') for directory in (args.before, args.after))
    erc, connectivity = (native(args.after, kind) for kind in ('erc', 'connectivity'))
    returns = read(args.after / 'final-native-return.json')
    plane = returns['inner1GroundPlane']
    all_pins = []
    for ref, extra in spec['addedPins'].items():
        pins = {pin['n']: pin for pin in current_parts[ref]['pins']}
        if len(pins) != 38 or any(pins[number]['net'] != net for number, net in extra.items()):
            raise ValueError(f'Unexpected extension pinout: {ref}')
        previous = {str(int(pin['n'])+spec['retainedPinOffset']): pin for pin in old_parts[ref]['pins']}
        for number, pin in sorted(pins.items(), key=lambda item: int(item[0])):
            old = previous.get(number)
            if old and (old['net'] != pin['net'] or math.dist((old['x'],old['y']), (pin['x'],pin['y']))*MIL > .004):
                raise ValueError(f'{ref}.{number} changed physical GPIO placement')
            all_pins.append([ref, number, pin['net'], old['n'] if old else '', round(pin['x']*MIL, 3), round(pin['y']*MIL, 3)])
    changed_nets = set().union(*(extra.values() for extra in spec['addedPins'].values()),
                                {'BOOT0','NRST','+3V3','SPI_CS0_MCU','SPI_CS1_MCU','UART_TX_MCU'})
    changed_parts = {'J11','J12','J13','SW1','SW2','R31','R32','R33','R37','R38'}
    components, pads = 97, 460
    if args.balanced:
        changed_nets.update({'SPI_CS1', 'SPI_CS1_MCU', 'UART_CTS', 'UART_CTS_MCU', 'USB_ACTIVE', 'SYS_EN',
                             'CAN_TX', 'CAN_RX', 'LIN_TX', 'LIN_RX'})
        changed_parts.update({'JP1','R36','J14','J15'})
        components, pads = 99, 466
    if args.front_service:
        changed_parts.add('J1')
        changed_nets.update({'JTDI','SWO_JTDO','SWCLK_TCK','SWDIO_TMS','GND'})
    if args.module_alignment:
        changed_parts.update({'C8', 'C9', 'C13', 'R29'})
        changed_nets.update({'VDDA_3V3', 'VREF_3V3', 'VBUS_USB', 'SPI_MOSI', 'SPI_MOSI_MCU'})

    def protected_geometry(state):
        groups = defaultdict(list)
        for line in state['lines']:
            if line['net'] not in changed_nets:
                key = line['net'], line['layer'], round(line['width'], 3)
                groups[key].append(LineString([(line[f'x{index}']*MIL, line[f'y{index}']*MIL) for index in (1,2)]))
        return {key: unary_union(lines).buffer(.004) for key, lines in groups.items()}

    protected_bare = protected_geometry(current_state)
    copper_preserved = not any(
        (line['net'], line['layer'], round(line['width'], 3)) not in protected_bare or
        not protected_bare[line['net'],line['layer'],round(line['width'],3)].covers(
            LineString([(line[f'x{index}']*MIL,line[f'y{index}']*MIL) for index in (1,2)]))
        for line in old_state['lines'] if line['net'] not in changed_nets)
    via_key = lambda via: (via['net'], round(via['x']*MIL,3), round(via['y']*MIL,3), via['diameter'], via['drill'])
    copper_preserved = copper_preserved and (
        Counter(via_key(via) for via in current_state['vias'] if via['net'] not in changed_nets) ==
        Counter(via_key(via) for via in old_state['vias'] if via['net'] not in changed_nets))
    usb, boot, reset = (current_parts[ref] for ref in ('J3','SW2','SW1'))
    boot_fit = abs(boot['x']-usb['x'])*MIL < .01 and abs(reset['x']-usb['x'])*MIL < .21 and boot['y'] > usb['y'] > reset['y']
    checks = dict(
        nativeErc=erc['passed'] and not erc['violations'],
        nativeDrc=current_state['drc']['state'] == 'passed' and not current_state['drc']['totalCount'] and not current_state['drc']['failedItems'],
        nativeRatlines=connectivity['ratlineState'] == 'active' and not connectivity['ratlines'],
        padInventory=len(connectivity['pins']) == pads and len(current_parts) == components,
        unrelatedParts={ref: part for ref,part in old_parts.items() if ref not in changed_parts} ==
                       {ref: part for ref,part in current_parts.items() if ref not in changed_parts},
        protectedCopper=copper_preserved,
        noNewGpioVias=all(entry['totalVias'] == gpio_before['paths'][net]['totalVias'] for net,entry in gpio_after['paths'].items()),
        gpioPaths=len(gpio_after['paths']) == 54 and not gpio_after['unconnected'] and
                 all(abs(entry['pathMm']-gpio_before['paths'][net]['pathMm']) < .25 for net,entry in gpio_after['paths'].items()),
        stackupAndPours=old_state['stackup'] == current_state['stackup'] and old_state['pours'] == current_state['pours'],
        groundPlane=plane['mainRegionShare'] >= .999 and plane['onlyGroundPours'] and not plane['nonGroundTrackCount'],
        usbReturn=returns['usbMainCorridorHasReference'] and returns['returnDistancePass'],
        fabricationGeometry=all(read(args.after / path)['passed'] for path in ('final-native-geometry.json','final-native-vias.json','final-buck-audit.json')),
        buttonPlacement=(boot_fit and after['BOOT']['mm'] < 60) if args.balanced else after['BOOT']['mm'] < before['BOOT']['mm'],
        chipSelectSourceShortened=all(after[net]['source']['mm'] < before[net]['source']['mm'] for net in ('SPI_CS0','SPI_CS1')),
    )
    if args.front_service:
        checks['frontService'] = (current_parts['J1']['layer'] == 1 and
                                  abs((boot['y'] - usb['y']) - (usb['y'] - reset['y'])) * MIL < 1 and
                                  after['RESET']['mm'] < 55 and after['SWD_RESET']['mm'] < 40)
        checks['keyedSocketPitch'] = all(
            all(abs(math.dist((first['x'], first['y']), (second['x'], second['y'])) * MIL - 2.5) < .005
                for first, second in zip(pins, pins[1:]))
            for pins in (sorted(current_parts[ref]['pins'], key=lambda pin: int(pin['n'])) for ref in ('J5', 'J7')))
    board = Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
    result = dict(nativeChecksPassed=all(checks.values()), checks=checks, sourceBoardSha256=hashlib.sha256(board.read_bytes()).hexdigest(),
                  routesBefore=before, routesAfter=after, gpioPaths=gpio_after['paths'], inner1GroundPlane=plane,
                  vias=len(current_state['vias']), scope='Native CAD and copper geometry; first-article electrical validation not performed.')
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    with args.pinout.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['Header', 'Pin', 'Net', 'Old 2x15 pin at same location', 'X (mm, top view)', 'Y (mm, top view)'])
        writer.writerows(all_pins)
    print(json.dumps(checks))
    return not result['nativeChecksPassed']


if __name__ == '__main__':
    raise SystemExit(main())
