import math

from shapely.geometry import Point


def component_drill_envelopes(parts):
    for part in parts:
        pins = {pin['n']: pin for pin in part['pins']}
        for pad in part['geometry']['pads']:
            kind = pad.get('holeType')
            if kind not in ['ROUND', 'SLOT']:
                continue
            if kind == 'ROUND':
                radius = pad['holeDiameter'] * .0254 / 2
            else:
                radius = max(pad['slotSize'].values()) * .0254 / 2
            pin = pins[pad['padNumber']]
            if not math.isfinite(radius) or radius <= 0:
                raise ValueError('Invalid component drill dimensions')
            yield dict(reference=part['des'] + '.' + pad['padNumber'], kind=kind,
                       conservative=kind == 'SLOT',
                       shape=Point(pin['x'] * .0254, pin['y'] * .0254).buffer(radius, quad_segs=32))
