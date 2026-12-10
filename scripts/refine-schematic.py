import json
import subprocess
from pathlib import Path


root = Path('output/easyeda-pro/mcu-peripheral-test-board/sch/MCU Peripheral Board')
decoder = json.JSONDecoder()
for path in sorted(root.glob('P*.esch2')):
    original = path.read_text()
    atoms = []
    document_type = None
    for line in original.splitlines():
        header_text, separator, body_text = line.partition('||')
        if not separator or not body_text:
            atoms.append((line, None, None, document_type))
            continue
        header = json.loads(header_text)
        try:
            body, end = decoder.raw_decode(body_text)
        except json.JSONDecodeError:
            atoms.append((line, None, None, document_type))
            continue
        if header['type'] == 'DOCHEAD':
            document_type = body['docType']
        atoms.append((line, header, body, document_type))
    schematic_atoms = [item for item in atoms if item[3] == 'SCH_PAGE' and item[1]]
    references = {body.get('parentId'): body.get('value') for _, header, body, _ in schematic_atoms if header['type'] == 'ATTR' and body.get('key') == 'Designator'}
    title_ids = {header.get('id') for _, header, body, _ in schematic_atoms if header['type'] == 'COMPONENT' and 'Drawing-Symbol' in str(body.get('attrs', {}))}
    already_shifted = any(header['type'] == 'TEXT' and body.get('value') == 'MCU / CLOCK / DEBUG' and body.get('y', 0) > 0 for _, header, body, _ in schematic_atoms)
    if path.stem != 'P1':
        already_shifted = any(header['type'] == 'TEXT' and body.get('fontSize') == 16 and body.get('y',0) > 0 for _, header, body, _ in schematic_atoms)
    if already_shifted:
        raise RuntimeError(f'{path}: already shifted')
    new_lines = []
    for line, header, body, kind in atoms:
        if kind != 'SCH_PAGE' or header is None:
            new_lines.append(line)
            continue
        if header.get('id') in title_ids or body.get('parentId') in title_ids:
            new_lines.append(line)
            continue
        primitive_type = header['type']
        if primitive_type in ['COMPONENT', 'ATTR', 'TEXT', 'LINE']:
            footer = path.stem == 'P1' and any(isinstance(body.get(key), (int,float)) and body[key] < -960 for key in ['y','startY','endY'])
            footer = footer and any(isinstance(body.get(key), (int,float)) and body[key] > 1000 for key in ['x','startX','endX'])
            for key in ['y','startY','endY']:
                if isinstance(body.get(key),(int,float)):
                    body[key] += 1200 + (80 if footer else 0)
        if primitive_type == 'ATTR' and body.get('key') == 'Name' and body.get('parentId') not in references:
            body.update(valueVisible=True,keyVisible=False,fontSize=7,fontFamily='Arial')
        if primitive_type == 'ATTR' and body.get('key') == 'Designator':
            body.update(valueVisible=True,keyVisible=False,fontSize=9)
        suffix = '|' if line.endswith('|') else ''
        new_lines.append(json.dumps(header,separators=(',',':'),ensure_ascii=False)+'||'+json.dumps(body,separators=(',',':'),ensure_ascii=False)+suffix)
    revised = '\n'.join(new_lines)
    if original.endswith('\n'):
        revised += '\n'
    old_lines = original.splitlines()
    patch = '*** Begin Patch\n*** Update File: '+str(path)+'\n@@\n'
    patch += ''.join('-'+line+'\n' for line in old_lines)
    patch += ''.join('+'+line+'\n' for line in revised.splitlines())
    patch += '*** End Patch\n'
    subprocess.run(['apply_patch'],input=patch,check=True,capture_output=True,text=True)
    print(path)
