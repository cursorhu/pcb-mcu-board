import collections
import hashlib
import json
from pathlib import Path


root = Path('output/easyeda-pro/mcu-peripheral-test-board')
pcb = root / 'pcb/MCU Peripheral Board RevA.epcb2'
parts = json.loads(Path('reports/pcb-pad-audit.json').read_text())['value']['parts']
targets = {part['footprint']['uuid']: part['ref'] for part in parts if part['ref'] in ['U1', 'U2', 'U6']}
copies = collections.defaultdict(list)
for source in [pcb, *sorted(root.rglob('*.esch2'))]:
    active = None
    for line in source.read_text().splitlines():
        header, separator, body = line.partition('||')
        if not separator or not body.strip().startswith('{'):
            continue
        header = json.loads(header)
        body = json.JSONDecoder().raw_decode(body)[0]
        if header['type'] == 'DOCHEAD':
            reference = targets.get(body.get('uuid'))
            active = {'file': str(source), 'geometry': [], 'pads': 0, 'pasteRegions': 0} if reference else None
            if active is not None:
                copies[reference].append(active)
        if active is not None and (header['type'] == 'PAD' or (header['type'] == 'FILL' and body.get('layerId') == 7)):
            active['pads'] += header['type'] == 'PAD'
            active['pasteRegions'] += header['type'] == 'FILL'
            active['geometry'].append([header['type'], header['id'], {key: value for key, value in body.items() if key != 'zIndex'}])
issues = []
for reference, expected_pads, expected_paste in [('U1', 100, 0), ('U2', 29, 32), ('U6', 9, 10)]:
    instances = copies[reference]
    if len(instances) < 2:
        issues.append({'reference': reference, 'issue': 'PCB_and_schematic_copies_required'})
    for instance in instances:
        geometry = instance.pop('geometry')
        instance['geometrySha256'] = hashlib.sha256(json.dumps(sorted(geometry), sort_keys=True).encode()).hexdigest()
        if (instance['pads'], instance['pasteRegions']) != (expected_pads, expected_paste):
            issues.append({'reference': reference, 'file': instance['file'], 'issue': 'pad_or_paste_count'})
    if len({instance['geometrySha256'] for instance in instances}) != 1:
        issues.append({'reference': reference, 'issue': 'embedded_geometry_mismatch'})
result = {'date': '2026-12-10', 'passed': not issues, 'issues': issues, 'copies': copies,
          'scope': 'Embedded PAD and top-paste FILL identity and geometry across native PCB and schematic copies; zIndex excluded'}
Path('reports/embedded-footprint-audit.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'passed': result['passed'], 'issues': issues, 'copies': {key: len(value) for key, value in copies.items()}}))
raise SystemExit(bool(issues))
