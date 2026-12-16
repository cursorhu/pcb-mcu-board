import argparse
import json
import math
from pathlib import Path

from revc_floorplan_geometry import MIL, Point, pad_shape


def main():
    parser = argparse.ArgumentParser(description='Extend old terminal traces into the smaller RevC header annuli.')
    for name in ('state', 'connectivity', 'model', 'patch', 'candidate_state'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--reinforce', action='append', default=[])
    args = parser.parse_args()
    state, connectivity, model = (json.loads(path.read_text())['value'] for path in (args.state, args.connectivity, args.model))
    pads = {(part['des'], pad['n']): pad for part in model['comps'] if part['des'] in {'J11', 'J12'} for pad in part['pins']}
    entries = {pad['id']: pad for pad in connectivity['pins'] if (pad['reference'], pad['pin']) in pads}
    lines = {line['id']: line for line in state['lines']}
    if not connectivity['ratlines'] or any(item['errorType'] != 'No Connection' for item in state['drc']['violations']):
        raise ValueError('Unexpected staged DRC state')
    terminals = [{**ratline, 'pending': True} for ratline in connectivity['ratlines']]
    for net in args.reinforce:
        matches = [entry for entry in entries.values() if entry['net'] == net]
        if len(matches) != 1 or any(terminal['net'] == net for terminal in terminals):
            raise ValueError(f'Expected one connected header pin on {net}')
        entry = matches[0]
        pad = pads[(entry['reference'], entry['pin'])]
        center = (pad['x'], pad['y'])
        closest = min((line for line in lines.values() if line['net'] == net), key=lambda line:
                      min(math.dist(center, (line[f'x{end}'], line[f'y{end}'])) for end in (1, 2)))
        if not .86 <= min(math.dist(center, (closest[f'x{end}'], closest[f'y{end}'])) for end in (1, 2)) * MIL < .90:
            raise ValueError(f'Not a marginal pad contact: {net}')
        terminals.append(dict(net=net, startId=entry['id'], endId=closest['id'], pending=False))
    patches = []
    for ratline in terminals:
        endpoints = {ratline['startId'], ratline['endId']}
        if len(endpoints & entries.keys()) != 1 or len(endpoints & lines.keys()) != 1:
            raise ValueError(f'Not an isolated header terminal: {ratline}')
        entry = entries[next(iter(endpoints & entries.keys()))]
        line = lines[next(iter(endpoints & lines.keys()))]
        pad = pads[(entry['reference'], entry['pin'])]
        if line['net'] != pad['net'] or line['net'] != ratline['net'] or line['layer'] not in (1, 2, 16):
            raise ValueError(f'Unexpected net or layer: {ratline}')
        center = (pad['x'], pad['y'])
        end, far = sorted(((line['x1'], line['y1']), (line['x2'], line['y2'])), key=lambda point: math.dist(center, point))
        distance = math.dist(end, far)
        if not distance or math.dist(center, end) * MIL > 1:
            raise ValueError(f'Not a local approach trace: {ratline}')
        inner = pad_shape(pad).buffer(-.10)
        for span in (.22, .26, .30, .34, .38):
            target = tuple(close + (close-away) * span / (distance * MIL) for close, away in zip(end, far))
            if inner.covers(Point(*(coord * MIL for coord in target))):
                break
        else:
            raise ValueError(f'Cannot extend collinearly into {entry["reference"]}.{entry["pin"]}')
        patches.append(dict(padId=entry['id'], trace=line, pending=ratline['pending'], x1=end[0], y1=end[1], x2=target[0], y2=target[1]))

    args.patch.write_text(json.dumps(dict(extensions=patches)) + '\n')
    for index, patch in enumerate(patches):
        state['lines'].append({**patch['trace'], 'id': f'extension-{index}', **{key: patch[key] for key in ('x1', 'y1', 'x2', 'y2')}})
    args.candidate_state.write_text(json.dumps(dict(ok=True, value=state)) + '\n')


if __name__ == '__main__':
    main()
