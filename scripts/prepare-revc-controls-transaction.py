import argparse
import json
import math
import os
import runpy
import sys
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

from revc_floorplan_geometry import LAYER, MIL

tool_root = Path(os.environ.get('EDA_TOOL_ROOT', '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0, str(tool_root / 'free-router'))
from free_router.critical import read_copper


def read(path):
    return json.loads(path.read_text())


def round_mil(value):
    return round(value * 1000) / 1000


def group(copper):
    layers = {name: layer for layer, name in LAYER.items()}
    lines, vias = defaultdict(Counter), defaultdict(Counter)
    for wire in copper['wires']:
        for start, end in pairwise(wire['pts']):
            if start != end:
                points = sorted(tuple(map(round_mil, point)) for point in (start, end))
                lines[wire['net']][(layers[wire['layer']], round_mil(wire['width']), *points)] += 1
    for via in copper['vias']:
        if via['padstack'] != 'via0':
            raise ValueError('Unexpected via padstack')
        vias[via['net']][(round_mil(via['x']), round_mil(via['y']))] += 1
    return lines, vias


def main():
    parser = argparse.ArgumentParser()
    for key in ('state', 'model', 'placed', 'baseline', 'candidate', 'out', 'audit'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--headers', type=Path)
    args = parser.parse_args()
    old, new = (group(read_copper(path.read_text())) for path in (args.baseline, args.candidate))
    state = read(args.state)['value']
    old_parts, new_parts = ({part['des']: part for part in read(path)['value']['comps']}
                            for path in (args.model, args.placed))
    headers = read(args.headers) if args.headers else None
    removed, moved = ({'J13'}, {'SW1', 'SW2', 'R31', 'R32', 'R33', 'R37', 'R38', 'J11', 'J12'}) if headers else (
        {'SW3', 'R8'}, {'SW1', 'SW2', 'JP1', 'C12', 'R4'})
    if old_parts.keys() - new_parts.keys() != removed or new_parts.keys() - old_parts.keys():
        raise ValueError('Unexpected component inventory change')
    if not headers:
        old_parts['U1']['pins'] = [pin.copy() for pin in old_parts['U1']['pins']]
        next(pin for pin in old_parts['U1']['pins'] if pin['n'] == '69')['net'] = ''
    if any(old_parts[ref] != part for ref, part in new_parts.items() if ref not in moved):
        raise ValueError('Unexpected placement or pin change')
    for ref in moved:
        before = {pin['n']: pin['net'] for pin in old_parts[ref]['pins']}
        if headers and ref in headers['addedPins']:
            after = {pin['n']: pin for pin in new_parts[ref]['pins']}
            offset = headers['retainedPinOffset']
            before = {str(int(number) + offset): net for number, net in before.items()}
            for pin in old_parts[ref]['pins']:
                retained = after[str(int(pin['n']) + offset)]
                if math.dist((pin['x'], pin['y']), (retained['x'], retained['y'])) * MIL > .004:
                    raise ValueError(f'{ref}.{pin["n"]} moved from its original position')
            before.update(headers['addedPins'][ref])
            if new_parts[ref]['fp'] != headers['footprint']:
                raise ValueError(f'Unexpected {ref} footprint')
        if before != {pin['n']: pin['net'] for pin in new_parts[ref]['pins']}:
            raise ValueError(f'{ref} pinout does not match plan')
    board = read(Path('design/board-geometry.json'))
    offset_x, offset_y = board['width'] / (2 * MIL), board['height'] / (2 * MIL)
    session_pos = lambda horizontal, vertical: (round_mil(horizontal + offset_x), round_mil(vertical + offset_y))
    board_pos = lambda point: ((point[0] - offset_x) * MIL, (point[1] - offset_y) * MIL)
    scope = ({'NRST', 'BOOT0', '+3V3', 'GND', 'SPI_CS0_MCU', 'SPI_CS1_MCU', 'UART_TX_MCU'} |
             {net for extra in headers['addedPins'].values() for net in extra.values()}) if headers else {
                 'NRST', 'BOOT0', 'SYS_EN', 'USB_ACTIVE', 'DUT_EN', 'USER_BTN', '+3V3', 'GND'}
    payload = dict(lines=[], vias=[], deleteLines=[], deleteVias=[],
                   poses={ref: new_parts[ref] for ref in sorted(moved)},
                   baselineLines=[[line[key] for key in ('id','net','layer','x1','y1','x2','y2','width')] for line in state['lines']],
                   baselineVias=[[via[key] for key in ('id','net','x','y','diameter','drill')] for via in state['vias']],
                   baselineParts=[[part[key] for key in ('des','id','x','y','rot','layer')] for part in old_parts.values()])
    if headers:
        payload['headers'] = headers
    native_lines, native_vias = defaultdict(dict), defaultdict(dict)
    for line in state['lines']:
        key = (line['layer'], round_mil(line['width']), *sorted((session_pos(line['x1'], line['y1']),
                                                                 session_pos(line['x2'], line['y2']))))
        native_lines[line['net']].setdefault(key, []).append(line['id'])
    for via in state['vias']:
        native_vias[via['net']].setdefault(session_pos(via['x'], via['y']), []).append(via['id'])
    for net in sorted(set().union(*old, *new)):
        if old[0][net] != Counter({key:len(ids) for key,ids in native_lines[net].items()}) or old[1][net] != Counter({key:len(ids) for key,ids in native_vias[net].items()}):
            raise ValueError(f'Native baseline differs from SES: {net}')
        if net not in scope and any(before[net] != after[net] for before, after in zip(old, new)):
            raise ValueError(f'Unexpected copper change: {net}')
        for (layer, width, start, end), count in (new[0][net] - old[0][net]).items():
            if layer == 15 or count != 1:
                raise ValueError(f'Inner1 change or duplicate new track: {net}')
            payload['lines'].append(dict(net=net, layer=layer, width=width,
                                         x1=start[0]-offset_x, y1=start[1]-offset_y,
                                         x2=end[0]-offset_x, y2=end[1]-offset_y))
        for point in (new[1][net] - old[1][net]).elements():
            payload['vias'].append(dict(net=net, x=point[0]-offset_x, y=point[1]-offset_y))
        for (layer, width, start, end), count in (old[0][net] - new[0][net]).items():
            if layer == 15:
                raise ValueError(f'Cannot remove existing Inner1 copper: {net}')
            payload['deleteLines'].extend(native_lines[net][(layer, width, start, end)][:count])
        for point, count in (old[1][net] - new[1][net]).items():
            payload['deleteVias'].extend(native_vias[net][point][:count])
    if new[0]['USER_BTN'] or new[1]['USER_BTN']:
        raise ValueError('USER_BTN copper remains')

    route_path = runpy.run_path(str(Path(__file__).with_name('audit-revc-gpio-paths.py')))['route_path']
    metrics = {}
    for net, source in {'DUT_EN':'U1.59', 'BOOT0':'U1.95', 'NRST':'U1.14',
                        'USB_ACTIVE':'U2.11', 'SYS_EN':'U5.3'}.items():
        metrics[net] = {}
        for label, (lines, vias), parts in [('before', old, old_parts), ('after', new, new_parts)]:
            tracks = [(board_pos(start),board_pos(end),layer,width * MIL / 2)
                      for layer,width,start,end in lines[net].elements()]
            holes = [(board_pos(point),.3048) for point in vias[net].elements()]
            pins = {f'{part["des"]}.{pin["n"]}':pin for part in parts.values() for pin in part['pins'] if pin['net']==net}
            paths = {}
            for destination in pins.keys() - {source}:
                intermediate = [pin for name,pin in pins.items() if name not in (source,destination)]
                path = route_path(tracks, holes, [pins[source],pins[destination],*intermediate])
                if label == 'after' and path is None:
                    raise ValueError(f'Unconnected {net} {source} to {destination}')
                paths[destination] = None if path is None else round(sum(path[0].values()), 3)
            metrics[net][label] = dict(lengthMm=round(sum(math.dist(start,end) for start,end,_,_ in tracks),3),
                                       vias=len(holes), pathsMm=paths)
    if metrics['DUT_EN']['after']['lengthMm'] > 35 or max(metrics['BOOT0']['after']['pathsMm'].values()) > 61:
        raise ValueError(f'Excessive DUT_EN or BOOT0 detour: {metrics}')
    args.audit.write_text(json.dumps(metrics, indent=2) + '\n')
    args.out.write_text(json.dumps(payload) + '\n')


if __name__ == '__main__':
    main()
