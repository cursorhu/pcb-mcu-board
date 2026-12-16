import argparse
import importlib
import json
from pathlib import Path

from revc_floorplan_geometry import MIL


transaction = importlib.import_module('prepare-revc-controls-transaction')
path_audit = importlib.import_module('audit-revc-gpio-paths')
read, group, read_copper = transaction.read, transaction.group, transaction.read_copper


def require(condition, message):
    if not condition:
        raise SystemExit(message)


parser = argparse.ArgumentParser()
for name in ('state', 'model', 'baseline', 'can_model', 'can_session', 'lin_model', 'lin_session', 'layout', 'destination'):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
spec = read(Path('design/revc-bus-debug.json'))
board = read(Path('design/board-geometry.json'))
offset_x, offset_y = board['width'] / (2 * MIL), board['height'] / (2 * MIL)
baseline = group(read_copper(args.baseline.read_text()))
state, model = read(args.state)['value'], read(args.model)['value']
layout = read(args.layout)['value']
payload = dict(spec=spec, lines=[], vias=[], poses={}, baselineLines=[
    [line[key] for key in ('id', 'net', 'layer', 'x1', 'y1', 'x2', 'y2', 'width')] for line in state['lines']], baselineVias=[
    [via[key] for key in ('id', 'net', 'x', 'y', 'diameter', 'drill')] for via in state['vias']], baselineParts=[
    [part[key] for key in ('des', 'id', 'x', 'y', 'rot', 'layer')] for part in model['comps']])
metrics = {}
for ref, model_path, session in [('J14', args.can_model, args.can_session), ('J15', args.lin_model, args.lin_session)]:
    header = spec['headers'][ref]
    pose = next(part for part in read(model_path)['value']['comps'] if part['des'] == ref)
    require(pose['fp'] == spec['footprint'] and pose['layer'] == 1 and
            {pin['n']: pin['net'] for pin in pose['pins']} == header['pins'], f'Wrong {ref} footprint or pinout')
    payload['poses'][ref] = pose
    candidate = group(read_copper(session.read_text()))
    for net, endpoints in header['logicEndpoints'].items():
        old, new = baseline[0][net], candidate[0][net]
        require(not (old - new) and not (baseline[1][net] - candidate[1][net]), f'Original {net} copper changed')
        added = new - old
        added_vias = candidate[1][net] - baseline[1][net]
        require(added, f'No new copper for {net}')
        parts = [*model['comps'], pose]
        pins = {f'{part["des"]}.{pin["n"]}': pin for part in parts for pin in part['pins'] if pin['net'] == net}
        probe = next(name for name in pins if name.startswith(ref + '.'))
        point = lambda pair: ((pair[0] - offset_x) * MIL, (pair[1] - offset_y) * MIL)
        tracks = [(point(start), point(end), layer, width * MIL / 2) for layer, width, start, end in new.elements()]
        vias = [(point(center), .3048) for center in candidate[1][net].elements()]
        for start, end in [(endpoints[0], endpoints[1]), (endpoints[0], probe), (endpoints[1], probe)]:
            other_pins = [pin for name, pin in pins.items() if name not in (start, end)]
            require(path_audit.route_path(tracks, vias, [pins[start], pins[end], *other_pins]), f'{start} to {end} open')
        metrics[net] = dict(headerPin=probe, addedVias=sum(added_vias.values()), addedCopperMm=round(sum(
            ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** .5 * MIL
            for _, _, start, end in added.elements()), 3))
        payload['lines'].extend(dict(net=net, layer=layer, width=width, x1=start[0]-offset_x,
                                     y1=start[1]-offset_y, x2=end[0]-offset_x, y2=end[1]-offset_y)
                                for layer, width, start, end in sorted(added.elements()))
        payload['vias'].extend(dict(net=net, x=center[0]-offset_x, y=center[1]-offset_y)
                               for center in sorted(added_vias.elements()))

payload['moveSilk'] = []
for text, current_x, new_x, new_y in [('MOSI', 22.86, 21.25, 14.35), ('SCK', 22.86, 22.86, 17.35),
                                      ('4: 9-16V IN', 24.2, 24.15, -18),
                                      ('3: VSUP OUT', 24.2, 24.15, -19)]:
    matches = [label for label in layout['strings'] if label['layer'] == 3 and label['text'] == text and
               abs(label['x'] * MIL - current_x) < .02]
    require(len(matches) == 1, f'Missing silk {text}')
    payload['moveSilk'].append(dict(id=matches[0]['id'], text=text, x=new_x/MIL, y=new_y/MIL))
payload['addSilk'] = [dict(text=text, x=horizontal, y=vertical) for text, horizontal, vertical in [
    ('CAN DBG', 26.15, 17.0),
    ('TX G RX', payload['poses']['J14']['x'] * MIL, 14.0),
    ('LIN DBG', payload['poses']['J15']['x'] * MIL, -14.05),
    ('TX G RX', payload['poses']['J15']['x'] * MIL, -16.95),
]]
args.destination.mkdir(parents=True, exist_ok=True)
(args.destination / 'transaction.json').write_text(json.dumps(payload) + '\n')
(args.destination / 'model.json').write_text(json.dumps({'ok':True, 'value':{'comps':[
    *model['comps'], *payload['poses'].values()]}}) + '\n')
(args.destination / 'branches.json').write_text(json.dumps(metrics, indent=2) + '\n')
