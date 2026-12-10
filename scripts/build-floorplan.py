import json
import math
from pathlib import Path


board = json.loads(Path('output/pcb-work/work/board.json').read_text())
components = {component['des']: component for component in board['comps']}
placement = {}


def place(reference, x_mm, y_mm, rotation=0):
    if reference in placement:
        raise ValueError(f'Duplicate placement: {reference}')
    component = components[reference]
    placement[reference] = dict(id=component['id'], x=round(x_mm / 0.0254, 4), y=round(y_mm / 0.0254, 4), rot=rotation)


positions = {
    'U1': (-2, -3, 0), 'U2': (-32, 16, 0), 'U3': (-39, 16, 90),
    'U4': (-18, 13, 180), 'U5': (-31, 27, 180), 'U6': (-19, 27, 0),
    'U7': (5, 27, 180), 'U8': (25, 22, 0), 'U9': (27, 4, 270),
    'Y1': (-2.8, -18.4, 0), 'L1': (-15, 27.3, 0),
    'J1': (-22, -4, 270), 'J2': (-22, -12, 0), 'J3': (-45.9, 16, 270),
    'J4': (8, 36, 0), 'J5': (28, 36, 0), 'J6': (45, 25, 90),
    'J7': (45, 6, 90), 'J8': (27, -35, 180), 'J9': (-31, -35, 0),
    'J10': (-13, -35, 180), 'J11': (4.5, -35, 180),
    'JP1': (-29, 34, 0), 'JP2': (19, 31, 90), 'JP3': (36.5, 10, 90),
    'SW1': (-4, -26, 0), 'SW2': (-24, -24, 0), 'SW3': (6, 17, 0),
    'D1': (7.5, 11, 180), 'D2': (29, 30, 90), 'D3': (38, 25, 0),
    'D4': (37, 19, 90), 'D5': (39.2, 6, 0), 'D6': (29, 15, 0),
    'C1': (-12.2, -9, 180), 'C2': (-8, 7.1, 90), 'C3': (-2.5, 7.1, 90),
    'C4': (8.2, 2.5, 0), 'C5': (3.5, -13.8, 270), 'C6': (-6.5, -13.7, 270),
    'C7': (9.5, -2.2, 90), 'C8': (7.8, -2.2, 90), 'C9': (9.5, -6.5, 270),
    'C10': (7.8, -6.5, 270), 'C11': (-5.9, -18.3, 180), 'C12': (0.7, -16, 270),
    'C13': (-42, 22, 270), 'C14': (-37.1, 10.6, 180), 'C15': (-34.4, 10, 90),
    'C16': (-36.7, 13.4, 180), 'C17': (-14, 14, 180), 'C18': (-34.5, 27.95, 180),
    'C19': (-27, 30, 90), 'C20': (-23, 27.5, 90), 'C21': (-21.3, 27.5, 90),
    'C22': (-11.2, 28.3, 90), 'C23': (-11.2, 25.5, 270), 'C24': (1.5, 27.95, 180),
    'C25': (9.5, 29, 180), 'C26': (26, 16.2, 270), 'C27': (29.8, 25, 180),
    'C28': (32.2, 4.8, 180), 'C29': (33.5, -1, 90),
    'R1': (10.5, 1, 90), 'R2': (12.8, -4.2, 270), 'R3': (-2.6, -14.9, 90),
    'R4': (0.7, -19.5, 270), 'R5': (-12.5, -6.6, 0), 'R6': (-20, -9, 0),
    'R7': (3.5, 11, 180), 'R8': (0, 14.5, 180), 'R9': (-42, 10.5, 0),
    'R10': (-42, 7.8, 0), 'R11': (-29.2, 10.5, 90), 'R12': (-26.5, 10.5, 270),
    'R13': (-31.7, 10.5, 90), 'R14': (-26.7, 14, 0), 'R15': (-14, 11.4, 180),
    'R16': (-34, 31.5, 0), 'R17': (-26, 23.5, 90), 'R18': (-22, 22, 0),
    'R19': (-18.2, 32.5, 90), 'R20': (8.5, 24.3, 90), 'R21': (1.5, 31, 90),
    'R22': (5, 22, 0), 'R23': (22, 27, 90), 'R24': (23.7, 30.5, 90),
    'R25': (22, 1.5, 90), 'R26': (23, -1.5, 0), 'R27': (32, 10, 90),
    'R28': (9, -11.2, 0), 'R29': (9, -9.1, 0), 'R30': (15, -14, 0),
    'R31': (9, -13.3, 0), 'R32': (-12.5, -4.5, 180),
    'R33': (-12.5, -2.5, 180), 'R34': (-31, -28, 90),
    'R35': (-12.5, -0.5, 180), 'R36': (-35, -28, 90),
    'R37': (-15.5, -6.3, 90), 'R38': (-16, -9.8, 90), 'R39': (22, 6, 90),
}
for reference, coordinates in positions.items():
    place(reference, *coordinates)
missing = sorted(components.keys() - placement.keys())
if missing:
    raise ValueError(f'Missing placement: {missing}')

net_rules = {'default': dict(width=6, clearance=6)}
for net in ['VBUS_USB', '+5V_SYS', '+3V3', '+5V_DUT', 'LIN_VSUP', 'LIN_12V_IN']:
    net_rules[net] = dict(width=16, clearance=6)
net_rules['BUCK_SW'] = dict(width=20, clearance=8)
for net in ['CAN_H', 'CAN_L', 'LIN_BUS']:
    net_rules[net] = dict(width=10, clearance=8)
floorplan = dict(board_half_x=50 / 0.0254, board_half_y=40 / 0.0254, edge_margin=0.5 / 0.0254, clearance=0.3 / 0.0254, fixed=placement, net_rules=net_rules, hpwl_skip=['GND', '+3V3', '+5V_SYS', 'VBUS_USB'], optimize=dict(lock=list(placement)), router_params={'fanout.enabled': False, 'automatic_neckdown': False}, pours=[dict(net='GND', layers=[15, 16], x0=-49/0.0254, x1=49/0.0254, y0=-39/0.0254, y1=39/0.0254)], constraints=[])
floorplan['analysis'] = {'decap_owner': {
    'C1': 'U1.100', 'C2': 'U1.75', 'C3': 'U1.64', 'C4': 'U1.49', 'C5': 'U1.24',
    'C6': 'U1.6', 'C7': 'U1.37', 'C8': 'U1.37', 'C9': 'U1.36', 'C10': 'U1.36',
    'C11': 'Y1.4', 'C13': 'J3.A4B9', 'C14': 'U2.7', 'C15': 'U2.6', 'C16': 'U2.6',
    'C17': 'U4.8', 'C18': 'U5.1', 'C19': 'U5.6', 'C20': 'U6.2', 'C21': 'U6.2',
    'C22': 'U6.6', 'C23': 'U6.6', 'C24': 'U7.1', 'C25': 'U7.6', 'C26': 'U8.3',
    'C27': 'U8.5', 'C28': 'U9.7', 'C29': 'U9.7'}, 'decap_ignore': ['C12']}
Path('output/pcb-work/floorplan.json').write_text(json.dumps(floorplan, indent=2) + '\n')
Path('design/placement.json').write_text(json.dumps(dict(unit='mil', place=placement), indent=2) + '\n')
print(json.dumps(dict(placed=len(placement))))
