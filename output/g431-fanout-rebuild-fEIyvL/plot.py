import json
import sys
from pathlib import Path

model, state, destination, *bounds = sys.argv[1:]
x0, y0, x1, y1 = map(float, bounds)
mil = .0254
model = json.loads(Path(model).read_text())['value']['comps']
state = json.loads(Path(state).read_text())['value']
parts = []
color = {'GND':'#16a383', '+3V3':'#4099ff', 'BUCK_SW':'#e59a3e', 'VBUS_USB':'#ef5941', 'USB_3V3':'#f0ba2b'}

for idx, layer in enumerate([1, 2]):
    width, height = x1-x0, y1-y0
    parts.append(f'<svg x="{idx*width}" y="0" width="{width}" height="{height}" viewBox="{x0} {-y1} {width} {height}">')
    parts.append(f'<rect x="{x0}" y="{-y1}" width="{width}" height="{height}" fill="#151b26"/>')
    for x in range(int(x0), int(x1)+1):
        parts.append(f'<path d="M{x} {-y1}V{-y0}" stroke="#425060" stroke-width=".013"/>')
        parts.append(f'<text x="{x+.01}" y="{-y1+.14}" fill="white" font-family="sans-serif" font-size=".13">{x}</text>')
    for y in range(int(y0), int(y1)+1):
        parts.append(f'<path d="M{x0} {-y}H{x1}" stroke="#425060" stroke-width=".013"/>')
        parts.append(f'<text x="{x0+.01}" y="{-y-.01}" fill="white" font-family="sans-serif" font-size=".13">{y}</text>')
    for part in model:
        if part['layer'] != layer:
            continue
        box = part['geometry']['bodyBBox']
        y_start = box['minY'] if layer == 2 else -box['maxY']
        transform = f'translate({part["x"]*mil} {-part["y"]*mil}) rotate({-part["rot"]})'
        parts.append(f'<rect x="{box["minX"]*mil}" y="{y_start*mil}" width="{(box["maxX"]-box["minX"])*mil}" height="{(box["maxY"]-box["minY"])*mil}" transform="{transform}" fill="none" stroke="#667589" stroke-width=".025"/>')
    for line in state['lines']:
        if line['layer'] == layer:
            coords = ' '.join(f'{line[f"x{end}"]*mil},{-line[f"y{end}"]*mil}' for end in (1,2))
            parts.append(f'<polyline points="{coords}" stroke="{color.get(line["net"], "#929aaa")}" stroke-width="{line["width"]*mil}" stroke-linecap="round"/>')
    for part in model:
        for pin in part['pins']:
            if pin['layer'] not in (layer,12):
                continue
            pad = pin['pad']
            fill = color.get(pin['net'], '#929aaa' if pin['net'] else '#495469')
            if pad[0] == 'POLYGON':
                coords = [value for value in pad[1] if isinstance(value,(int,float))]
                points = ' '.join(f'{x*mil},{-y*mil}' for x,y in zip(coords[::2],coords[1::2]))
                parts.append(f'<polygon points="{points}" fill="{fill}"/>')
            else:
                x,y = pin['x']*mil,-pin['y']*mil
                w,h = pad[1]*mil,pad[2]*mil
                radius = 0 if pad[0]=='RECT' else min(w,h)/2
                parts.append(f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{radius}" transform="translate({x} {y}) rotate({-pin["rotation"]})" fill="{fill}"/>')
            parts.append(f'<text x="{pin["x"]*mil}" y="{-pin["y"]*mil+.03}" fill="white" text-anchor="middle" font-family="sans-serif" font-size=".13">{part["des"]}.{pin["n"]}</text>')
    for via in state['vias']:
        parts.append(f'<circle cx="{via["x"]*mil}" cy="{-via["y"]*mil}" r=".227" fill="#151b26" stroke="{color.get(via["net"],"#929aaa")}" stroke-width=".1524"/>')
    parts.append('</svg>')
Path(destination).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width*150}" height="{height*75}" viewBox="0 0 {width*2} {height}">' + ''.join(parts) + '</svg>')
