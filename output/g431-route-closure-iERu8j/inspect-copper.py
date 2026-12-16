import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box

model_path, state_path, dest, *scope = sys.argv[1:]
model = json.loads(Path(model_path).read_text())['value']['comps']
state = json.loads(Path(state_path).read_text())['value']
left, low, right, high = map(float, scope)
factor = 75
unit = .0254
palette = {'GND': '#1c9b79', 'VBUS_USB': '#ef5134', 'USB_VBUS_SENSE': '#f2bb1b', 'USB_RST_N': '#ed70ba', 'USB_ACTIVE': '#ad78e9', '+3V3': '#409aff', 'USB_3V3': '#22acd2', 'BUCK_SW': '#d98227', 'USB_DP': '#1bd2ef', 'USB_DM': '#1babc0', '': '#4d586c'}
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)


def pixel(horizontal, vertical):
    return ((horizontal - left) * factor, (high - vertical) * factor)


def draw_shape(draw, shape, color):
    draw.polygon([pixel(*point) for point in shape.exterior.coords], fill=color)


def pad_shape(pin):
    pad = pin['pad']
    if pad[0] == 'POLYGON':
        values = [value * unit for value in pad[1] if isinstance(value, (float, int))]
        return Polygon(list(zip(values[::2], values[1::2])))
    width, height = pad[1] * unit, pad[2] * unit
    if pad[0] == 'OVAL':
        stem = (width - height) / 2
        shape = LineString([(-stem, 0), (stem, 0)] if stem >= 0 else [(0, stem), (0, -stem)]).buffer(min(width, height) / 2)
    elif pad[0] == 'ELLIPSE':
        shape = scale(Point(0, 0).buffer(1), width / 2, height / 2)
    else:
        shape = box(-width / 2, -height / 2, width / 2, height / 2)
    return translate(rotate(shape, pin['rotation'], origin=(0, 0)), pin['x'] * unit, pin['y'] * unit)


size = (round((right - left) * factor), round((high - low) * factor))
combined = Image.new('RGB', (size[0] * 2, size[1]))
for index, layer in enumerate((1, 2)):
    image = Image.new('RGB', size, '#171b23')
    draw = ImageDraw.Draw(image)
    for horizontal in range(int(left), int(right) + 1):
        draw.line([pixel(horizontal, low), pixel(horizontal, high)], fill='#343947')
        draw.text(pixel(horizontal, high), str(horizontal), font=font)
    for vertical in range(int(low), int(high) + 1):
        draw.line([pixel(left, vertical), pixel(right, vertical)], fill='#343947')
        draw.text(pixel(left, vertical), str(vertical), font=font)
    for line in state['lines']:
        if line['layer'] == layer:
            shape = LineString([(line['x1'] * unit, line['y1'] * unit), (line['x2'] * unit, line['y2'] * unit)]).buffer(line['width'] * unit / 2)
            draw_shape(draw, shape, palette.get(line['net'], '#9097a4'))
    for part in model:
        for pin in part['pins']:
            if pin['layer'] in (layer, 12):
                draw_shape(draw, pad_shape(pin), palette.get(pin['net'], '#9097a4'))
                point = pixel(pin['x'] * unit, pin['y'] * unit)
                draw.text(point, f'{part["des"]}.{pin["n"]}', font=font, fill='white', anchor='mm')
    for via in state['vias']:
        shape = Point(via['x'] * unit, via['y'] * unit)
        draw_shape(draw, shape.buffer(via['diameter'] * unit / 2), palette.get(via['net'], '#9097a4'))
        draw_shape(draw, shape.buffer(via['drill'] * unit / 2), '#171b23')
    combined.paste(image, (index * size[0], 0))
combined.save(dest)
