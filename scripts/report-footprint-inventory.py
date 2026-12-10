import collections
import hashlib
import json
from pathlib import Path


parts = json.loads(Path('reports/pcb-pad-audit.json').read_text())['value']['parts']
schematic = json.loads(Path('output/review/native-netlist.json').read_text())['components']
props = {part['props']['Designator']: part['props'] for part in schematic.values()}
groups = collections.defaultdict(list)
for part in parts:
    groups[part['footprint']['uuid']].append(part)
inventory = []
for footprint, members in groups.items():
    representative = members[0]
    inventory.append({
        'footprintUuid': footprint,
        'name': representative['footprint']['name'],
        'references': sorted(member['ref'] for member in members),
        'mpns': sorted({props[member['ref']]['Manufacturer Part'] for member in members}),
        'supplierParts': sorted({props[member['ref']]['Supplier Part'] for member in members}),
        'padCountPerComponent': len(representative['pins']),
        'padShapesMm': sorted({json.dumps([pin['pad'][0], *[round(value * 0.0254, 4) for value in pin['pad'][1:3]]]) for pin in representative['pins'] if pin['pad'][0] != 'POLYGON'}),
        'datasheetMechanicalQualification': 'pending',
        'pinOneOrientationReview': 'pending_human'
    })
sources = ['docs/evidence/stm32g474-ds12288.pdf', 'docs/evidence/cp2102n.pdf', 'docs/evidence/tps62162.pdf']
core_checks = []
for part in parts:
    if part['ref'] not in ['U1', 'U2', 'U6']:
        continue
    failures = []
    normal_mm = {'U1': 7.75, 'U2': 2.4, 'U6': 0.95}[part['ref']]
    long_mm = {'U1': 1.2, 'U2': 0.95, 'U6': 0.5}[part['ref']]
    short_mm = 0.25 if part['ref'] == 'U6' else 0.3
    for pin in part['pins']:
        if part['ref'] == 'U2' and pin['number'] == '29':
            continue
        if part['ref'] == 'U6' and pin['number'] == '9':
            continue
        dx, dy = [(pin[axis] - part[axis]) * 0.0254 for axis in ['x', 'y']]
        dimensions = sorted(value * 0.0254 for value in pin['pad'][1:3])
        if pin['pad'][0] != 'RECT' or abs(dimensions[0] - short_mm) > 0.002 or abs(dimensions[1] - long_mm) > 0.002 or abs(max(abs(dx), abs(dy)) - normal_mm) > 0.002:
            failures.append(pin['number'])
    core_checks.append({'reference': part['ref'], 'passed': not failures, 'failedPins': failures,
                        'requiredLongPadMm': long_mm, 'requiredShortPadMm': short_mm, 'requiredNormalOffsetMm': normal_mm,
                        'implementation': 'Native PCB component pad overrides', 'scope': 'pad dimensions and row centers'})
report = {
    'date': '2026-12-10',
    'components': len(parts),
    'uniqueFootprints': len(groups),
    'inventory': inventory,
    'sources': {path: hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in sources},
    'coreLandPatternChecks': core_checks,
    'openFindings': [
        {'reference': 'U1', 'source': 'DS12288 Rev4 Figure72 p222',
         'requiredAction': 'Complete human pin-one/body/assembly review. Native pad size and row offsets are audited separately.'},
        {'reference': 'U2', 'source': 'CP2102N Rev1.5 Table6.2 p35 and notes p36', 'sourceEpMm': [3.35, 3.35], 'nativeEpMm': [3.3503, 3.3503],
         'requiredAction': 'Gerber NSMD and four-window geometry audited in manufacturing report. Confirm actual 0.125mm stencil, assembly process and human orientation review.'},
        {'reference': 'U6', 'source': 'TPS62162 SLVSAM2E DSG0008A land pattern', 'sourceEpMm': [0.9, 1.6], 'nativeEpMm': [0.8992, 1.6002],
         'requiredAction': 'Pad dimensions, two-window paste geometry and absence of via drills in EP audited separately. Confirm actual stencil/process, thermal performance, orientation and effective output capacitance.'}
    ],
    'fabricationRelease': 'pending',
    'visualReview': 'not_performed_human_required'
}
Path('reports/footprint-qualification-inventory.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'components': len(parts), 'footprints': len(groups), 'openFindings': len(report['openFindings'])}))
raise SystemExit(any(not check['passed'] for check in core_checks))
