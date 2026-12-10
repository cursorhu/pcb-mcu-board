import copy
import json
import subprocess
from pathlib import Path


path = Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2')
original = path.read_text()
records = []
section = None
for line in original.splitlines():
    header_text, separator, body_text = line.partition('||')
    if not separator:
        records.append((line, None, None, section))
        continue
    header = json.loads(header_text)
    body = json.JSONDecoder().raw_decode(body_text)[0]
    if header['type'] == 'DOCHEAD':
        section = body['docType']
    records.append((line, header, body, section))


def encode(header, body):
    return json.dumps(header, separators=(',', ':'), ensure_ascii=False) + '||' + json.dumps(body, separators=(',', ':'), ensure_ascii=False) + '|'


stack = [
    (3, 0, None, None, 1),
    (7, 0, None, None, 2),
    (5, 0.01, 'Solder mask', 3.3, 3),
    (1, 0.035, 'Copper', None, 1000),
    (361, 0.0994, 'FR4 3313', 4.1, 1001),
    (15, 0.0152, 'Copper', None, 1002),
    (362, 1.265, 'FR4 core', 4.6, 1003),
    (16, 0.0152, 'Copper', None, 1004),
    (363, 0.0994, 'FR4 3313', 4.1, 1005),
    (2, 0.035, 'Copper', None, 9000),
    (6, 0.01, 'Solder mask', 3.3, 10000),
    (8, 0, None, None, 10001),
    (4, 0, None, None, 10002),
]
revised = []
inserted = False
ticket = max(header.get('ticket', 0) for _, header, _, section in records if header and section == 'PCB') + 1
for line, header, body, section in records:
    if section != 'PCB' or header is None:
        revised.append(line)
        continue
    primitive_type = header['type']
    if primitive_type == 'LAYER_PHYS':
        if not inserted:
            for layer_id, thickness, material, dielectric, order in stack:
                physical = dict(material=material, thickness=round(thickness / 0.0254, 6), permittivity=dielectric, lossTangent=0, isKeepIsland=True, zIndex=order)
                revised.append(encode(dict(type='LAYER_PHYS', ticket=ticket, id=json.dumps(['LAYER_PHYS', layer_id], separators=(',', ':'))), physical))
                ticket += 1
            for layer_id in [362, 363]:
                substrate = dict(layerId=layer_id, layerType='SUBSTRATE', layerName=f'Dielectric{layer_id - 360}', use=False, show=False, locked=False, activeColor='#000000', activateTransparency=1, inactiveColor='#000000', inactiveTransparency=0.5)
                revised.append(encode(dict(type='LAYER', ticket=ticket, id=json.dumps(['LAYER', layer_id], separators=(',', ':'))), substrate))
                ticket += 1
            inserted = True
        continue
    if primitive_type == 'RULE_TEMPLATE':
        body['name'] = 'MCU RevA four-layer 1oz / 0.5oz 5mil minimum'
    if primitive_type == 'RULE' and body['ruleState'] == 'DEFAULT':
        context = body['ruleContext']
        if 'TRACK' in header['id']:
            context['track']['content'] = [dict(layerId=layer_id, stroMin=5, stroDef=6, stroMax=100) for layer_id in [1, 15, 16, 2]]
        if 'SAFE' in header['id']:
            template = context['safeSpacing'][0]
            context['safeSpacing'] = []
            for layer_id in [1, 15, 16, 2]:
                layer_rule = copy.deepcopy(template)
                layer_rule['layerId'] = layer_id
                context['safeSpacing'].append(layer_rule)
        if 'AUTO_ROUTER' in header['id']:
            context['layers'] = [1, 2, 12]
    revised.append(encode(header, body))
new_text = '\n'.join(revised) + '\n'
patch = '*** Begin Patch\n*** Update File: ' + str(path) + '\n@@\n'
patch += ''.join('-' + line + '\n' for line in original.splitlines())
patch += ''.join('+' + line + '\n' for line in new_text.splitlines())
patch += '*** End Patch\n'
subprocess.run(['apply_patch'], input=patch, text=True, check=True, capture_output=True)
Path('design/stackup.json').write_text(json.dumps(dict(name='JLC04161H-3313', source='https://jlcpcb.com/impedance', retrieved='2026-12-09', copperLayers=[1, 15, 16, 2], stack=[dict(layerId=layer_id, thicknessMm=thickness, material=material, permittivity=dielectric, order=order) for layer_id, thickness, material, dielectric, order in stack], corePermittivityStatus='editor value; USB reference uses 3313 prepreg only'), indent=2) + '\n')
print(json.dumps(dict(physicalLayers=len(stack), copperLayers=4, stackup='JLC04161H-3313')))
