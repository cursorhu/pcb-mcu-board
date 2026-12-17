import json
import subprocess
from pathlib import Path


ROOT = Path('output/easyeda-pro/mcu-peripheral-test-board')
PROJECT = ROOT / 'MCU Peripheral Test Board.eprj3'
PCB = ROOT / 'pcb/MCU Peripheral Board RevA.epcb2'
SCHEMATIC = ROOT / 'sch/MCU Peripheral Board/USB Console.esch2'
FOOTPRINT = 'd1a150bbb68259ee'
LIBRARY = '9185ea0ec32c41b39bb7379698aaac36'
BOARD_WINDOWS = {'ff14573a7a81e1d5', 'e957030678965389', '4f898c11548b1bad', '1a3c7756feb9ab36'}
MIL = .0254


def encode(header, body):
    return '||'.join(json.dumps(record, ensure_ascii=False, separators=(',', ':')) for record in (header, body)) + '|'


def footprint_patch(path):
    section = None
    block = []
    canvas = []
    for line in path.read_text().splitlines():
        header_text, separator, body_text = line.partition('||')
        if not separator or not body_text.startswith('{'):
            continue
        header = json.loads(header_text)
        body = json.JSONDecoder().raw_decode(body_text)[0]
        if header['type'] == 'DOCHEAD':
            section = body.get('uuid')
        if section == FOOTPRINT:
            block.append((line, header, body))
        if path == PCB and header.get('id') in BOARD_WINDOWS:
            if section != 'd8438260eac7ffc6' or header['type'] != 'FILL' or body['layerId'] != 7 or body['netName']:
                raise SystemExit('Unexpected board-level QFN20 stencil window')
            canvas.append(line)
    meta = next((body for _, header, body in block if header['type'] == 'META'), {})
    pads = [(line, header, body) for line, header, body in block if header['type'] == 'PAD']
    if (not meta.get('source', '').startswith(LIBRARY + '|') or len(pads) != 21 or
            {body['num'] for _, _, body in pads} != {str(number) for number in range(1, 22)}):
        raise SystemExit(f'Unexpected QFN20 footprint in {path}')
    if path == PCB and len(canvas) not in (0, len(BOARD_WINDOWS)):
        raise SystemExit('Incomplete board-level QFN20 stencil pattern')
    if any(header['type'] == 'FILL' and body['layerId'] == 7 for _, header, body in block):
        raise SystemExit(f'{path}: embedded QFN20 already has paste primitives')
    ticket = max(header.get('ticket', 0) for _, header, _ in block)
    z_index = max(body.get('zIndex', 0) for _, _, body in block)
    hunks = []
    for line, header, pad in pads:
        exposed = pad['num'] == '21'
        pad['topSolderExpansion'] = pad['bottomSolderExpansion'] = .06 / MIL
        pad['topPasteExpansion'] = pad['bottomPasteExpansion'] = -100 / MIL if exposed else 0
        replacements = [encode(header, pad)]
        if exposed:
            center_x = pad['centerX'] + pad['padOffsetX']
            center_y = pad['centerY'] + pad['padOffsetY']
            offsets = [(-.475, -.475), (-.475, .475), (.475, -.475), (.475, .475)]
            for index, (horizontal, vertical) in enumerate(offsets, 1):
                left = center_x + (horizontal - .375) / MIL
                right = center_x + (horizontal + .375) / MIL
                top = center_y + (vertical + .375) / MIL
                bottom = center_y + (vertical - .375) / MIL
                fill = {'groupId': 0, 'netName': '', 'layerId': 7, 'width': .2, 'fillStyle': 'SOLID',
                        'path': [[left, top, 'L', right, top, right, bottom, left, bottom, left, top]],
                        'locked': False, 'zIndex': z_index + index, 'isBridgingCopper': False,
                        'networkList': [], 'refs': []}
                replacements.append(encode({'type': 'FILL', 'ticket': ticket + index, 'id': f'e{100 + index}'}, fill))
        hunks.extend(['@@', '-' + line, *('+' + record for record in replacements)])
    if canvas:
        hunks.extend(['@@', *('-' + line for line in canvas)])
    return '\n'.join([f'*** Update File: {path}', *hunks])


def main():
    sessions = json.loads(subprocess.check_output(['bash', 'scripts/eda-cli.sh', 'session', 'list'], text=True))
    if not sessions['ok'] or any(session['status'] == 'alive' and session.get('path') and
                                 Path(session['path']).resolve() == PROJECT.resolve() for session in sessions['value']):
        raise SystemExit('Close the MCU project before modifying embedded footprint sources')
    patch = '\n'.join(['*** Begin Patch', footprint_patch(PCB), footprint_patch(SCHEMATIC), '*** End Patch', ''])
    subprocess.run(['apply_patch'], input=patch, text=True, check=True)


if __name__ == '__main__':
    main()
