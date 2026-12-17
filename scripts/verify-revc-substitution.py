import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from zipfile import ZipFile


PREFIX = 'MCU_RevC_REVIEW_ONLY_'
PROJECT = Path('output/easyeda-pro/mcu-peripheral-test-board')


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def native(directory, name):
    result = json.loads((directory / f'final-native-{name}.json').read_text())
    require(result['ok'], f'Native {name} unavailable in {directory}')
    return result['value']


def inventory(items, ref, reference_key):
    return Counter(json.dumps({key: value for key, value in item.items()
                               if key != 'id' or item[reference_key] != ref}, sort_keys=True) for item in items)


def pour_geometry(directory):
    snapshot = native(directory, 'pours')
    for pour in snapshot['pours']:
        pour['fills'] = Counter(json.dumps({key: value for key, value in fill.items() if key != 'id'}, sort_keys=True)
                                for fill in pour['fills'])
    return snapshot


def gerber_geometry(text):
    require('%FSLAX45Y45*%' in text and '%MOMM*%' in text, 'Unexpected Gerber units or coordinate format')
    macros, apertures, objects = {}, {}, Counter()
    position = active = region = None
    for command in text.splitlines():
        if not command or command.startswith('G04') or command in {'%FSLAX45Y45*%', '%MOMM*%', 'G75*', 'M02*'}:
            continue
        if match := re.fullmatch(r'%AM([^*]+)\*(.+)%', command):
            name, body = match.groups()
            macros[name] = body
        elif match := re.fullmatch(r'%ADD(\d+)([^,*]+)(?:,([^%]+))?\*%', command):
            number, shape, dimensions = match.groups()
            apertures[number] = (macros.get(shape, shape), dimensions)
        elif match := re.fullmatch(r'G54D(\d+)\*', command):
            active = apertures[match[1]]
        elif command == 'G36*':
            require(region is None, 'Nested Gerber region')
            region = []
        elif command == 'G37*':
            require(region, 'Empty Gerber region')
            objects['region', tuple(region)] += 1
            region = None
        elif match := re.fullmatch(r'G0([123])X(-?\d+)Y(-?\d+)(I-?\d+J-?\d+)?D0([123])\*', command):
            interpolation, horizontal, vertical, offsets, operation = match.groups()
            destination = (int(horizontal), int(vertical))
            if region is not None:
                require(operation != '3', 'Gerber flash inside region')
                region.append((interpolation, destination, offsets, operation))
            elif operation == '1':
                require(active and position, 'Gerber stroke lacks an aperture or start point')
                objects['stroke', active, position, destination, interpolation, offsets] += 1
            elif operation == '3':
                require(active, 'Gerber flash lacks an aperture')
                objects['flash', active, destination] += 1
            position = destination
        else:
            raise SystemExit(f'Unsupported Gerber command: {command[:100]}')
    require(region is None and objects, 'Incomplete Gerber geometry')
    return objects


def table(folder, name):
    with (folder / name).open(encoding='utf-8-sig', newline='') as stream:
        entries = list(csv.DictReader(stream))
    result = {entry['Designator']: entry for entry in entries}
    require(len(result) == len(entries), f'Duplicate designators in {name}')
    return result


def main():
    parser = argparse.ArgumentParser()
    for field in ('spec', 'frozen_evidence', 'frozen_output', 'current_evidence', 'current_output'):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    spec = json.loads(args.spec.read_text())
    ref = spec['reference']
    frozen, current = args.frozen_evidence, args.current_evidence
    old_folder, new_folder = args.frozen_output, args.current_output
    frozen_hash = sha(old_folder / 'MCU_RevC_58x46_Review.zip')
    require(frozen_hash == spec['frozenPackageSha256'], 'Unexpected frozen layout package')
    old_state, new_state = (native(folder, 'state') for folder in (frozen, current))
    for key in ('lines', 'vias', 'arcs', 'regions', 'pours', 'pouredFillCounts', 'rules', 'netRules', 'netClasses', 'stackup'):
        require(old_state[key] == new_state[key], f'Native PCB changed: {key}')
    require(pour_geometry(frozen) == pour_geometry(current), 'Native copper pour geometry changed')
    require(native(frozen, 'layout') == native(current, 'layout'), 'Native PCB layout inventory changed')
    for name, key, reference_key in [('model', 'comps', 'des'), ('connectivity', 'pins', 'reference')]:
        before, after = (inventory(native(folder, name)[key], ref, reference_key) for folder in (frozen, current))
        require(before == after, f'Native {key} geometry or connectivity changed')

    cam_name = PREFIX + 'CAM.zip'
    bom_name, cpl_name = (PREFIX + suffix + '_UTF8.csv' for suffix in ('BOM', 'CPL'))
    with ZipFile(old_folder / 'MCU_RevC_58x46_Review.zip') as frozen_package:
        require(all(frozen_package.read(file) == (old_folder / file).read_bytes() for file in (cam_name, bom_name, cpl_name)),
                'Frozen CAM, BOM, or CPL does not match the frozen archive')
    with ZipFile(old_folder / cam_name) as old, ZipFile(new_folder / cam_name) as new:
        members = old.namelist()
        require(sorted(members) == sorted(new.namelist()), 'CAM file inventory changed')
        for member in members:
            before, after = (archive.read(member).decode() for archive in (old, new))
            if member.endswith('.DRL'):
                stamp = r'(?m)^(;EasyEDA Pro Client v[\d.]+), \d{4}-\d\d-\d\d \d\d:\d\d:\d\d\s*$'
                require(re.sub(stamp, r'\1', before) == re.sub(stamp, r'\1', after), f'Drill file changed: {member}')
            else:
                require(gerber_geometry(before) == gerber_geometry(after), f'Gerber geometry changed: {member}')

    before, after = (table(folder, bom_name) for folder in (old_folder, new_folder))
    for entries, part in [(before, spec['before']), (after, spec['after'])]:
        require(entries[ref]['Supplier Part'] == part['lcsc'] and entries[ref]['Manufacturer Part'] == part['mpn'],
                f'Wrong BOM part for {ref}')
    require(not any(row['Supplier Part'] == spec['before']['lcsc'] for row in after.values()), 'Old supplier part remains in BOM')
    allowed = {'Manufacturer Part', 'Supplier Part', 'Comment', 'Value'}
    require({key: value for key, value in before[ref].items() if key not in allowed} ==
            {key: value for key, value in after[ref].items() if key not in allowed}, f'Other BOM fields changed for {ref}')
    require({key: value for key, value in before.items() if key != ref} == {key: value for key, value in after.items() if key != ref},
            'The BOM changed outside the specified reference')
    before, after = (table(folder, cpl_name) for folder in (old_folder, new_folder))
    allowed = {'Device', 'Comment', 'Value', 'Datasheet'}
    for entries, part in [(before, spec['before']), (after, spec['after'])]:
        require(entries[ref]['Device'] == part['mpn'], f'Wrong CPL device for {ref}')
        entries[ref] = {key: value for key, value in entries[ref].items() if key not in allowed}
    require(before == after, 'CPL placement or non-substituted component metadata changed')

    report = {'passed': True, 'substitution': spec,
              'sourceBoardSha256': sha(PROJECT / 'pcb/MCU Peripheral Board RevA.epcb2'),
              'frozenPackageSha256': frozen_hash,
              'unchangedCamMembers': members, 'placementRows': len(after),
              'artifacts': {file: sha(new_folder / file) for file in (cam_name, bom_name, cpl_name)}}
    (new_folder / 'MCU_RevC_BOM_Substitution.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'{ref}: native PCB, CAM/drill geometry, and CPL placement unchanged; only approved BOM part changed')


if __name__ == '__main__':
    main()
