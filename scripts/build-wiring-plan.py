import json
from pathlib import Path


specification = json.loads(Path('design/board-design.json').read_text())
geometry = json.loads(Path('reports/schematic-geometry-arranged.json').read_text())['value']
plans = []
for sheet, drawing in zip(specification['pages'], geometry):
    pins = {part['ref'] + '.' + pin['number']: pin for part in drawing['parts'] for pin in part['pins']}
    intended = {part['ref'] + '.' + number: net for part in sheet['components'] for number, net in part['nets'].items()}
    groups = {}

    def connect(first, second, via=None):
        net = intended[first]
        if net != intended[second] or net is None:
            raise ValueError((first, second, net, intended[second]))
        start, finish = pins[first], pins[second]
        path = [start['x'], start['y']]
        if via:
            for point in via:
                path.extend(point)
        elif start['x'] != finish['x'] and start['y'] != finish['y']:
            path.extend([finish['x'], start['y']])
        path.extend([finish['x'], finish['y']])
        group = groups.setdefault(net, {'net': net, 'nodes': [], 'routes': []})
        group['nodes'] = sorted(set(group['nodes'] + [first, second]))
        group['routes'].append(path)

    page_index = len(plans)
    if page_index == 0:
        connect('R4.2', 'C12.1')
        connect('C12.1', 'SW1.1', [(110, 910), (110, 785), (130, 785), (130, 760)])
        connect('SW1.1', 'SW1.2', [(130, 760), (130, 785), (210, 785), (210, 760)])
        connect('SW1.3', 'SW1.4', [(130, 730), (130, 705), (210, 705), (210, 730)])
        connect('R5.1', 'SW2.3', [(100, 620), (100, 470)])
        connect('SW2.3', 'SW2.4', [(130, 470), (130, 445), (210, 445), (210, 470)])
        connect('SW2.1', 'SW2.2', [(130, 500), (130, 525), (210, 525), (210, 500)])
        connect('R8.2', 'SW3.1', [(1480, 540), (1480, 435), (1380, 435), (1380, 410)])
        connect('SW3.1', 'SW3.2', [(1380, 410), (1380, 435), (1460, 435), (1460, 410)])
        connect('SW3.3', 'SW3.4', [(1380, 380), (1380, 355), (1460, 355), (1460, 380)])
        connect('R1.2', 'C7.1', [(1125, 940)])
        connect('C7.1', 'C8.1', [(1125, 920), (1250, 920)])
        connect('R2.2', 'C9.1', [(1125, 750)])
        connect('C9.1', 'C10.1', [(1125, 730), (1250, 730)])
        connect('Y1.3', 'R3.1', [(1280, 495), (1280, 505)])
        connect('R7.2', 'D1.1')
    elif page_index == 1:
        connect('J3.B7', 'J3.A7', [(285, 885), (285, 905)])
        connect('J3.A7', 'U3.1', [(285, 905), (285, 920)])
        connect('J3.A6', 'J3.B6', [(310, 895), (310, 915)])
        connect('J3.A6', 'U3.3', [(310, 895), (310, 860)])
        connect('U3.6', 'U2.5', [(600, 920), (600, 880)])
        connect('U3.4', 'U2.4', [(620, 860), (620, 890)])
        connect('J3.A5', 'R9.1', [(270, 875), (270, 760), (160, 760)])
        connect('J3.B5', 'R10.1', [(330, 935), (330, 740), (310, 740)])
        connect('R11.2', 'R12.1')
        connect('R12.1', 'U2.8', [(550, 500), (550, 850)])
        connect('U2.26', 'U4.2', [(1060, 900), (1060, 865)])
        connect('U4.3', 'U2.25', [(1080, 855), (1080, 890)])
        connect('R13.2', 'U2.9', [(960, 570), (960, 735), (690, 735), (690, 840)])
        connect('R14.1', 'U2.11', [(660, 820)])
    elif page_index == 2:
        connect('JP1.2', 'R16.1', [(160, 985), (160, 900), (200, 900)])
        connect('R16.1', 'U5.3', [(400, 860), (400, 930)])
        connect('U5.5', 'R17.1', [(620, 940), (620, 810), (480, 810)])
        connect('U5.4', 'R18.1', [(680, 930)])
        connect('U6.7', 'L1.1')
        connect('L1.2', 'U6.6', [(1430, 960), (1430, 840), (1170, 840), (1170, 940)])
        connect('U6.8', 'R19.1', [(960, 920), (960, 810), (1350, 810)])
        connect('U7.3', 'R21.1', [(400, 320), (400, 460), (250, 460)])
        connect('U7.5', 'R20.1', [(630, 330), (630, 170), (300, 170), (300, 280)])
        connect('U7.4', 'R22.1', [(830, 320), (830, 470), (790, 470)])
    elif page_index == 3:
        connect('U8.7', 'D2.1', [(600, 925), (600, 910)])
        connect('D2.1', 'J5.1', [(620, 910), (620, 1020), (840, 1020), (840, 955)])
        connect('U8.6', 'D2.2', [(580, 915), (580, 880), (680, 880)])
        connect('D2.2', 'J5.2', [(680, 890), (810, 890), (810, 945)])
        connect('R24.2', 'JP2.1', [(800, 690), (800, 695)])
        connect('R23.1', 'U8.8', [(110, 670), (110, 1030), (440, 1030), (440, 935)])
        connect('R25.1', 'U9.2', [(240, 510), (240, 390)])
        connect('R26.1', 'U9.4', [(230, 170), (230, 370)])
        connect('R39.2', 'U9.1', [(550, 450), (270, 450), (270, 400)])
        connect('U9.6', 'D5.1', [(470, 380), (470, 330), (630, 330), (630, 380)])
        connect('D5.1', 'J7.1', [(630, 380), (630, 420), (850, 420), (850, 390)])
        connect('J6.1', 'D3.2', [(1210, 985), (1210, 790)])
        connect('D3.1', 'D4.1', [(1430, 790)])
        connect('D6.1', 'R27.1', [(1200, 550), (1200, 450)])
        connect('R27.2', 'JP3.1', [(1370, 450), (1370, 300), (1230, 300), (1230, 265)])
    elif page_index == 4:
        for offset, pin in enumerate([2, 4, 6, 7, 8]):
            start, finish = pins[f'R{28 + offset}.2'], pins[f'J8.{pin}']
            corner = 360 + 30 * offset
            connect(f'R{28 + offset}.2', f'J8.{pin}', [(corner, start['y']), (corner, finish['y'])])
        for offset in range(4):
            start, finish = pins[f'R{33 + offset}.2'], pins[f'J9.{2 + offset}']
            corner = 930 + 30 * offset
            connect(f'R{33 + offset}.2', f'J9.{2 + offset}', [(corner, start['y']), (corner, finish['y'])])
        connect('R37.2', 'J10.2', [(500, 415)])
        connect('R38.2', 'J10.3', [(600, 405)])
    plans.append({'uuid': sheet['uuid'], 'groups': list(groups.values())})
Path('design/wiring-plan.json').write_text(json.dumps({'pages': plans}, indent=2) + '\n')
print(json.dumps({'groups': sum(len(page['groups']) for page in plans)}))
