import copy
import json
import math
import subprocess
from pathlib import Path


project = Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
parts = json.loads(Path('reports/pcb-pad-audit.json').read_text())['value']['parts']
targets = {part['footprint']['uuid']: part['ref'] for part in parts if part['ref'] in ['U1', 'U2', 'U6']}
sessions = json.loads(subprocess.check_output(['bash', 'scripts/eda-cli.sh', 'session', 'list'], text=True))['value']
if any(session.get('path', '').endswith('MCU Peripheral Test Board.eprj3') and session.get('status') == 'alive' for session in sessions if session.get('path')):
    raise SystemExit('Close the MCU project before modifying embedded footprint sources')
original = project.read_text()
records = []
section = None
for line in original.splitlines():
    header_text, separator, body_text = line.partition('||')
    if not separator:
        records.append((line, None, None, section))
        continue
    header = json.loads(header_text)
    if not body_text.strip().startswith('{'):
        records.append((line, header, {}, section))
        continue
    body = json.JSONDecoder().raw_decode(body_text)[0]
    if header['type'] == 'DOCHEAD':
        section = targets.get(body.get('uuid'))
    records.append((line, header, body, section))


def encode(header, body):
    return json.dumps(header, separators=(',', ':'), ensure_ascii=False) + '||' + json.dumps(body, separators=(',', ':'), ensure_ascii=False) + '|'


def rectangle(x, y, width, height):
    return [[x - width / 2, y + height / 2, 'L', x + width / 2, y + height / 2, x + width / 2, y - height / 2, x - width / 2, y - height / 2, x - width / 2, y + height / 2]]


qualified = {}
for _, header, body, section in records:
    if not section or not header or header['type'] != 'PAD':
        continue
    pad = copy.deepcopy(body)
    if section == 'U6':
        pad['topPasteExpansion'] = -100 / 0.0254
        pad['bottomPasteExpansion'] = -100 / 0.0254
        if pad['num'] == '9':
            qualified[(section, pad['num'])] = pad
            continue
    if section == 'U2' and pad['num'] == '29':
        pad['topSolderExpansion'] = 0.06 / 0.0254
        pad['bottomSolderExpansion'] = 0.06 / 0.0254
        qualified[(section, pad['num'])] = pad
        continue
    horizontal = abs(pad['centerX']) > abs(pad['centerY'])
    normal = {'U1': 7.75, 'U2': 2.4, 'U6': 0.95}[section] / 0.0254
    long_side = {'U1': 1.2, 'U2': 0.95, 'U6': 0.5}[section] / 0.0254
    short_side = (0.25 if section == 'U6' else 0.3) / 0.0254
    if horizontal:
        pad['centerX'] = math.copysign(normal, pad['centerX'])
    else:
        pad['centerY'] = math.copysign(normal, pad['centerY'])
    pad['defaultPad'] = {'padType': 'RECT', 'width': long_side if horizontal else short_side, 'height': short_side if horizontal else long_side, 'radius': 0}
    pad['padOffsetX'] = 0
    pad['padOffsetY'] = 0
    if section == 'U2':
        pad['topSolderExpansion'] = 0.06 / 0.0254
        pad['bottomSolderExpansion'] = 0.06 / 0.0254
    qualified[(section, pad['num'])] = pad

paste_sources = [(header, body) for _, header, body, section in records if section == 'U2' and header and header['type'] == 'FILL' and body['layerId'] == 7]
if len(paste_sources) not in [29, 32, 61]:
    raise SystemExit(f'Unexpected U2 paste primitive count: {len(paste_sources)}')
maximum_ticket = max(header.get('ticket', 0) for _, header, _, section in records if section == 'U2' and header)
maximum_z = max(body.get('zIndex', 0) for _, header, body, section in records if section == 'U2' and header)
template = paste_sources[0][1]
paste_records = []
for number in range(1, 29):
    pad = qualified[('U2', str(number))]
    fill = copy.deepcopy(template)
    fill['path'] = rectangle(pad['centerX'], pad['centerY'], pad['defaultPad']['width'], pad['defaultPad']['height'])
    fill['zIndex'] = maximum_z + number
    paste_records.append(({'type': 'FILL', 'ticket': maximum_ticket + number, 'id': f'e{70 + number}'}, fill))
for offset, (x_mm, y_mm) in enumerate([(-0.75, -0.75), (-0.75, 0.75), (0.75, -0.75), (0.75, 0.75)], 29):
    fill = copy.deepcopy(template)
    fill['path'] = rectangle(x_mm / 0.0254, y_mm / 0.0254, 1.2 / 0.0254, 1.2 / 0.0254)
    fill['zIndex'] = maximum_z + offset
    identifier = 'e99' if offset == 29 else f'QUALIFIED_U2_EP_{offset - 28}'
    paste_records.append(({'type': 'FILL', 'ticket': maximum_ticket + offset, 'id': identifier}, fill))
u6_template = next(body for _, header, body, section in records if section == 'U6' and header and header['type'] == 'FILL')
u6_ticket = max(header.get('ticket', 0) for _, header, _, section in records if section == 'U6' and header)
u6_z = max(body.get('zIndex', 0) for _, header, body, section in records if section == 'U6' and header)
u6_rectangles = [(pad['centerX'], pad['centerY'], pad['defaultPad']['width'], pad['defaultPad']['height'])
                 for (section, number), pad in qualified.items() if section == 'U6' and number != '9']
u6_rectangles += [(0, vertical / 0.0254, 0.9 / 0.0254, 0.7 / 0.0254) for vertical in [-0.45, 0.45]]
u6_paste_records = []
for index, dimensions in enumerate(u6_rectangles, 1):
    fill = copy.deepcopy(u6_template)
    fill['layerId'] = 7
    fill['path'] = rectangle(*dimensions)
    fill['zIndex'] = u6_z + index
    u6_paste_records.append(({'type': 'FILL', 'ticket': u6_ticket + index, 'id': f'QUALIFIED_U6_PASTE_{index}'}, fill))
new_lines = []
inserted = False
u6_inserted = False
for line, header, body, section in records:
    if section and header and header['type'] == 'PAD':
        new_lines.append(encode(header, qualified[(section, body['num'])]))
        if section == 'U6' and not u6_inserted:
            new_lines.extend(encode(*record) for record in u6_paste_records)
            u6_inserted = True
    elif section == 'U6' and header and header['type'] == 'FILL' and body['layerId'] == 7:
        continue
    elif section == 'U2' and header and header['type'] == 'FILL' and body['layerId'] == 7:
        if not inserted:
            new_lines.extend(encode(*record) for record in paste_records)
            inserted = True
    else:
        new_lines.append(line)
patch = '*** Begin Patch\n*** Update File: ' + str(project) + '\n@@\n'
patch += ''.join('-' + line + '\n' for line in original.splitlines())
patch += ''.join('+' + line + '\n' for line in new_lines)
patch += '*** End Patch\n'
subprocess.run(['apply_patch'], input=patch, text=True, check=True, capture_output=True)
canonical = {}
active = None
for line in new_lines:
    header_text, separator, body_text = line.partition('||')
    if separator and json.loads(header_text)['type'] == 'DOCHEAD':
        document = json.JSONDecoder().raw_decode(body_text)[0]
        active = document.get('uuid') if document.get('uuid') in targets else None
        if active:
            canonical[active] = []
    if active:
        canonical[active].append(line)
updated_copies = [str(project)]
for source in project.parent.parent.rglob('*.esch2'):
    source_original = source.read_text()
    output = []
    replacing = False
    touched = False
    for line in source_original.splitlines():
        header_text, separator, body_text = line.partition('||')
        if separator and json.loads(header_text)['type'] == 'DOCHEAD':
            document = json.JSONDecoder().raw_decode(body_text)[0]
            replacing = document.get('uuid') in canonical
            if replacing:
                output.extend(canonical[document['uuid']])
                touched = True
        if not replacing:
            output.append(line)
    if touched:
        source_patch = '*** Begin Patch\n*** Update File: ' + str(source) + '\n@@\n'
        source_patch += ''.join('-' + line + '\n' for line in source_original.splitlines())
        source_patch += ''.join('+' + line + '\n' for line in output)
        source_patch += '*** End Patch\n'
        subprocess.run(['apply_patch'], input=source_patch, text=True, check=True, capture_output=True)
        updated_copies.append(str(source))
Path('reports/embedded-core-footprint-qualification.json').write_text(json.dumps({
    'date': '2026-12-10', 'padRecordsQualified': len(qualified), 'u2PasteApertures': len(paste_records),
    'u2EpWindows': {'count': 4, 'sideMm': 1.2, 'pitchMm': 1.5, 'stencilThicknessMm': 0.125},
    'u6PasteApertures': len(u6_paste_records),
    'u6EpWindows': {'count': 2, 'sizeMm': [0.9, 0.7], 'pitchMm': 0.9, 'coverageRatio': 0.875, 'stencilThicknessMm': 0.125},
    'sources': {'U1': 'DS12288 Rev4 Figure72 p222', 'U2': 'CP2102N Rev1.5 Table6.2 p35 and notes p36',
                'U6': 'TPS62162 SLVSAM2E DSG0008A example board layout and stencil design, drawing4218900/E08/2022'},
    'scope': 'All embedded copies of U1/U2/U6 footprints in native PCB and schematic sources; electrical symbols unchanged',
    'updatedFiles': updated_copies,
    'visualReview': 'not_performed_human_required'
}, indent=2) + '\n')
print(json.dumps({'pads': len(qualified), 'pasteApertures': len(paste_records)}))
