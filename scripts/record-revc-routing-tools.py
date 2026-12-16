import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path


extension = Path('output/tools/eext-freerouting-intergration')
commit = subprocess.run(['git', '-C', str(extension), 'rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()
paths = [*Path('skills/easyeda-cli').rglob('*'), *Path('reports/tooling').glob('freerouting-*-v2.6.0.java'),
         extension / 'README.md', extension / 'extension.json', extension / 'src/router/FreeRoutingRouter.ts',
         extension / 'src/utils/specctra.ts', extension / 'src/importer/SESImporter.ts',
         Path('reports/tooling/official-extension-tests.tap'), Path('reports/tooling/routing-quality-selfcheck.json')]
paths = [path for path in paths if path.is_file()]
report = dict(date=datetime.now().astimezone().isoformat(),
              cliSkill=dict(source='https://github.com/easyeda/easyeda-cli-skill',
                            installation='project-local via official skill installer',
                            observedRemoteHead='0bbcd31e0903db6b4ca2db35129d8a68fea27bb0',
                            revisionBinding='Installed default-branch download; content bound by local SHA-256, remote HEAD observed separately'),
              extension=dict(source='https://github.com/easyeda/eext-freerouting-intergration', commit=commit,
                             version=json.loads((extension / 'extension.json').read_text())['version'],
                             editorInstalled=False, testsPassed=25),
              nativeClient=json.loads(Path('reports/tooling/easyeda-cli-doctor.json').read_text()),
              runMode=json.loads(Path('reports/tooling/easyeda-cli-mode.json').read_text()),
              routerSource=dict(tag='v2.6.0', transport='GitHub contents API',
                                scope='RouterSettings, AutorouterSettings, OptimizerSettings, RoutingCostSettings'),
              files={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(paths)})
Path('reports/tooling/revc-routing-tools.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(dict(extensionCommit=commit, extensionTestsPassed=25, recordedFiles=len(paths)), indent=2))
