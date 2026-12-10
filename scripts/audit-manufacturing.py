import collections
import csv
import hashlib
import io
import json
import math
import re
import zipfile
from pathlib import Path

from gerber_u2_guard import qualify_u2_layers, qualify_u6_paste


root = Path('output/manufacturing-review')
prefix = 'MCU_RevB_REVIEW_ONLY'
state = json.loads(Path('reports/pcb-state-routed.json').read_text())['value']
placement = json.loads(Path('design/placement.json').read_text())['place']
parts = json.loads(Path('output/review/native-netlist.json').read_text())['components']
expected = {part['props']['Designator']: part for part in parts.values()}
issues = []
checks = {}


def check(name, passed, details):
    checks[name] = {'passed': bool(passed), 'details': details}
    if not passed:
        issues.append(name)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def table(suffix):
    path = root / f'{prefix}_{suffix}.csv'
    text = path.read_text(encoding='utf-16')
    rows = list(csv.DictReader(io.StringIO(text), delimiter='\t'))
    destination = root / f'{prefix}_{suffix}_UTF8.csv'
    with destination.open('w', newline='', encoding='utf-8-sig') as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return rows


bom = table('BOM')
cpl = table('CPL')
bom_refs = []
ordering = []
for row in bom:
    references = [reference.strip() for reference in row['Designator'].split(',')]
    bom_refs.extend(references)
    if int(row['Quantity']) != len(references):
        ordering.append({'references': references, 'issue': 'quantity'})
    for reference in references:
        props = expected[reference]['props']
        if row['Manufacturer Part'] != props.get('Manufacturer Part') or row['Supplier Part'] != props.get('Supplier Part'):
            ordering.append({'reference': reference, 'issue': 'MPN_supplier_mismatch'})
check('bom_inventory_quantity_mpn', collections.Counter(bom_refs) == collections.Counter(expected.keys()) and not ordering,
      {'designators': len(bom_refs), 'groups': len(bom), 'issues': ordering})
cpl_issues = []
for row in cpl:
    reference = row['Designator']
    target = placement[reference]
    for column, key in [('Ref X', 'x'), ('Ref Y', 'y')]:
        actual = float(row[column].removesuffix('mm'))
        if abs(actual - target[key] * 0.0254) > 0.002:
            cpl_issues.append({'reference': reference, 'column': column, 'actual': actual})
    if (float(row['Rotation']) - target['rot']) % 360 or row['Layer'] != 'T':
        cpl_issues.append({'reference': reference, 'issue': 'rotation_layer'})
check('cpl_inventory_origin_rotation', collections.Counter(row['Designator'] for row in cpl) == collections.Counter(expected.keys()) and not cpl_issues,
      {'designators': len(cpl), 'issues': cpl_issues})


def drill(text):
    tools = {int(tool): float(diameter) for tool, diameter in re.findall(r'^T(\d+)C([\d.]+)$', text, re.M)}
    active = None
    holes = []
    slots = []
    for line in text.splitlines():
        if re.fullmatch(r'T\d+', line):
            active = int(line[1:])
        match = re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)', line)
        if match:
            holes.append((float(match[1]), float(match[2]), tools[active]))
        elif 'G85' in line:
            slots.append(line)
    return {'toolsMm': tools, 'holes': holes, 'slots': slots}


archive = root / f'{prefix}_Gerber.zip'
with zipfile.ZipFile(archive) as source:
    check('zip_crc', source.testzip() is None, source.namelist())
    required = ['Gerber_TopLayer.GTL', 'Gerber_InnerLayer1.G1', 'Gerber_InnerLayer2.G2', 'Gerber_BottomLayer.GBL',
                'Gerber_TopSolderMaskLayer.GTS', 'Gerber_BottomSolderMaskLayer.GBS', 'Gerber_TopSilkscreenLayer.GTO',
                'Gerber_BottomSilkscreenLayer.GBO', 'Gerber_TopPasteMaskLayer.GTP', 'Gerber_BoardOutlineLayer.GKO',
                'Drill_PTH_Through.DRL', 'Drill_NPTH_Through.DRL', 'Drill_PTH_Through_Via.DRL']
    check('required_manufacturing_layers', set(required).issubset(source.namelist()), required)
    member_hashes = {member: hashlib.sha256(source.read(member)).hexdigest() for member in source.namelist()}
    gerbers = {}
    for member in required:
        if not member.startswith('Gerber_'):
            continue
        text = source.read(member).decode('utf-8')
        gerbers[member] = {'mm': '%MOMM*%' in text, 'absolute45': '%FSLAX45Y45*%' in text, 'terminated': 'M02*' in text,
                           'regions': text.count('G36*'), 'flashes': len(re.findall(r'D03\*', text))}
    check('gerber_format_headers', all(item['mm'] and item['absolute45'] and item['terminated'] for item in gerbers.values()), gerbers)
    u2_layers = qualify_u2_layers(source.read('Gerber_TopPasteMaskLayer.GTP').decode(),
                                 source.read('Gerber_TopSolderMaskLayer.GTS').decode())
    for name, details in u2_layers.items():
        check(name, details['passed'], details)
    u6_paste = qualify_u6_paste(source.read('Gerber_TopPasteMaskLayer.GTP').decode())
    check('u6_wson8_paste_geometry', u6_paste['passed'], u6_paste)
    ep_holes = []
    for via in state['vias']:
        horizontal, vertical = via['x'] * 0.0254, via['y'] * 0.0254
        distance = math.hypot(max(abs(horizontal + 19) - 0.45, 0), max(abs(vertical - 27) - 0.8, 0))
        if distance <= via['drill'] * 0.0254 / 2:
            ep_holes.append(via)
    check('u6_no_via_drills_in_ep', not ep_holes, {'epCenterMm': [-19, 27], 'epSizeMm': [0.9, 1.6],
          'intersectingViaHoles': ep_holes, 'scope': 'Via drill circles versus exposed copper rectangle; thermal qualification pending'})
    outline = source.read('Gerber_BoardOutlineLayer.GKO').decode('utf-8')
    points = [(int(horizontal) / 100000, int(vertical) / 100000) for horizontal, vertical in re.findall(r'X(-?\d+)Y(-?\d+)D0[12]\*', outline)]
    width = max(point[0] for point in points) - min(point[0] for point in points)
    height = max(point[1] for point in points) - min(point[1] for point in points)
    check('closed_100x80mm_outline', math.dist(points[0], points[-1]) < 0.001 and abs(width - 100) < 0.001 and abs(height - 80) < 0.001,
          {'widthMm': width, 'heightMm': height, 'vertices': points})
    npth = drill(source.read('Drill_NPTH_Through.DRL').decode())
    expected_holes = {(-45, 35, 3.2), (45, 35, 3.2), (-45, -35, 3.2), (45, -35, 3.2)}
    mounting = {hole for hole in npth['holes'] if abs(hole[2] - 3.2) < 0.001}
    check('npth_mounting_holes', mounting == expected_holes, npth)
    exported = drill(source.read('Drill_PTH_Through_Via.DRL').decode())
    expected_vias = [(via['x'] * 0.0254, via['y'] * 0.0254, via['drill'] * 0.0254) for via in state['vias']]
    unmatched = [via for via in expected_vias if not any(math.dist(via, hole) < 0.001 for hole in exported['holes'])]
    check('via_drill_geometry_parity', len(exported['holes']) == len(expected_vias) and not unmatched,
          {'exported': len(exported['holes']), 'native': len(expected_vias), 'unmatched': unmatched})
    pth = drill(source.read('Drill_PTH_Through.DRL').decode())
    duplicate_vias = all(any(math.dist(via, hole) < 0.001 for hole in pth['holes']) for via in exported['holes'])
    check('combined_pth_contains_vias', duplicate_vias, {'viaOnlyCount': len(exported['holes']), 'combinedHoleCount': len(pth['holes']), 'slots': pth['slots'],
          'fabricationInstruction': 'Use Drill_PTH_Through.DRL plus Drill_NPTH_Through.DRL. Drill_PTH_Through_Via.DRL is a duplicate informational subset; exclude it from CAM drilling.'})

files = [path for path in root.iterdir() if path.is_file() and path.name.startswith(prefix) and path.suffix in ['.zip', '.csv', '.html']]
report = {
    'date': '2026-12-10', 'programmaticChecksPassed': not issues, 'fabricationRelease': 'pending',
    'visualReview': 'not_performed_human_required', 'issues': issues, 'checks': checks,
    'files': {path.name: {'bytes': path.stat().st_size, 'sha256': sha(path)} for path in files},
    'archiveMembers': member_hashes,
    'nativeBoardSha256': sha('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2'),
    'netlistSha256': sha('output/review/native-netlist.json')
}
Path('reports/manufacturing-programmatic-audit.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'passed': not issues, 'issues': issues, 'bomComponents': len(bom_refs), 'cplComponents': len(cpl), 'viaDrills': len(exported['holes'])}, indent=2))
raise SystemExit(bool(issues))
