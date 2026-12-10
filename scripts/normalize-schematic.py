import json
import subprocess
from pathlib import Path


root = Path('output/easyeda-pro/mcu-peripheral-test-board/sch/MCU Peripheral Board')
for path in sorted(root.glob('P*.esch2')):
    original = path.read_text()
    records = []
    kind = None
    for line in original.splitlines():
        header_text, separator, body_text = line.partition('||')
        if not separator:
            records.append([line, None, None, kind])
            continue
        header = json.loads(header_text)
        try:
            body = json.JSONDecoder().raw_decode(body_text)[0]
        except json.JSONDecodeError:
            records.append([line, None, None, kind])
            continue
        if header['type'] == 'DOCHEAD':
            kind = body['docType']
        records.append([line, header, body, kind])
    atoms = [item for item in records if item[3] == 'SCH_PAGE' and item[1]]
    components = {header['id']: body for _, header, body, _ in atoms if header['type'] == 'COMPONENT'}
    references = {body['parentId']: body['value'] for _, header, body, _ in atoms if header['type'] == 'ATTR' and body.get('key') == 'Designator'}
    drawing_ids = {header['id'] for _, header, body, _ in atoms if header['type'] == 'COMPONENT' and 'Drawing-Symbol' in str(body)}
    existing_canvas = any(header['type'] == 'CANVAS' for _, header, _, _ in atoms)
    defaults = {key: None for key in ['x','y','rotation','color','fontFamily','fontSize','fontWeight','italic','underline','align','fillColor','zIndex']}
    defaults.update(keyVisible=False, valueVisible=False, strikeout=False, yAxisDirection='up')
    wire_names = set()
    revised = []
    for line, header, body, kind in records:
        if kind != 'SCH_PAGE' or header is None:
            revised.append(line)
            continue
        primitive_type = header['type']
        if primitive_type == 'TEXT':
            body.setdefault('strikeout', False)
        if primitive_type == 'ATTR':
            for key, value in defaults.items():
                body.setdefault(key, value)
            parent = body.get('parentId')
            if parent in drawing_ids and body.get('key') in ['Company','Version']:
                body.update(keyVisible=False,valueVisible=False)
            if parent in references and body.get('key') == 'Designator' and references[parent] in ['J2','JP1']:
                body['align'] = 'LEFT_BOTTOM'
            if body.get('key') == 'NET':
                if parent in wire_names:
                    continue
                wire_names.add(parent)
                body.update(valueVisible=False,keyVisible=False,fontSize=7)
            if body.get('key') == 'Name' and parent not in references and parent not in drawing_ids:
                body.update(valueVisible=True,keyVisible=False,fontSize=7)
                component = components.get(parent)
                if component and component['rotation'] in [90,270]:
                    direction = component['rotation']
                    body.update(x=component['x'], y=component['y']+(12 if direction==270 else -12),rotation=90,align='RIGHT_MIDDLE' if direction==270 else 'LEFT_MIDDLE')
        revised.append(json.dumps(header, separators=(',',':'), ensure_ascii=False)+'||'+json.dumps(body,separators=(',',':'),ensure_ascii=False)+('|' if line.endswith('|') else ''))
        if primitive_type == 'DOCHEAD' and not existing_canvas:
            revised.append(json.dumps({'type':'CANVAS','ticket':0,'id':'CANVAS'},separators=(',',':'))+'||'+json.dumps({'originX':0,'originY':0,'yAxisDirection':'up'},separators=(',',':'))+'|')
    new_text = '\n'.join(revised) + ('\n' if original.endswith('\n') else '')
    if new_text == original:
        print(path, 'unchanged')
        continue
    patch = '*** Begin Patch\n*** Update File: '+str(path)+'\n@@\n'
    patch += ''.join('-'+line+'\n' for line in original.splitlines())
    patch += ''.join('+'+line+'\n' for line in new_text.splitlines())
    patch += '*** End Patch\n'
    subprocess.run(['apply_patch'],input=patch,check=True,capture_output=True,text=True)
    print(path)
