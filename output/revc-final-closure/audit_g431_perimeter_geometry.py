import argparse
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box


def pad_shape(pin):
    specification = pin['pad']
    if specification[0] == 'POLYGON':
        commands = specification[1]
        if any(isinstance(value, str) and value != 'L' for value in commands):
            raise ValueError(f'Unsupported pad polygon: {pin["n"]}')
        values = [value * .0254 for value in commands if isinstance(value, (int, float))]
        return Polygon(list(zip(values[::2], values[1::2])))
    width, height = specification[1] * .0254, specification[2] * .0254
    if specification[0] == 'ELLIPSE':
        shape = scale(Point(0, 0).buffer(1, resolution=64), width / 2, height / 2)
    elif specification[0] in ['RECT', 'OVAL']:
        shape = box(-width / 2, -height / 2, width / 2, height / 2)
    else:
        raise ValueError(f'Unsupported pad shape: {specification[0]}')
    return translate(rotate(shape, pin['rotation'], origin=(0, 0)), pin['x'] * .0254, pin['y'] * .0254)


def body_shape(part, position):
    limits = [part['geometry']['bodyBBox']] + [pad['bbox'] for pad in part['geometry']['pads']]
    bounds = {key: operation(limit[key] for limit in limits)
              for key, operation in [('minX', min), ('minY', min), ('maxX', max), ('maxY', max)]}
    shape = box(bounds['minX'] * .0254, bounds['minY'] * .0254,
                bounds['maxX'] * .0254, bounds['maxY'] * .0254)
    if position['layer'] == 2:
        shape = scale(shape, yfact=-1, origin=(0, 0))
    return translate(rotate(shape, position['rot'], origin=(0, 0)), position['x'] * .0254, position['y'] * .0254)


def occupied_layers(part):
    if any(len(pad['layerIds']) > 2 for pad in part['geometry']['pads']):
        return {1, 2}
    return {part['layer']}


