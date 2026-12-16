import json
import sys
from pathlib import Path


class Sheet:
    def __init__(self, spec, geometry, moves, frames):
        self.uuid = spec['uuid']
        self.moves, self.frames = moves, frames
        self.pins, self.paths, self.markers, self.used = {}, [], [], set()
        self.previous = geometry
        expected = {part['ref']: part['nets'] for part in spec['components']}
        for ref, old_x, old_y, old_rotation, pins in geometry['parts']:
            new_x, new_y, rotation = moves.get(ref, (old_x, old_y, old_rotation))
            for pin, x, y, angle in pins:
                dx, dy = x - old_x, y - old_y
                for _ in range(((rotation - old_rotation) % 360) // 90):
                    dx, dy = -dy, dx
                self.pins[f'{ref}.{pin}'] = (new_x + dx, new_y + dy,
                                              (angle + rotation - old_rotation) % 360, expected[ref][pin])

    def point(self, value):
        if isinstance(value, str):
            self.used.add(value)
            return tuple(self.pins[value][:2])
        return value

    def wire(self, net, *points):
        for point in points:
            if isinstance(point, str) and self.pins[point][3] != net:
                raise ValueError(f'{point} does not belong to {net}')
        points = list(dict.fromkeys(map(self.point, points)))
        if len(points) < 2 or any(first[0] != second[0] and first[1] != second[1]
                                   for first, second in zip(points, points[1:])):
            raise ValueError(f'{net}: non-orthogonal or empty wire {points}')
        self.paths.append((net, points))

    def mark(self, net, position, style='label', rotation=0):
        self.markers.append((net, *position, style, rotation))

    def chain(self, first, second, *, show=False):
        net = self.pins[first][3]
        self.wire(net, first, second)
        self.mark(net, self.pins[first][:2], 'label' if show else 'hidden')

    def rail(self, net, y, *pins, label=None):
        xs = sorted({self.pins[pin][0] for pin in pins})
        self.wire(net, (xs[0], y), (xs[-1], y))
        for pin in pins:
            self.wire(net, pin, (self.pins[pin][0], y))
        if label:
            self.mark(net, (xs[0], y), label)

    def button(self, ref, top, bottom):
        left, y = self.pins[f'{ref}.1'][:2]
        right = self.pins[f'{ref}.2'][0]
        for net, pins, height in ((top, (1, 2), y + 20), (bottom, (3, 4), y - 40)):
            self.wire(net, f'{ref}.{pins[0]}', (left-15, self.pins[f'{ref}.{pins[0]}'][1]),
                      (left-15, height), (right+15, height),
                      (right+15, self.pins[f'{ref}.{pins[1]}'][1]), f'{ref}.{pins[1]}')

    def finish(self):
        directions = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
        for name, (x, y, angle, net) in self.pins.items():
            if not net or name in self.used:
                continue
            dx, dy = directions[angle]
            length = 20 if name.startswith('U1.') else 25
            end = (x + length*dx, y + length*dy)
            self.wire(net, name, end)
            if net == 'GND' and not name.startswith(('J11.', 'J12.', 'J13.', 'U1.')):
                self.mark(net, end, 'ground', (angle+90) % 360)
            elif net.startswith('+') and not name.startswith(('J11.', 'J12.', 'J13.', 'U1.')):
                self.mark(net, end, 'power', (angle-90) % 360)
            else:
                self.mark(net, end, 'left' if angle == 180 else 'label')

        segments = [(net, start, end) for net, points in self.paths for start, end in zip(points, points[1:])]

        def contains(point, start, end):
            return all(min(left, right) <= value <= max(left, right)
                       for value, left, right in zip(point, start, end))

        critical = [(tuple(pin[:2]), pin[3], name) for name, pin in self.pins.items()]
        critical.extend((point, net, 'vertex') for net, points in self.paths for point in points)
        critical.extend(((x, y), net, 'marker') for net, x, y, _, _ in self.markers)
        for point, net, name in critical:
            for other, start, end in segments:
                if net != other and contains(point, start, end):
                    raise ValueError(f'{self.uuid}: {name} {net} at {point} touches {other}: {start}–{end}')
        return dict(uuid=self.uuid, moves=self.moves, frames=self.frames, paths=self.paths,
                    markers=self.markers, pins=self.pins, boxes=self.previous['boxes'],
                    headings=[text[0] for text in self.previous['texts'] if text[2] < 1070])


def mcu(spec, geometry):
    sheet = Sheet(spec, geometry, dict(U1=(785,720,0), Y1=(270,865,0), R3=(425,860,0), C11=(425,930,270),
        R4=(105,825,270), C12=(245,740,270), SW1=(410,725,0), R1=(205,610,0), R2=(400,610,0),
        C7=(245,530,270), C8=(320,530,270), C9=(445,530,270), C10=(520,530,270),
        R5=(1130,865,270), SW2=(1280,935,0), R6=(1400,780,90), J1=(1235,430,0),
        R8=(1140,700,270), SW3=(1300,680,0), R7=(1120,590,0), D1=(1275,590,180),
        R40=(1120,545,0), D7=(1275,545,0),
        **{f'C{number}': (190 + 125*(number-1),315,270) for number in range(1,7)}),
        [(80,1045,0,0,'8 MHz HSE BYPASS'),(125,825,0,0,'RESET / POWER-ON RC'),
         (80,652,0,0,'ANALOG SUPPLY / REFERENCE'),(610,1045,0,0,'STM32G431 / MINIMUM SYSTEM'),
         (1000,1045,0,0,'BOOT SELECT'),(1000,815,0,0,'USER INPUT / nTRST BIAS'),
         (1370,615,0,0,'RUN / POWER INDICATORS'),(1000,485,0,0,'CORTEX-10 SWD / JTAG'),
         (65,435,915,200,'VDD BYPASS / BULK')])
    wire, mark, chain = sheet.wire, sheet.mark, sheet.chain
    wire('+3V3','Y1.1',(165,870),(165,985),(365,985),(365,870),'Y1.4')
    wire('+3V3',(365,985),(425,985),'C11.1')
    mark('+3V3',(165,985),'power')
    chain('Y1.3','R3.1')
    wire('HSE_CLK','R3.2','U1.12')
    mark('HSE_CLK',(505,860),'hidden')
    sheet.button('SW1','NRST','GND')
    wire('NRST','R4.2',(105,780),(365,780),(365,750))
    wire('NRST','C12.1',(245,780))
    wire('NRST',(455,750),(545,750),(545,840),'U1.14')
    mark('NRST',(475,750))
    wire('GND','C12.2',(245,685),(365,685),(365,690))
    mark('GND',(245,685),'ground')
    wire('VDDA_3V3','R1.2','R2.1')
    for pin in ('C7.1','C8.1'):
        wire('VDDA_3V3',pin,(sheet.pins[pin][0],610))
    mark('VDDA_3V3',(255,610))
    wire('VREF_3V3','R2.2',(520,610))
    for pin in ('C9.1','C10.1'):
        wire('VREF_3V3',pin,(sheet.pins[pin][0],610))
    mark('VREF_3V3',(430,610))
    sheet.rail('GND',480,'C7.2','C8.2','C9.2','C10.2',label='ground')
    sheet.button('SW2','+3V3','BOOT0')
    mark('+3V3',(1235,960),'power')
    wire('BOOT0','U1.95',(1040,920),(1040,900),(1235,900))
    wire('BOOT0','R5.1',(1130,900))
    mark('BOOT0',(1050,900),'hidden')
    sheet.button('SW3','USER_BTN','GND')
    wire('USER_BTN','U1.69',(1190,660),(1190,705),(1255,705))
    wire('USER_BTN','R8.2',(1140,660))
    mark('USER_BTN',(1170,660),'hidden')
    mark('GND',(1255,645),'ground')
    wire('STATUS_LED','U1.62','R7.1')
    mark('STATUS_LED',(1050,590),'hidden')
    chain('R7.2','D1.1')
    chain('R40.2','D7.1')
    wire('GND','J1.3',(1160,440),(1160,390))
    for pin in ('J1.5','J1.9'):
        wire('GND',pin,(1160,sheet.pins[pin][1]))
    mark('GND',(1160,390),'ground')
    wire('+3V3','J1.1',(1170,450),(1170,470))
    mark('+3V3',(1170,470),'power')
    sheet.rail('+3V3',370,*(f'C{number}.1' for number in range(1,7)),label='power')
    sheet.rail('GND',265,*(f'C{number}.2' for number in range(1,7)),label='ground')
    return sheet


def usb(spec, geometry):
    sheet = Sheet(spec, geometry, dict(J3=(170,900,180), U2=(960,875,0), U3=(475,775,90), U4=(1300,910,0),
        R9=(220,730,270), R10=(410,990,90), R11=(735,750,270), R12=(735,640,270),
        R13=(915,760,90), R14=(795,625,270), R15=(1450,750,270),
        C13=(550,710,270), C14=(625,710,270), C15=(910,640,270), C16=(1000,640,270), C17=(1450,980,270)),
        [(65,1055,1505,510,'TYPE-C RECEPTACLE / CC / ESD'),
         (805,1045,0,0,'CP2102N / VBUS SENSE / RESET'),(1230,1045,0,0,'Ioff UART BUFFER')])
    wire, mark = sheet.wire, sheet.mark
    for net, y, end_x, pin in [('USB_DP',915,765,'U2.4'),('USB_DM',885,800,'U2.5')]:
        first = 'J3.B6' if net == 'USB_DP' else 'J3.B7'
        wire(net,first,(end_x,y),(end_x,sheet.pins[pin][1]),pin)
        mark(net,(635,y))
    wire('USB_DP','J3.A6',(275,895),(275,915))
    wire('USB_DM','J3.A7',(315,905),(315,885))
    wire('USB_DP','U3.4',(505,915))
    wire('USB_DP','U3.3',(505,695),(530,695),(530,850),(505,850))
    wire('USB_DM','U3.6',(445,885))
    wire('USB_DM','U3.1',(445,695),(420,695),(420,850),(445,850))
    wire('VBUS_USB','J3.A4B9',(370,855),(370,945),'J3.B4A9')
    mark('VBUS_USB',(370,945))
    wire('USB_CC1','J3.A5',(220,875),'R9.1')
    mark('USB_CC1',(220,875),'hidden')
    wire('USB_CC2','J3.B5',(235,935),(235,965),(410,965),'R10.1')
    mark('USB_CC2',(235,965),'hidden')
    sheet.rail('GND',670,'C13.2','C14.2',label='ground')
    sheet.rail('VBUS_USB',790,'C13.1','C14.1','R11.1',label='label')
    wire('VBUS_USB',(735,790),(780,790),(780,875),'U2.7')
    wire('USB_VBUS_SENSE','R11.2','R12.1')
    wire('USB_VBUS_SENSE',(735,705),(815,705),(815,865),'U2.8')
    mark('USB_VBUS_SENSE',(750,705),'hidden')
    wire('USB_ACTIVE','U2.11',(795,835),'R14.1')
    mark('USB_ACTIVE',(795,675))
    sheet.rail('USB_3V3',720,'C15.1','C16.1','R13.1',label='hidden')
    wire('USB_3V3','U2.6',(825,885),(825,720),(910,720))
    wire('USB_RST_N','U2.9',(850,855),(850,780),'R13.2')
    mark('USB_RST_N',(850,780),'hidden')
    sheet.rail('GND',595,'C15.2','C16.2',label='ground')
    sheet.chain('U2.26','U4.2')
    sheet.chain('U2.25','U4.3')
    wire('+3V3','U4.8',(1410,925),(1410,1010),(1450,1010),'C17.1')
    mark('+3V3',(1450,1010),'power')
    wire('MCU_CON_TX','U4.5',(1450,895),'R15.1')
    mark('MCU_CON_TX',(1450,895))
    return sheet


def power(spec, geometry):
    sheet = Sheet(spec, geometry, dict(JP1=(220,885,180), R16=(380,815,270), U5=(530,940,0),
        C18=(300,800,270), C19=(725,815,270), R17=(625,815,270), R18=(675,980,90),
        U6=(1130,920,0), L1=(1350,960,0), C20=(880,830,270), C21=(970,830,270),
        C22=(1395,790,270), C23=(1480,790,270), R19=(1020,755,0),
        U7=(530,520,0), R20=(625,430,270), R21=(360,430,270), R22=(675,570,90),
        C24=(245,430,270), C25=(725,435,270)),
        [(65,1055,730,320,'USB INPUT / MAIN CURRENT LIMIT'),
         (810,1055,765,340,'3.3 V BUCK / VOS SENSE AT OUTPUT'),
         (65,670,730,310,'DUT / SWITCHED 5 V / 100 mA')])
    wire, mark = sheet.wire, sheet.mark
    wire('SYS_EN','JP1.2',(420,890),(420,930),'U5.3')
    wire('SYS_EN','R16.1',(380,890))
    mark('SYS_EN',(280,890),'hidden')
    wire('VBUS_USB','U5.1',(300,950),'C18.1')
    mark('VBUS_USB',(300,950))
    wire('+5V_SYS','U5.6',(725,950),'C19.1')
    mark('+5V_SYS',(725,950),'power')
    wire('SYS_ILIM','U5.5',(625,940),'R17.1')
    mark('SYS_ILIM',(625,940),'hidden')
    wire('SYS_FAULT_N','U5.4',(675,930),'R18.1')
    mark('SYS_FAULT_N',(675,930))
    sheet.rail('+5V_SYS',960,'C20.1','C21.1',label='power')
    wire('+5V_SYS',(970,960),'U6.2')
    wire('+5V_SYS','U6.3',(1050,940),(1050,960))
    sheet.rail('GND',775,'C20.2','C21.2',label='ground')
    wire('BUCK_PG','U6.8',(1000,920),'R19.1')
    mark('BUCK_PG',(1000,920),'hidden')
    sheet.chain('U6.7','L1.1',show=True)
    wire('+3V3','L1.2',(1480,960),'C23.1')
    wire('+3V3','C22.1',(1395,960))
    wire('+3V3','U6.6',(1480,940))
    mark('+3V3',(1480,960),'power')
    sheet.rail('GND',745,'C22.2','C23.2',label='ground')
    wire('GND','U6.5',(1220,920),(1220,830))
    for pin in ('U6.9','U6.4','U6.1'):
        wire('GND',pin,(1220,sheet.pins[pin][1]))
    mark('GND',(1220,830),'ground')
    wire('+5V_SYS','U7.1',(245,530),'C24.1')
    mark('+5V_SYS',(245,530),'power')
    wire('DUT_EN','U7.3',(360,510),'R21.1')
    mark('DUT_EN',(365,510))
    wire('DUT_FAULT_N','U7.4',(675,510),'R22.1')
    mark('DUT_FAULT_N',(675,510))
    wire('DUT_ILIM','U7.5',(625,520),'R20.1')
    mark('DUT_ILIM',(625,520),'hidden')
    wire('+5V_DUT','U7.6',(725,530),'C25.1')
    mark('+5V_DUT',(725,530),'power')
    return sheet


def buses(spec, geometry):
    sheet = Sheet(spec, geometry, dict(U8=(285,890,0), J5=(680,890,0), D2=(470,765,180),
        R23=(420,970,90), C26=(145,760,270), C27=(315,730,270), R24=(420,650,0), JP2=(560,645,0),
        U9=(1000,880,0), J7=(1510,865,0), D5=(1370,800,270), D3=(1400,660,0), D4=(1300,590,270),
        R25=(855,745,270), R26=(950,755,90), R39=(875,970,270), C28=(1170,605,270), C29=(1240,605,270),
        D6=(1040,500,180), R27=(1180,500,0), JP3=(1420,495,0)),
        [(65,1055,670,470,'CAN / TRANSCEIVER / ESD / END TERMINATION'),
         (750,1055,825,610,'LIN / TRANSCEIVER / REVERSE POLARITY / COMMANDER PULL-UP')])
    wire, mark = sheet.wire, sheet.mark
    wire('CAN_H','U8.7',(590,895),(590,900),'J5.1')
    wire('CAN_L','U8.6',(610,885),(610,890),'J5.2')
    mark('CAN_H',(540,895))
    mark('CAN_L',(540,885))
    wire('CAN_H','D2.1',(480,895))
    wire('CAN_L','D2.2',(460,885))
    wire('CAN_H','R24.1',(380,650),(380,895))
    sheet.chain('R24.2','JP2.1')
    wire('CAN_L','JP2.2',(505,640),(505,630),(625,630),(625,880),(585,880),(585,885))
    wire('CAN_STB','U8.8',(420,905),'R23.1')
    mark('CAN_STB',(345,905))
    wire('+5V_SYS','U8.3',(145,885),'C26.1')
    mark('+5V_SYS',(145,885),'power')
    wire('+3V3','U8.5',(350,875),(350,780),(315,780),'C27.1')
    mark('+3V3',(315,780),'power')
    wire('LIN_BUS','U9.6','J7.1')
    mark('LIN_BUS',(1320,880))
    wire('LIN_BUS','D5.1',(1370,880))
    wire('LIN_VSUP','U9.7',(1140,890),(1140,710),(1450,710),(1450,860),'J7.3')
    mark('LIN_VSUP',(1150,710))
    wire('LIN_12V_IN','D3.2',(1470,660),(1470,850),'J7.4')
    mark('LIN_12V_IN',(1470,660),'left')
    wire('LIN_VSUP','D3.1',(1330,660),(1330,710))
    for pin in ('D4.1','C28.1','C29.1'):
        wire('LIN_VSUP',pin,(sheet.pins[pin][0],710))
    wire('LIN_VSUP','D6.2',(995,500),(995,710),(1140,710))
    sheet.chain('D6.1','R27.1')
    sheet.chain('R27.2','JP3.1')
    wire('LIN_BUS','JP3.2',(1360,490),(1360,880))
    wire('LIN_RX','U9.1',(875,900),'R39.2')
    mark('LIN_RX',(905,900))
    wire('LIN_EN','U9.2',(855,890),'R25.1')
    mark('LIN_EN',(865,890))
    wire('LIN_TX','U9.4',(915,870),(915,720),(950,720),'R26.1')
    mark('LIN_TX',(920,870))
    return sheet


def peripherals(spec, geometry):
    sheet = Sheet(spec, geometry, {'R37':(1200,915,270),'R38':(1420,915,270)},
                  [(65,1055,445,405,'SPI MASTER / 33R SERIES'),(525,1055,505,405,'UART / 33R SERIES'),
                   (1045,1055,525,405,'I2C3 / 2.2K PULL-UPS')])
    sheet.rail('+3V3',975,'R37.1','R38.1',label='power')
    for resistor, net in [('R37','I2C_SCL'),('R38','I2C_SDA')]:
        column = sheet.pins[f'{resistor}.2'][0]
        sheet.wire(net,f'{resistor}.2',(column,840),(column+60,840))
        sheet.mark(net,(column+20,840))
    return sheet


def headers(spec, geometry):
    return Sheet(spec, geometry, {'J11':(280,880,0),'J12':(790,880,0),'J13':(1300,880,0)},
                 [(65,1055,470,310,'J11 / GPIO A'),(550,1055,500,310,'J12 / GPIO B AND DUT POWER'),
                  (1065,1055,510,310,'J13 / SPI / UART / I2C')])


design = json.loads(Path('design/board-design.json').read_text())
geometry = json.loads(Path(sys.argv[1]).read_text())['value']
builders = mcu, usb, power, buses, peripherals, headers
selected = set(sys.argv[2:]) or {builder.__name__ for builder in builders}
pages = [builder(spec, geometry[spec['uuid']]).finish() for builder, spec in
         zip(builders, design['pages']) if builder.__name__ in selected]
print(json.dumps(dict(projectId=design['projectUuid'], pages=pages), indent=2))
