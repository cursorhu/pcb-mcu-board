import argparse
import importlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from revc_floorplan_geometry import MIL, component_drill_envelopes, envelope, side
from shapely.geometry import Point, box


def require(result, message):
    if not result:
        raise SystemExit(message)


parser = argparse.ArgumentParser()
for name in ('state', 'model', 'layout', 'placed', 'candidate', 'destination'):
    parser.add_argument(name, type=Path)
parser.add_argument('--front-service', action='store_true')
args = parser.parse_args()
prep = importlib.import_module('prepare-revc-controls-transaction')
metrics = importlib.import_module('verify-revc-headers')
board = prep.read(Path('design/board-geometry.json'))
offset_x, offset_y = board['width']/2/MIL, board['height']/2/MIL
state, model, layout, plan = [prep.read(file)['value'] for file in (args.state, args.model, args.layout, args.placed)]
baseline, placed = ({part['des']:part for part in data['comps']} for data in (model, plan))
move_set = {'SW2', 'JP1', 'R32', 'R36'}
scope = {'BOOT0', '+3V3', 'USB_ACTIVE', 'SYS_EN', 'SPI_CS1', 'SPI_CS1_MCU', 'UART_CTS', 'UART_CTS_MCU'}
if args.front_service:
    move_set = {'J1', 'SW1', 'JP1', 'R32'}
    scope = {'GND', '+3V3', 'BOOT0', 'NRST', 'USB_ACTIVE', 'SYS_EN', 'SPI_CS1', 'SPI_CS1_MCU',
             'UART_CTS_MCU', 'UART_TX', 'JTDI', 'SWO_JTDO', 'SWCLK_TCK', 'SWDIO_TMS'}
require(baseline.keys() == placed.keys() and all(baseline[ref] == part for ref, part in placed.items() if ref not in move_set),
        'Unexpected placement change')
outline = box(-board['width']/2+.15, -board['height']/2+.15, board['width']/2-.15, board['height']/2-.15)
mounts = [Point(*point).buffer(board['mountingKeepoutDiameter']/2) for point in board['mountingHoles']]
for ref in move_set:
    part = placed[ref]
    body = envelope(part)
    require(outline.covers(body) and not any(body.intersects(hole) for hole in mounts), f'{ref} overlaps a mechanical keepout')
    require(all(body.distance(envelope(other)) >= .2 for name, other in placed.items() if ref != name and
                (other['layer'] == part['layer'] if args.front_service else side(other) & side(part))),
            f'{ref} too close to another component')
    if args.front_service:
        require(all(drill['shape'].distance(envelope(other)) >= .2 for drill in component_drill_envelopes([part])
                    for other in placed.values() if other['layer'] != part['layer']), f'{ref} pin obstructs opposite-side assembly')
    require({pin['n']:pin['net'] for pin in part['pins']} == {pin['n']:pin['net'] for pin in baseline[ref]['pins']}, f'{ref} pinout differs')

new_lines, new_vias = prep.group(prep.read_copper(args.candidate.read_text()))
old_lines, old_vias = defaultdict(dict), defaultdict(dict)
point = lambda horizontal, vertical: (prep.round_mil(horizontal+offset_x), prep.round_mil(vertical+offset_y))
for line in state['lines']:
    name = line['net']
    endpoints = sorted([point(line['x1'],line['y1']), point(line['x2'],line['y2'])])
    old_lines[name].setdefault((line['layer'], prep.round_mil(line['width']), *endpoints), []).append(line['id'])
for via in state['vias']:
    old_vias[via['net']].setdefault(point(via['x'],via['y']), []).append(via['id'])

payload = dict(frontService=args.front_service, poses={ref:placed[ref] for ref in sorted(move_set)}, scopes=sorted(scope), lines=[], vias=[], deleteLines=[], deleteVias=[],
               baselineLines=[[line[key] for key in ('id','net','layer','x1','y1','x2','y2','width')] for line in state['lines']],
               baselineVias=[[via[key] for key in ('id','net','x','y','diameter','drill')] for via in state['vias']],
               baselineParts=[[part[key] for key in ('des','id','x','y','rot','layer')] for part in baseline.values()])
for net in sorted(old_lines.keys() | old_vias.keys() | new_lines.keys() | new_vias.keys() | scope):
    stored_lines, stored_vias = [Counter({key:len(ids) for key,ids in group[net].items()}) for group in (old_lines, old_vias)]
    if net not in scope:
        require(not args.front_service or (new_lines[net] == stored_lines and new_vias[net] == stored_vias),
                f'Candidate changed protected copper on {net}')
        continue
    for (layer, width, start, end), count in (new_lines[net] - stored_lines).items():
        require(layer in (1,2,16) and width >= 6 and count == 1, f'Unexpected {net} width or layer')
        payload['lines'].append(dict(net=net, layer=layer, width=width, x1=start[0]-offset_x, y1=start[1]-offset_y,
                                     x2=end[0]-offset_x, y2=end[1]-offset_y))
    for ((layer, width, start, end), count) in (stored_lines - new_lines[net]).items():
        require(layer in (1,2,16), f'Protected Inner1 track on {net}')
        payload['deleteLines'].extend(old_lines[net][layer,width,start,end][:count])
    for center, count in (stored_vias - new_vias[net]).items():
        payload['deleteVias'].extend(old_vias[net][center][:count])
    for center in (new_vias[net] - stored_vias).elements():
        payload['vias'].append(dict(net=net, x=center[0]-offset_x,y=center[1]-offset_y))
planned_state = dict(state, lines=[line for line in state['lines'] if line['id'] not in set(payload['deleteLines'])]+
                     [dict(line, id=f'pending-line-{index}') for index,line in enumerate(payload['lines'])],
                     vias=[via for via in state['vias'] if via['id'] not in set(payload['deleteVias'])]+
                     [dict(via, id=f'pending-via-{index}', diameter=24, drill=12) for index,via in enumerate(payload['vias'])])
before, after = metrics.paths(state, baseline), metrics.paths(planned_state, placed)
if args.front_service:
    require(after['SPI_CS1']['source']['mm'] <= before['SPI_CS1']['source']['mm'] + .05 and
            after['UART_CTS']['totalMm'] < before['UART_CTS']['totalMm'] and
            after['USB_RUN_ACTIVE']['mm'] < before['USB_RUN_ACTIVE']['mm'], 'Front service route regression')
else:
    require(after['SPI_CS1']['source']['mm'] < before['SPI_CS1']['source']['mm'] and
            after['UART_CTS']['totalMm'] < before['UART_CTS']['totalMm'] and
            after['SWD_RESET'] == before['SWD_RESET'], 'Critical path regression')

labels = {label['id']:label for label in layout['strings']}
payload['strings'] = []
silkscreen = [
    ('f4f3b0d37c5588b9', 'BOOT', -25.4, 13.12), ('1c0af56fd03d8873', 'RESET', -25.3, -11.35),
    ('a67436547840c1a0', 'USB RUN', -25.0, -3.4),
    ('1873920ee39d1d3c', 'SDA', -22.86, 17.26), ('8e2943ad223b979a', 'GND', -20.4, 14.47),
    ('c151b8b1fd513f71', 'SCK', 22.86, 16.61), ('e2f57b2fa3b2d3f9', 'MOSI', 21.25, 14.35),
    ('a77f6b96c325846e', '4: 9-16V IN', 25.1, -17.17), ('ed51d87c981a4c52', '3: VSUP OUT', 25.1, -18.18),
    ('2ce053a0c9c1aa22', 'CAN', 26, 12.75), ('bb604823ccc8cb29', 'TX G RX', 24.5, 14.07),
    ('5eb0ce88bcc805a8', 'LIN DBG', 23.8, -14.12), ('21c1b4ddd0779556', 'TX G RX', 23.5, -16.73),
]
for identifier, text, horizontal, vertical in silkscreen:
    require(labels.get(identifier, {}).get('text') == text, f'Changed legend: {text}')
    payload['strings'].append(dict(id=identifier,text=text,x=horizontal/MIL,y=vertical/MIL))
payload['designators'] = {
    'J14': [26.8, 14.17], 'J15': [26.77, -15.4], 'JP1': [-27.2, -2.27],
    'SW2': [-28.35, 15.52], 'SW1': [-28.34, -14.15], 'R32': [-12.53, -14.37], 'R36': [-17.13, -12.02],
}
if args.front_service:
    moves = [
        ('1c0af56fd03d8873', 'RESET', -25.54, -2.43, 3),
        ('a67436547840c1a0', 'USB RUN', -26, -6.53, 3),
        ('96c840e68b4e6db1', 'SWD/JTAG', -25.08, -8.12, 3),
        ('a44aa252cb4ca7b3', 'CAN DBG', 26.00, 17.02, 3),
        ('5eb0ce88bcc805a8', 'LIN DBG', 25.20, -13.75, 3),
        ('7c20ea1102cb20a0', 'TX', -22.86, -16.18, 3),
        ('46afbc2c7be3e3f3', 'RX', -20.32, -16.18, 3),
        ('03dfcb92c3f33617', 'RTS', -22.86, -17.12, 3),
        ('66bb5f7dab7eb056', 'CTS', -20.32, -17.12, 3),
    ]
    payload['strings'] = []
    for identifier, text, horizontal, vertical, layer in moves:
        require(labels.get(identifier, {}).get('text') == text, f'Changed legend: {text}')
        payload['strings'].append(dict(id=identifier,text=text,x=horizontal/MIL,y=vertical/MIL,layer=layer))
    payload['newStrings'] = [['CAN TERM', 21.55, 1.90, 90], ['LIN MASTER', 19.3, 4.87, 0]]
    payload['designators'] = {
        'J1': [-27.48, -12.3, 90], 'SW1': [-28.6, .75, 90], 'JP1': [-22.50, -4.45, 0],
        'R32': [-9.7, -13.43, 0], 'R36': [-16.0, -13.97, 0], 'R18': [-18.6, -7.8, 0], 'R4': [11.25, -11.91, 0],
    }
for name,data in [('layout-transaction',payload), ('layout-planned-state',{'ok':True,'value':planned_state}),
                  ('layout-planned-paths',dict(before=before,after=after))]:
    (args.destination/f'{name}.json').write_text(json.dumps(data) + '\n')
