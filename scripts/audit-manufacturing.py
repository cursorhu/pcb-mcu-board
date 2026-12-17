import argparse
import collections
import csv
import hashlib
import io
import json
import math
import re
import zipfile
from datetime import date
from pathlib import Path

from gerber_u2_guard import qualify_u2_layers, qualify_u2_qfn20_layers, qualify_u6_paste


parser = argparse.ArgumentParser()
parser.add_argument('--directory', type=Path, default=Path('output/manufacturing-review'))
parser.add_argument('--state', type=Path, default=Path('reports/pcb-state-routed.json'))
parser.add_argument('--model', type=Path)
parser.add_argument('--netlist', type=Path, default=Path('output/review/native-netlist.json'))
parser.add_argument('--board', type=Path, default=Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2'))
parser.add_argument('--report', type=Path, default=Path('reports/manufacturing-programmatic-audit.json'))
args = parser.parse_args()
root = args.directory
revision=json.loads(Path('design/board-design.json').read_text())['revision']
prefix = f'MCU_{revision}_REVIEW_ONLY'
geometry=json.loads(Path('design/board-geometry.json').read_text())
state = json.loads(args.state.read_text())['value']
placement = ({component['des']: component for component in json.loads(args.model.read_text())['value']['comps']}
             if args.model else json.loads(Path('design/placement.json').read_text())['place'])
parts = json.loads(args.netlist.read_text())['components']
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
    if abs(((float(row['Rotation']) - target['rot']+180)%360)-180)>.001 or row['Layer'] != ('B' if target.get('layer')==2 else 'T'):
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
        elif slot := re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)G85X(-?[\d.]+)Y(-?[\d.]+)', line):
            first_x, first_y, last_x, last_y = map(float, slot.groups())
            slots.append(((first_x + last_x)/2, (first_y + last_y)/2, tools[active],
                          math.hypot(last_x-first_x, last_y-first_y) + tools[active],
                          math.degrees(math.atan2(last_y-first_y, last_x-first_x)) % 180))
    return {'toolsMm': tools, 'holes': holes, 'slots': slots}


archive = root / f'{prefix}_Gerber.zip'
with zipfile.ZipFile(archive) as source:
    check('zip_crc', source.testzip() is None, source.namelist())
    required = ['Gerber_TopLayer.GTL', 'Gerber_InnerLayer1.G1', 'Gerber_InnerLayer2.G2', 'Gerber_BottomLayer.GBL',
                'Gerber_TopSolderMaskLayer.GTS', 'Gerber_BottomSolderMaskLayer.GBS', 'Gerber_TopSilkscreenLayer.GTO',
                'Gerber_BottomSilkscreenLayer.GBO', 'Gerber_TopPasteMaskLayer.GTP', 'Gerber_BottomPasteMaskLayer.GBP', 'Gerber_BoardOutlineLayer.GKO',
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
    u2=placement['U2']
    u6=placement['U6']
    u2_bottom=u2.get('layer')==2
    u6_bottom=u6.get('layer')==2
    u2_paste = source.read('Gerber_BottomPasteMaskLayer.GBP' if u2_bottom else 'Gerber_TopPasteMaskLayer.GTP').decode()
    u2_mask = source.read('Gerber_BottomSolderMaskLayer.GBS' if u2_bottom else 'Gerber_TopSolderMaskLayer.GTS').decode()
    u2_mpn = expected['U2']['props']['Manufacturer Part']
    if u2_mpn == 'CP2102N-A02-GQFN20':
        if not args.model:
            parser.error('QFN20 Gerber geometry requires the current native --model')
        u2_layers = qualify_u2_qfn20_layers(u2_paste, u2_mask, u2)
    elif u2_mpn == 'CP2102N-A02-GQFN28':
        u2_layers = qualify_u2_layers(u2_paste, u2_mask, (u2['x']*.0254,u2['y']*.0254),u2['rot'])
    else:
        raise ValueError(f'Unsupported U2 footprint audit: {u2_mpn}')
    for name, details in u2_layers.items():
        check(name, details['passed'], details)
    u6_paste = qualify_u6_paste(source.read('Gerber_BottomPasteMaskLayer.GBP' if u6_bottom else 'Gerber_TopPasteMaskLayer.GTP').decode(),
                               (u6['x']*.0254,u6['y']*.0254),u6['rot'])
    check('u6_wson8_paste_geometry', u6_paste['passed'], u6_paste)
    ep_holes = []
    for via in state['vias']:
        horizontal, vertical = via['x'] * 0.0254, via['y'] * 0.0254
        distance = math.hypot(max(abs(horizontal-u6['x']*.0254) - 0.45, 0), max(abs(vertical-u6['y']*.0254) - 0.8, 0))
        if distance <= via['drill'] * 0.0254 / 2:
            ep_holes.append(via)
    check('u6_no_via_drills_in_ep', not ep_holes, {'epCenterMm': [u6['x']*.0254,u6['y']*.0254], 'epSizeMm': [0.9, 1.6],
          'intersectingViaHoles': ep_holes, 'scope': 'Via drill circles versus exposed copper rectangle; thermal qualification pending'})
    outline = source.read('Gerber_BoardOutlineLayer.GKO').decode('utf-8')
    points = [(int(horizontal) / 100000, int(vertical) / 100000) for horizontal, vertical in re.findall(r'X(-?\d+)Y(-?\d+)D0[12]\*', outline)]
    width = max(point[0] for point in points) - min(point[0] for point in points)
    height = max(point[1] for point in points) - min(point[1] for point in points)
    check('closed_board_outline', math.dist(points[0], points[-1]) < 0.001 and abs(width - geometry['width']) < 0.001 and abs(height - geometry['height']) < 0.001,
          {'widthMm': width, 'heightMm': height, 'vertices': points})
    npth = drill(source.read('Drill_NPTH_Through.DRL').decode())
    expected_holes = {(horizontal,vertical,geometry['mountingHoleDiameter']) for horizontal,vertical in geometry['mountingHoles']}
    mounting = {hole for hole in npth['holes'] if abs(hole[2] - geometry['mountingHoleDiameter']) < 0.001}
    check('npth_mounting_holes', mounting == expected_holes and not npth['slots'], npth)
    exported = drill(source.read('Drill_PTH_Through_Via.DRL').decode())
    expected_vias = [(via['x'] * 0.0254, via['y'] * 0.0254, via['drill'] * 0.0254) for via in state['vias']]
    unmatched = [via for via in expected_vias if not any(math.dist(via, hole) < 0.001 for hole in exported['holes'])]
    check('via_drill_geometry_parity', len(exported['holes']) == len(expected_vias) and not unmatched,
          {'exported': len(exported['holes']), 'native': len(expected_vias), 'unmatched': unmatched})
    pth = drill(source.read('Drill_PTH_Through.DRL').decode())
    duplicate_vias = all(any(math.dist(via, hole) < 0.001 for hole in pth['holes']) for via in exported['holes'])
    check('combined_pth_contains_vias', duplicate_vias, {'viaOnlyCount': len(exported['holes']), 'combinedHoleCount': len(pth['holes']), 'slots': pth['slots'],
          'fabricationInstruction': 'Use Drill_PTH_Through.DRL plus Drill_NPTH_Through.DRL. Drill_PTH_Through_Via.DRL is a duplicate informational subset; exclude it from CAM drilling.'})
    if args.model:
        expected_pth = expected_vias.copy()
        expected_slots = []
        for component in placement.values():
            pins = {pin['n']: pin for pin in component['pins']}
            for pad in component['geometry']['pads']:
                if pad.get('holeType') not in ('ROUND', 'SLOT'):
                    continue
                pin = pins[pad['padNumber']]
                center = (pin['x'] * .0254, pin['y'] * .0254)
                if pad['holeType'] == 'ROUND':
                    expected_pth.append((*center, pad['holeDiameter'] * .0254))
                else:
                    expected_slots.append((*center, pad['slotSize']['width']*.0254, pad['slotSize']['length']*.0254,
                                           (pin['rotation'] + 90) % 180))
        missing_round = [hole for hole in expected_pth if not any(math.dist(hole, actual) < .002 for actual in pth['holes'])]
        missing_slot = [slot for slot in expected_slots if not any(math.dist(slot[:4], actual[:4]) < .002 and
                        abs((slot[4]-actual[4]+90) % 180-90) < .01 for actual in pth['slots'])]
        check('full_through_drill_slot_parity', not missing_round and not missing_slot and len(expected_pth) == len(pth['holes']) and
              len(expected_slots) == len(pth['slots']), dict(roundCount=len(pth['holes']), slotCount=len(pth['slots']),
              missingRound=missing_round, missingSlot=missing_slot))
        pcb_path = Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
        footprints = collections.defaultdict(dict)
        current = None
        for line in pcb_path.read_text().splitlines():
            header, payload = line.split('||', 1)
            payload = payload.removesuffix('|')
            item = json.loads(header)
            if item['type'] == 'DOCHEAD':
                document = json.loads(payload)
                current = document['uuid'] if document['docType'] == 'FOOTPRINT' else None
            elif current and item['type'] == 'FILL':
                if payload:
                    footprints[current][item['id']] = json.loads(payload)
                else:
                    footprints[current].pop(item['id'], None)
        expected_npth = list(expected_holes)
        for part in placement.values():
            angle = math.radians(part['rot'])
            for region in footprints[part['fp']].values():
                if region['layerId'] != 12:
                    continue
                for circle in region['path']:
                    if len(circle) != 4 or circle[0] != 'CIRCLE':
                        continue
                    _, horizontal, vertical, radius = circle
                    if part['layer'] == 2:
                        vertical = -vertical
                    expected_npth.append(((part['x']+horizontal*math.cos(angle)-vertical*math.sin(angle))*.0254,
                                          (part['y']+horizontal*math.sin(angle)+vertical*math.cos(angle))*.0254, radius*.0508))
        missing_npth = [hole for hole in expected_npth if not any(math.dist(hole, actual) < .002 for actual in npth['holes'])]
        check('full_npth_drill_parity', not missing_npth and len(expected_npth) == len(npth['holes']),
              dict(total=len(npth['holes']), boardMounting=len(expected_holes), componentLocators=len(expected_npth)-len(expected_holes), missing=missing_npth))

    if args.model and not issues:
        cam_path = root / f'{prefix}_CAM.zip'
        with zipfile.ZipFile(cam_path, 'w', compression=zipfile.ZIP_DEFLATED) as cam:
            for member in required:
                if member != 'Drill_PTH_Through_Via.DRL':
                    cam.writestr(source.getinfo(member), source.read(member))
        with zipfile.ZipFile(cam_path) as cam:
            check('single_drilling_pass_cam_archive', cam.testzip() is None and len(cam.namelist()) == len(required)-1 and
                  all(hashlib.sha256(cam.read(member)).hexdigest() == member_hashes[member] for member in cam.namelist()), cam.namelist())

files = [path for path in root.iterdir() if path.is_file() and path.name.startswith(prefix) and path.suffix in ['.zip', '.csv', '.html']]
report = {
    'date': date.today().isoformat(), 'revision':revision, 'programmaticChecksPassed': not issues, 'fabricationRelease': 'pending',
    'visualReview': 'not_performed_human_required', 'issues': issues, 'checks': checks,
    'files': {path.name: {'bytes': path.stat().st_size, 'sha256': sha(path)} for path in files},
    'archiveMembers': member_hashes,
    'nativeBoardSha256': sha(args.board),
    'netlistSha256': sha(args.netlist), 'nativeStateSha256': sha(args.state),
    'nativeModelSha256': sha(args.model) if args.model else None
}
args.report.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'passed': not issues, 'issues': issues, 'bomComponents': len(bom_refs), 'cplComponents': len(cpl), 'viaDrills': len(exported['holes'])}, indent=2))
raise SystemExit(bool(issues))
