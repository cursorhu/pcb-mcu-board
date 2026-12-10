import hashlib
import json
import zipfile
from pathlib import Path


status = json.loads(Path('reports/release-status.json').read_text())
manufacturing = json.loads(Path('reports/manufacturing-programmatic-audit.json').read_text())
if not status['programmaticChecksPassed'] or not manufacturing['programmaticChecksPassed'] or status['inputMismatches']:
    raise SystemExit('Current programmatic review gates must pass before packaging')
prefix = 'MCU_RevB_REVIEW_ONLY'
destination = Path('output/fabrication-review')
destination.mkdir(parents=True, exist_ok=True)
selected_path = destination / f'{prefix}_CAM_Selected.zip'
source_path = Path('output/manufacturing-review') / f'{prefix}_Gerber.zip'
excluded = 'Drill_PTH_Through_Via.DRL'
members = {}
with zipfile.ZipFile(source_path) as original, zipfile.ZipFile(selected_path, 'w', zipfile.ZIP_DEFLATED) as selected:
    if excluded not in original.namelist():
        raise SystemExit('Combined PTH/Via subset relationship requires a fresh audit')
    for name in original.namelist():
        if name == excluded:
            continue
        data = original.read(name)
        selected.writestr(name,data)
        members[name] = hashlib.sha256(data).hexdigest()
with zipfile.ZipFile(selected_path) as selected:
    if selected.testzip() is not None or set(selected.namelist()) != set(members):
        raise SystemExit('Selected CAM archive integrity failed')
    if any(hashlib.sha256(selected.read(name)).hexdigest() != digest for name,digest in members.items()):
        raise SystemExit('Selected CAM archive geometry mismatch')
files = {selected_path:'manufacturing/'+selected_path.name}
for suffix in ['BOM.csv','CPL.csv','BOM_UTF8.csv','CPL_UTF8.csv','iBOM.html']:
    path = Path('output/manufacturing-review') / f'{prefix}_{suffix}'
    files[path] = 'assembly/'+path.name
project = Path('output/easyeda-pro/mcu-peripheral-test-board')
for path in project.rglob('*'):
    if path.is_file():
        files[path] = 'native/'+str(path.relative_to(project))
for name in ['docs/reviews/release-status.md','docs/reviews/release-checklist.md','docs/reviews/human-review-handoff.md',
             'docs/reviews/release-signoff.json','docs/reviews/bringup-test-plan.md','docs/design/pcb-layout.md',
             'reports/release-status.json','reports/pcb-programmatic-audit.json','reports/manufacturing-programmatic-audit.json',
             'reports/board-edge-pad-audit.json','reports/native-checkpoint.json','output/review/candidate-manifest.json']:
    path = Path(name)
    if not path.is_file():
        raise SystemExit(f'Missing review-package input: {path}')
    files[path] = 'review/'+path.name
manifest = {
    'status':'REVIEW_ONLY',
    'candidateSha256':status['candidateSha256'],
    'programmaticChecksPassed':True,
    'fabricationReleased':status['fabricationReleased'],
    'openMandatoryGates':[name for name,gate in status['mandatoryGates'].items() if not gate['complete']],
    'camSelection':{'source':str(source_path),'selected':selected_path.name,'excludedDuplicateDrill':excluded,'memberSha256':members},
    'files':{name:hashlib.sha256(path.read_bytes()).hexdigest() for path,name in files.items()}
}
manifest_path = destination / 'manifest.json'
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
archive_path = destination / f'{prefix}_Review.zip'
with zipfile.ZipFile(archive_path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
    archive.write(manifest_path,'manifest.json')
    for path,name in files.items():
        archive.write(path,name)
with zipfile.ZipFile(archive_path) as archive:
    if archive.testzip() is not None:
        raise SystemExit('Review archive CRC validation failed')
receipt = {'archive':str(archive_path),'bytes':archive_path.stat().st_size,
           'sha256':hashlib.sha256(archive_path.read_bytes()).hexdigest(),'candidateSha256':status['candidateSha256'],
           'status':'REVIEW_ONLY','fabricationReleased':status['fabricationReleased'],'files':len(files)+1}
Path('reports/fabrication-review-package.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
