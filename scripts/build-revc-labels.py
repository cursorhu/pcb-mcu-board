import argparse
import json
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('--model', type=Path, default=Path('reports/revc-board-model.json'))
parser.add_argument('--out', type=Path, default=Path('design/revc-labels.json'))
args = parser.parse_args()
parts = {part['des']: part for part in json.loads(args.model.read_text())['value']['comps']}
mechanical = json.loads(Path('design/board-geometry.json').read_text())
labels = []
special_positions = {
    ('J11','SPI_SCK'):(20.85,14.45), ('J11','SPI_MOSI'):(20.85,13.37),
    ('J11','I2C_SDA'):(-22.88,17.03), ('J11','38'):(-20.4,14.47),
    ('J12','GPIO_PD2'):(-12.95,-15.61), ('J12','GPIO_PB7'):(-9.88,-15.61),
}
for reference in ['J11', 'J12']:
    for pin in parts[reference]['pins']:
        text = pin['net'].replace('GPIO_', '').replace('+3V3', '3V3').replace('+5V_DUT', '5VD').replace('JNTRST', 'TRST')
        text = text.removeprefix('SPI_').removeprefix('UART_').removeprefix('I2C_')
        row = 0 if int(pin['n']) % 2 else 1
        edge = abs(parts[reference]['y']*.0254)-3.45
        vertical = edge-row if reference == 'J11' else -edge+row
        horizontal, vertical = special_positions.get((reference,pin['n']),
            special_positions.get((reference,pin['net']), (pin['x']*.0254, vertical)))
        labels.append(dict(text=text, x=horizontal, y=vertical, height=.8, stroke=.15, rotation=0, align=5, layer=3))
pin_labels = len(labels)
control_labels=[]
for reference,text,offset_x,offset_y in [('SW2','BOOT',-1.1,2.35),('SW1','RESET',.2,2.9),
                                        ('JP1','USB RUN',0,-3.1)]:
    part=parts[reference]
    control_labels.append((text,part['x']*.0254+offset_x,part['y']*.0254+offset_y))
for reference,text in [('D7','PWR'),('D1','RUN')]:
    part=parts[reference]
    control_labels.append((text,part['x']*.0254-3.5,part['y']*.0254))
lin_x = parts['J7']['x'] * .0254
can_x = parts['J5']['x'] * .0254
if 'J14' in parts and 'J15' in parts:
    control_labels.extend([('CAN DBG',26.15,17),('TX G RX',24.5,14.07),('LIN DBG',23.8,-14.12),('TX G RX',23.5,-17.19)])
for text, horizontal, vertical in control_labels + [('CAN', can_x, 12.75), ('LIN', lin_x - 3.17, -6.1),
                                                    ('4: 9-16V IN',10.7,-13.15), ('3: VSUP OUT',10.7,-14.32)]:
    labels.append(dict(text=text, x=horizontal, y=vertical, height=.8, stroke=.15, rotation=0, align=5, layer=3))
labels.extend([
    dict(text='Designed by cursorhu', x=2.8, y=5.5, height=.85, stroke=.15, rotation=0, align=5, layer=4, mirror=True),
    dict(text=f'MCU {mechanical["width"]}x{mechanical["height"]}', x=2.8, y=4.1, height=.8, stroke=.15, rotation=0, align=5, layer=4, mirror=True),
    dict(text='SWD/JTAG', x=-14.1, y=-11.7, height=.8, stroke=.15, rotation=0, align=5, layer=4, mirror=True),
    dict(text='USB', x=-mechanical['width']/2+.7, y=3, height=.8, stroke=.15, rotation=90, align=5, layer=3),
])
args.out.write_text(json.dumps(dict(labels=labels), indent=2)+'\n')
print(json.dumps(dict(labels=len(labels), individualExpansionPinLabels=pin_labels)))
