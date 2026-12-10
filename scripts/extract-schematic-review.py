import base64
import io
import json
import zipfile
from pathlib import Path


response = json.loads(Path('reports/schematic-native-export.json').read_text())
if not response.get('ok'):
    raise SystemExit('Schematic export failed')
output = Path('output/review')
output.mkdir(parents=True, exist_ok=True)
result = response['value']
(output / 'native-netlist.json').write_text(result['netlist'])
archive = zipfile.ZipFile(io.BytesIO(base64.b64decode(result['render']['base64'])))
for member in archive.infolist():
    destination = (output / 'schematics' / member.filename).resolve()
    if not destination.is_relative_to((output / 'schematics').resolve()):
        raise SystemExit('Unsafe archive path')
archive.extractall(output / 'schematics')
print(json.dumps({'files': archive.namelist()}))
