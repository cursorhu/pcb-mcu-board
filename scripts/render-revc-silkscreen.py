import argparse
import json
import math
import re
import zipfile
from pathlib import Path

from revc_floorplan_geometry import pad_shape


def strokes(text):
    widths = {int(index): float(width) for index, width in re.findall(r'%ADD(\d+)C,([\d.]+)\*%', text)}
    aperture = None
    current = None
    region = None
    shapes = []
    for line in text.splitlines():
        if selection := re.fullmatch(r'(?:G54)?D(\d+)\*', line):
            aperture = int(selection[1])
        elif line == 'G36*':
            region = []
        elif line == 'G37*':
            shapes.append(f'<path d="{" ".join(region)} Z" fill="#f1f5f9"/>')
            region = None
        elif entry := re.fullmatch(r'G0([123])X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([12])\*', line):
            mode, horizontal, vertical, offset_x, offset_y, operation = entry.groups()
            point = (int(horizontal)/100000, int(vertical)/100000)
            if operation == '2':
                if region is not None:
                    region.append(f'M {point[0]} {point[1]}')
            else:
                if mode == '1':
                    command = f'L {point[0]} {point[1]}'
                else:
                    dx, dy = int(offset_x)/100000, int(offset_y)/100000
                    radius = math.hypot(dx, dy)
                    center = (current[0]+dx, current[1]+dy)
                    first = math.atan2(-dy, -dx)
                    last = math.atan2(point[1]-center[1], point[0]-center[0])
                    ccw = mode == '3'
                    angle = (last-first if ccw else first-last) % (2*math.pi)
                    command = f'A {radius:.5f} {radius:.5f} 0 {int(angle>math.pi)} {int(ccw)} {point[0]} {point[1]}'
                if region is not None:
                    region.append(command)
                else:
                    shapes.append(f'<path d="M {current[0]} {current[1]} {command}" stroke="#f1f5f9" stroke-width="{widths[aperture]}" stroke-linecap="round" fill="none"/>')
            current = point
        elif re.search(r'D0[123]\*$', line):
            raise ValueError(f'Unsupported silk draw command: {line}')
    return shapes


parser = argparse.ArgumentParser()
parser.add_argument('cam', type=Path)
parser.add_argument('model', type=Path)
parser.add_argument('destination', type=Path)
args = parser.parse_args()
model = json.loads(args.model.read_text())['value']['comps']
mechanical = json.loads(Path('design/board-geometry.json').read_text())
width, height, corner = mechanical['width']/2, mechanical['height']/2, mechanical['chamfer']
outline = [(-width+corner,-height), (width-corner,-height), (width,-height+corner), (width,height-corner),
           (width-corner,height), (-width+corner,height), (-width,height-corner), (-width,-height+corner)]


def polygon(points, color):
    coordinates = ' '.join(f'{horizontal:.5f},{vertical:.5f}' for horizontal, vertical in points)
    return f'<polygon points="{coordinates}" fill="{color}"/>'


svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="700" viewBox="0 0 1600 700">',
       '<rect width="1600" height="700" fill="#e2e8f0"/>']
with zipfile.ZipFile(args.cam) as archive:
    for layer, center, name, title in [(1, 405, 'Gerber_TopSilkscreenLayer.GTO', 'Top'),
                                       (2, 1195, 'Gerber_BottomSilkscreenLayer.GBO', 'Bottom (as viewed)')]:
        svg.append(f'<text x="{center}" y="30" text-anchor="middle" fill="#0f172a" font-family="sans-serif" font-size="20">RevC — {title} silkscreen</text>')
        svg.append(f'<g transform="translate({center},345) scale({12 if layer == 1 else -12},-12)">')
        svg.append(polygon(outline, '#114b43'))
        for component in model:
            for pin in component['pins']:
                if pin['layer'] in (layer, 12):
                    svg.append(polygon(pad_shape(pin).exterior.coords, '#bb9f59'))
        for horizontal, vertical in mechanical['mountingHoles']:
            svg.append(f'<circle cx="{horizontal}" cy="{vertical}" r="{mechanical["mountingHoleDiameter"]/2}" fill="#e2e8f0"/>')
        svg.extend(strokes(archive.read(name).decode()))
        svg.append('</g>')
svg.append('<text x="805" y="665" text-anchor="middle" fill="#334155" font-family="sans-serif" font-size="16">Gerber silkscreen over native pad geometry — CAM/assembly review</text></svg>')
args.destination.write_text('\n'.join(svg) + '\n')
