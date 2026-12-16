import argparse
import json
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('--model', type=Path, default=Path('reports/revc-board-model.json'))
args = parser.parse_args()
parts = {part['des']: part for part in json.loads(args.model.read_text())['value']['comps']}
mechanical = json.loads(Path('design/board-geometry.json').read_text())
labels = []
for reference in ['J11', 'J12']:
    for pin in parts[reference]['pins']:
        text = pin['net'].replace('GPIO_', '').replace('+3V3', '3V3').replace('+5V_DUT', '5VD').replace('JNTRST', 'TRST')
        row = 0 if int(pin['n']) % 2 else 1
        edge = abs(parts[reference]['y']*.0254)-3.45
        vertical = edge-row if reference == 'J11' else -edge+row
        labels.append(dict(text=text, x=pin['x']*.0254, y=vertical, height=.8, stroke=.15, rotation=0, align=5, layer=3))
for pin in parts['J13']['pins']:
    text = pin['net'].replace('SPI_', '').replace('UART_', '').replace('I2C_', '')
    row = 0 if int(pin['n']) % 2 else 1
    pair = (int(pin['n'])-1)//2
    labels.append(dict(text=f'{pin["n"]} {text}', x=-3.2+row*6.4, y=12.3-pair, height=.8, stroke=.15, rotation=0, align=5, layer=4, mirror=True))
    if row:
        labels.append(dict(text=pin['n'], x=parts['J13']['x']*.0254+2.37, y=pin['y']*.0254, height=.8, stroke=.15, rotation=0, align=5, layer=3))
control_labels=[]
for reference,text in [('SW2','BOOT'),('SW1','RESET'),('SW3','USER')]:
    part=parts[reference]
    control_labels.append((text,part['x']*.0254,part['y']*.0254-2.3))
for reference,text in [('D7','PWR'),('D1','RUN')]:
    part=parts[reference]
    control_labels.append((text,part['x']*.0254-3.5,part['y']*.0254))
lin_x = parts['J7']['x'] * .0254
can_x = parts['J5']['x'] * .0254
for text, horizontal, vertical in control_labels + [('CAN', can_x, 13), ('LIN', lin_x, 2.4),
                                                    ('4: 9-16V IN', lin_x - 1, -15.2), ('3: VSUP OUT', lin_x - 1, -16.4)]:
    labels.append(dict(text=text, x=horizontal, y=vertical, height=.8, stroke=.15, rotation=0, align=5, layer=3))
labels.extend([
    dict(text='Designed by cursorhu', x=2.8, y=5.5, height=.85, stroke=.15, rotation=0, align=5, layer=4, mirror=True),
    dict(text=f'MCU {mechanical["width"]}x{mechanical["height"]}', x=2.8, y=4.1, height=.8, stroke=.15, rotation=0, align=5, layer=4, mirror=True),
    dict(text='J13 3V3 IO', x=0, y=13.5, height=.8, stroke=.15, rotation=0, align=5, layer=4, mirror=True),
    dict(text='SWD/JTAG', x=-14.1, y=-11.7, height=.8, stroke=.15, rotation=0, align=5, layer=4, mirror=True),
    dict(text='USB', x=-mechanical['width']/2+.7, y=3, height=.8, stroke=.15, rotation=90, align=5, layer=3),
])
Path('design/revc-labels.json').write_text(json.dumps(dict(labels=labels), indent=2)+'\n')
print(json.dumps(dict(labels=len(labels), individualExpansionPinLabels=72)))
