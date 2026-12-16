import argparse
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path


def disk_records(path):
    active = False
    records = defaultdict(dict)
    for line in path.read_text().splitlines():
        header, payload = line.split('||', 1)
        payload = payload.removesuffix('|')
        header = json.loads(header)
        kind = header['type']
        record = json.loads(payload) if payload else None
        if kind == 'DOCHEAD':
            active = record['docType'] == 'PCB' and record['uuid'] == 'd8438260eac7ffc6'
        identity = header.get('id')
        if active and identity:
            if record is None:
                records[kind].pop(identity, None)
            else:
                records[kind][identity] = record
    return records


def disk_pins(records, references):
    return {(references[component], number): record.get('padNet') or ''
            for identity, record in records['PAD_NET'].items()
            for _, component, number, _ in [json.loads(identity)]}


def references(records):
    return {value['parentId']: value['value'] for value in records['ATTR'].values() if value['key'] == 'Designator'}


parser = argparse.ArgumentParser()
parser.add_argument('board', type=Path)
parser.add_argument('baseline', type=Path)
parser.add_argument('working', type=Path)
parser.add_argument('report', type=Path)
args = parser.parse_args()
paths = [args.board, args.baseline]


def snapshot(name):
    path = args.working / name
    paths.append(path)
    payload = json.loads(path.read_text())
    if not payload['ok']:
        raise ValueError(f'Invalid native receipt: {name}')
    return payload['value']


def near(first, second):
    return math.isclose(first, second, abs_tol=.001)


records, old = disk_records(args.board), disk_records(args.baseline)
names, old_names = references(records), references(old)
model = snapshot('final-native-model.json')['comps']
state = snapshot('final-native-state.json')
erc = snapshot('native-erc.json')
connectivity = snapshot('final-native-connectivity.json')
netlist_path = args.working / 'native-netlist.json'
paths.append(netlist_path)
schematic = json.loads(netlist_path.read_text())['components']
sch_pins = {(part['props']['Designator'], number): pin['net'] or ''
            for part in schematic.values() for number, pin in part['pinInfoMap'].items()}
live_pins = {(part['des'], pin['n']): pin['net'] or '' for part in model for pin in part['pins']}
live_pose = {part['id']: (part['des'], part['layer'], part['x'], part['y'], part['rot'] % 360) for part in model}
disk_pose = {identity: (names[identity], value['layerId'], value['x'], value['y'], value['angle'] % 360)
             for identity, value in records['COMPONENT'].items()}
old_pose = {old_names[identity]: (value['layerId'], value['x'], value['y'], value['angle'] % 360)
            for identity, value in old['COMPONENT'].items()}
pose_differences = [identity for identity, pose in live_pose.items() if identity not in disk_pose or pose[:2] != disk_pose[identity][:2]
                    or any(not near(first, second) for first, second in zip(pose[2:], disk_pose[identity][2:]))]
moved = sorted(pose[0] for pose in disk_pose.values() if any(not near(first, second) for first, second in zip(pose[1:], old_pose[pose[0]])))


def copper_matches(kind, objects, mapping):
    files = {identity: entry for identity, entry in records[kind].items() if kind != 'LINE' or entry['layerId'] in [1, 2, 15, 16]}
    return set(files) <= {entry['id'] for entry in objects} and all(entry['id'] in files and
        files[entry['id']]['netName'] == entry['net'] and all(near(files[entry['id']][field], entry[key]) for field, key in mapping.items())
        for entry in objects)


live_line_ids = {track['id'] for track in state['lines']}
disk_only_lines = [dict(id=identity, net=value['netName'], layer=value['layerId'], width=value['width'],
                        x1=value['startX'], y1=value['startY'], x2=value['endX'], y2=value['endY'])
                   for identity, value in records['LINE'].items()
                   if value['layerId'] in [1, 2, 15, 16] and identity not in live_line_ids]
maximum_disk_only_mil = max((math.hypot(line['x1']-line['x2'], line['y1']-line['y2']) for line in disk_only_lines), default=0)
all_lines = state['lines'] + disk_only_lines
rules_path = Path('design/revc-inner2-routing-allowlist.json')
allowed = set(json.loads(rules_path.read_text())['approvedNets'])
paths.append(rules_path)
checks = dict(
    placement=len(live_pose) == len(disk_pose) == 100 and not pose_differences and len(moved) == 61,
    pin_net=len(live_pins) == 462 and sch_pins == live_pins == disk_pins(records, names) == disk_pins(old, old_names),
    erc=erc['passed'] and not erc['violations'],
    native_drc=state['drc']['totalCount'] == state['drc']['failedItems'] == 0 and not state['drc']['violations'],
    zero_ratlines=not connectivity['ratlines'],
    native_tracks=copper_matches('LINE', all_lines, dict(layerId='layer', startX='x1', startY='y1', endX='x2', endY='y2', width='width')) and not state['arcs'],
    disk_only_track_fragments=maximum_disk_only_mil <= .11,
    native_vias=copper_matches('VIA', state['vias'], dict(centerX='x', centerY='y', viaDiameter='diameter', holeDiameter='drill')) and
    all(near(via['diameter'], 24) and near(via['drill'], 12) for via in state['vias']),
    layer_policy=[item['layerId'] for item in state['stackup']['layers'] if item['kind'] == 'copper'] == [1, 15, 16, 2] and
    not any(line['layer'] == 15 for line in all_lines) and {line['net'] for line in all_lines if line['layer'] == 16} <= allowed,
)
report = dict(passed=all(checks.values()), checks=checks, componentCount=len(model), padCount=len(live_pins),
              moved=moved, poseDifferences=pose_differences, tracks=len(all_lines), vias=len(state['vias']),
              diskOnlyTrackFragments=len(disk_only_lines), maximumDiskOnlyTrackMm=maximum_disk_only_mil*.0254,
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths})
args.report.write_text(json.dumps(report, indent=2) + '\n')
if report['passed']:
    (args.working / 'final-disk-inclusive-state.json').write_text(json.dumps(dict(ok=True, value=dict(state, lines=all_lines))) + '\n')
print(json.dumps(checks, indent=2))
raise SystemExit(not report['passed'])
