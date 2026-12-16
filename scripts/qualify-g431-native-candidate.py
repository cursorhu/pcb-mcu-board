import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def native(path):
    result = read(path)
    if not result.get('ok'):
        raise ValueError(f'Native call failed: {path}')
    return result['value']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified_sources(report, *paths):
    sources = {Path(name).resolve(): value for name, value in report['sourceHashes'].items()}
    return all(sources.get(path.resolve()) == digest(path) for path in paths)


def copper(state):
    tracks = Counter((line['net'], line['layer'], line['width'],
                      *sorted((line[f'x{endpoint}'], line[f'y{endpoint}']) for endpoint in (1, 2)))
                     for line in state['lines'])
    vias = Counter((via['net'], via['x'], via['y'], via['diameter'], via['drill']) for via in state['vias'])
    return tracks, vias


def poses(model):
    return {part['des']: (part['fp'], part['layer'], part['x'], part['y'], part['rot']) for part in model['comps']}


def pin_nets(model):
    return {part['des']: Counter((pin['n'], pin['net']) for pin in part['pins']) for part in model['comps']}


def open_nets(result):
    rats = result['ratlines']
    if result['ratlineState'] != 'active':
        raise ValueError(f'Unexpected native ratline state: {result["ratlineState"]!r}')
    if len({rat['primitiveId'] for rat in rats}) != len(rats):
        raise ValueError('Duplicate native ratline IDs')
    return Counter(rat['net'] for rat in rats)


def via_spans(state):
    return {(via['net'], via['x'], via['y']) for via in state['vias']}


parser = argparse.ArgumentParser()
for name in ('baseline-state', 'baseline-model', 'baseline-rats', 'state', 'model', 'board', 'rats', 'layout',
             'session', 'geometry', 'vias', 'usb', 'routing', 'out'):
    parser.add_argument(f'--{name}', required=True, type=Path)
parser.add_argument('--allow-net', action='append', default=[])
parser.add_argument('--allow-move', action='append', default=[])
parser.add_argument('--require-closed', action='store_true')
args = parser.parse_args()

baseline, candidate = native(args.baseline_state), native(args.state)
original_model, model = native(args.baseline_model), native(args.model)
old_open, new_open = open_nets(native(args.baseline_rats)), open_nets(native(args.rats))
before, after = poses(original_model), poses(model)
moved = {ref for ref in before.keys() | after.keys() if before.get(ref) != after.get(ref)}
changed_nets = {item[0] for old, new in zip(copper(baseline), copper(candidate)) for item in (old - new) + (new - old)}
violations = Counter(item['errorType'] for item in candidate['drc']['violations'])
session_receipt = args.session.with_suffix('.json')
session = read(session_receipt)
layout, geometry, vias, usb, routing = (read(path) for path in (args.layout, args.geometry, args.vias, args.usb, args.routing))
checks = {
    'layout': layout['passed'] and verified_sources(layout, args.board, args.model, args.state),
    'native_geometry': geometry['passed'] and verified_sources(geometry, args.session, args.model, args.state, args.board),
    'native_drills': vias['passed'] and verified_sources(vias, args.session, args.model),
    'native_usb': usb['passed'] and usb['nativeDrcVerified'] and verified_sources(usb, args.model, args.state),
    'critical_copper_kelvin_and_power': set(routing['issues']) <= {'native_drc_zero'}
    and verified_sources(routing, args.model, args.state),
    'session_from_unmodified_native_copper': session['sha256'] == digest(args.session)
    and verified_sources(session, args.state) and not session['options']['replace_net'] and not session['options']['select_net'],
    'native_drc': not candidate['drc']['failedItems'] and not (violations.keys() - {'No Connection'}),
    'native_drc_connectivity': violations['No Connection'] < sum(item['errorType'] == 'No Connection'
                                                              for item in baseline['drc']['violations'])
    and bool(violations['No Connection']) == bool(new_open),
    'connectivity_improved_without_transferring_defects': not (new_open - old_open) and bool(old_open - new_open),
    'all_connections_closed_if_required': not args.require_closed or not new_open,
    'rules_stackup_regions_and_pours_unchanged': all(baseline[key] == candidate[key]
                                                    for key in ('rules', 'netRules', 'netClasses', 'stackup', 'regions', 'pours')),
    'only_scoped_copper_changes': not (changed_nets - set(args.allow_net)) and baseline['arcs'] == candidate['arcs'],
    'only_scoped_placement_changes': not (moved - set(args.allow_move))
    and {ref: pose[0] for ref, pose in before.items()} == {ref: pose[0] for ref, pose in after.items()},
    'pin_nets_unchanged': pin_nets(original_model) == pin_nets(model),
    'ground_only_inner1': all(line['net'] == 'GND' for line in candidate['lines'] if line['layer'] == 15),
    'usb_data_via_locations_unchanged': {via for via in via_spans(baseline) if via[0] in ('USB_DP', 'USB_DM')}
    == {via for via in via_spans(candidate) if via[0] in ('USB_DP', 'USB_DM')},
    'ordinary_through_vias': all(abs(via['diameter'] - 24) < .01 and abs(via['drill'] - 12) < .01
                                 for via in candidate['vias']),
    'rebuild_and_save': candidate['persist']['ok'] and candidate['rebuiltPourCount'] > 0
    and all(fill['fillCount'] > 0 for fill in candidate['pouredFillCounts'])
    and {(fill['name'], fill['net'], fill['layer']) for fill in candidate['pouredFillCounts']}
    == {(fill['name'], fill['net'], fill['layer']) for fill in baseline['pouredFillCounts']},
}
report = dict(passed=all(checks.values()), checks=checks, beforeRatlines=dict(old_open), afterRatlines=dict(new_open),
              nativeDrcCounts=dict(violations), changedNets=sorted(changed_nets), moved=sorted(moved),
              fabricationReleased=False, sourceHashes={str(path): digest(path) for path in
                  [*(item for key, item in vars(args).items() if key != 'out' and isinstance(item, Path)), session_receipt]})
args.out.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({key: value for key, value in report.items() if key != 'sourceHashes'}, indent=2))
raise SystemExit(not report['passed'])
