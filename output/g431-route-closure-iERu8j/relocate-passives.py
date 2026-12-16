import json
import math
import sys
from pathlib import Path

source, dest, *poses = sys.argv[1:]
model = json.loads(Path(source).read_text())
parts = {part['des']: part for part in model['value']['comps']}
placement = {}
for pose in poses:
    reference, horizontal, vertical, heading = pose.split(',')
    part = parts[reference]
    horizontal, vertical, heading = float(horizontal) / .0254, float(vertical) / .0254, float(heading)
    angle = math.radians(heading - part['rot'])
    cosine, sine = math.cos(angle), math.sin(angle)
    for pin in part['pins']:
        relative_x, relative_y = pin['x'] - part['x'], pin['y'] - part['y']
        pin.update(x=relative_x * cosine - relative_y * sine + horizontal,
                   y=relative_x * sine + relative_y * cosine + vertical,
                   rotation=(pin['rotation'] + heading - part['rot']) % 360)
    part.update(x=horizontal, y=vertical, rot=heading)
    placement[reference] = dict(x=horizontal, y=vertical, rot=heading, layer=part['layer'])
Path(dest + '-model.json').write_text(json.dumps(model))
Path(dest + '-place.json').write_text(json.dumps(dict(place=placement), indent=2) + '\n')
