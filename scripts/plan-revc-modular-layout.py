import copy
import itertools
import json
import math
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path('output/tools/python-deps').resolve()))
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree


root = Path('output/revc-58x46')
destination = root / 'modular'
destination.mkdir(parents=True, exist_ok=True)
model = json.loads((root / 'basic-model.json').read_text())
state = json.loads((root / 'basic-state.json').read_text())
parts = {part['des']: part for part in model['value']['comps']}
geometry = json.loads(Path('design/board-geometry.json').read_text())
mil = .0254
clearance = .158
outline = box(-geometry['width']/2, -geometry['height']/2, geometry['width']/2, geometry['height']/2)
mounts = [Point(*location).buffer(geometry['mountingKeepoutDiameter']/2) for location in geometry['mountingHoles']]
fixed = {'GND', 'VBUS_USB', 'USB_DP', 'USB_DM', 'USB_3V3', '+3V3', '+5V_SYS', '+5V_DUT', 'HSE_SRC', 'HSE_CLK', 'BUCK_SW',
         'VDDA_3V3', 'VREF_3V3', 'LIN_BUS', 'CAN_H', 'CAN_L', 'BUCK_PG', 'LIN_VSUP'}
reserved = {'R13', 'R14', 'R11', 'R12', 'R32', 'R33', 'U4', 'C17', 'C15'}
routable = {'USB_VBUS_SENSE', 'USB_ACTIVE', 'USB_RST_N', 'SPI_CS1', 'SPI_CS1_MCU', 'UART_TX', 'UART_TX_MCU',
            'MCU_CON_RX', 'MCU_CON_TX', 'CP_RX', 'CP_TX', 'GPIO_PC7', 'GPIO_PD7'}
objects = []
for line in state['value']['lines']:
    shape = LineString([(line[first]*mil, line[second]*mil) for first, second in [('x1','y1'),('x2','y2')]]).buffer(line['width']*mil/2)
    objects.append(('lines', line, shape, {line['layer']}))
for via in state['value']['vias']:
    shape = Point(via['x']*mil, via['y']*mil).buffer(via['diameter']*mil/2)
    objects.append(('vias', via, shape, {1, 2, 15, 16}))
index = STRtree([item[2] for item in objects])


def occupied(part):
    return {1, 2} if any(len(pad['layerIds']) > 2 for pad in part['geometry']['pads']) else {part['layer']}


def envelope(part):
    bounds = [part['geometry']['bodyBBox']] + [pad['bbox'] for pad in part['geometry']['pads']]
    left, right = min(bound['minX'] for bound in bounds), max(bound['maxX'] for bound in bounds)
    bottom, top = min(bound['minY'] for bound in bounds), max(bound['maxY'] for bound in bounds)
    if part['layer'] == 2:
        bottom, top = -top, -bottom
    shape = box(left*mil, bottom*mil, right*mil, top*mil)
    return translate(rotate(shape, part['rot'], origin=(0, 0)), part['x']*mil, part['y']*mil)


def pad_shape(pin):
    pad = pin['pad']
    if pad[0] == 'POLYGON':
        numbers = [value * mil for value in pad[1] if isinstance(value, (int, float))]
        return Polygon(list(zip(numbers[::2], numbers[1::2])))
    horizontal, vertical = pad[1]*mil/2, pad[2]*mil/2
    shape = (scale(Point(0, 0).buffer(1), horizontal, vertical) if pad[0] == 'ELLIPSE'
             else box(-horizontal, -vertical, horizontal, vertical))
    return translate(rotate(shape, pin['rotation'], origin=(0, 0)), pin['x']*mil, pin['y']*mil)


def relocated(part, horizontal, vertical, angle, layer):
    moved = copy.deepcopy(part)
    moved.update(x=horizontal/mil, y=vertical/mil, rot=angle, layer=layer)
    mirror = 1 if layer == part['layer'] else -1
    for pin in moved['pins']:
        local = rotate(Point(pin['x']-part['x'], pin['y']-part['y']), -part['rot'], origin=(0,0))
        final = rotate(Point(local.x, local.y*mirror), angle, origin=(0,0))
        if pin['pad'][0] == 'POLYGON':
            raise ValueError('Moved polygon pads require explicit coordinate transformation')
        pin.update(x=moved['x']+final.x, y=moved['y']+final.y, layer=layer,
                   rotation=(pin['rotation']-part['rot'])*mirror+angle)
    return moved


def sample(center, radius, pitch):
    return [center + step*pitch for step in range(-round(radius/pitch), round(radius/pitch)+1)]


shapes = {reference: envelope(part) for reference, part in parts.items() if reference not in reserved}
selected = {}
deletions = set()


def place(reference, horizontal, vertical, angles, layer, radius, escape=None):
    part = parts[reference]
    obstacles = [(name,shape) for name, shape in shapes.items() if layer in occupied(parts[name])]
    best = None
    rejected = Counter()
    for trial_x, trial_y, angle in itertools.product(sample(horizontal,radius,.2),sample(vertical,radius,.2),angles):
        moved = relocated(part, trial_x, trial_y, angle, layer)
        shape = envelope(moved)
        guard = shape.buffer(.12)
        mechanical = [name for name, obstacle in obstacles if guard.intersects(obstacle)]
        if not outline.buffer(-.3).covers(guard) or mechanical or any(guard.intersects(mount) for mount in mounts):
            rejected.update(mechanical or ['edge'])
            continue
        conflicts = set()
        cost = math.hypot(trial_x-horizontal,trial_y-vertical)
        pin_geometries = [(pin['net'],pad_shape(pin)) for pin in moved['pins']]
        if escape:
            source_reference, source_number, target_number = escape
            source = next(pin for pin in parts[source_reference]['pins'] if pin['n'] == source_number)
            target = next(pin for pin in moved['pins'] if pin['n'] == target_number)
            if abs(source['x'] - target['x'])*mil > .18:
                continue
            path = LineString([(source['x']*mil,source['y']*mil),(target['x']*mil,target['y']*mil)]).buffer(.077)
            peer_pads = [pad_shape(pin) for name, other in parts.items() if name not in reserved or name in selected
                         for pin in other['pins'] if pin['layer'] in (layer,12) and pin['net'] != source['net']]
            if any(path.distance(pad)<clearance for pad in peer_pads):
                rejected['escape pads'] += 1
                continue
            pin_geometries.append((source['net'],path))
        for net, pad in pin_geometries:
            for hit in index.query(pad.buffer(clearance)):
                kind, original, copper, layers = objects[hit]
                if original['net'] in routable and original['net'] != 'USB_ACTIVE' and not escape:
                    continue
                if (layer not in layers and kind != 'vias') or pad.distance(copper) >= (clearance if original['net'] != net else .055 if kind == 'vias' else 0):
                    continue
                if original['net'] in fixed:
                    rejected[original['net']] += 1
                    conflicts = None
                    break
                conflicts.add(int(hit))
            if conflicts is None:
                break
        if conflicts is None:
            continue
        cost += sum(1.2 if objects[hit][0]=='vias' else .4 for hit in conflicts - deletions)
        if best is None or cost < best[0]:
            best = (cost,moved,shape,conflicts)
    if best is None:
        raise SystemExit(f'No legal module position for {reference}: {rejected}')
    _, moved, shape, conflicts = best
    parts[reference] = moved
    shapes[reference] = shape
    selected[reference] = {key: moved[key] for key in ('x','y','layer')}
    selected[reference]['rot'] = moved['rot']
    deletions.update(conflicts)


place('R13', -10.45, 4.8, [90], 1, .8, ('U2','9','2'))
place('R14', -9.45, 4.8, [-90], 1, .8, ('U2','11','1'))
place('C15', -12.4, 4.9, [0,90,180,270], 1, 1.4)
place('R11', -12.8, 2.6, [0,90,180,270], 1, 1.6)
place('R12', -11.7, 1.0, [0,90,180,270], 1, 1.6)
place('U4', -10.1, 15.1, [0,180], 2, 1.2)
place('C17', -13.4, 15.1, [0,90], 2, 1.2)
place('R32', -17.4, -3.6, [0,90,180,270], 1, 1.2)
place('R33', -19.4, -5.4, [0,90,180,270], 1, 1.2)

model['value']['comps'] = list(parts.values())
(destination / 'planned-model.json').write_text(json.dumps(model))
(destination / 'placement.json').write_text(json.dumps(dict(place=selected), indent=2)+'\n')
displacements = {kind: [item for index,(object_kind,item,_,_) in enumerate(objects) if object_kind==kind and index in deletions]
                 for kind in ('lines','vias')}
(destination / 'displacements.json').write_text(json.dumps(displacements, indent=2)+'\n')
print(json.dumps(dict(place=selected, displacedNets=sorted({item['net'] for items in displacements.values() for item in items}),
                     displacedCopper=len(deletions)),indent=2))
