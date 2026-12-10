import concurrent.futures
import hashlib
import json
import subprocess
from pathlib import Path


asset_url = 'https://api.github.com/repos/freerouting/freerouting/releases/assets/792254087'
expected_size = 23049014
expected_sha256 = 'dafccebde17577c6752e755eaba40504a6b37df03842b57be8b1bc9d17132445'
scratch = Path('/tmp/mcu-router-download')
scratch.mkdir(exist_ok=True)
headers = subprocess.run(['curl', '-fsSI', '--connect-timeout', '12', '--max-time', '30',
                          '-H', 'Accept: application/octet-stream', asset_url],
                         capture_output=True, text=True, check=True).stdout
redirects = [line.split(': ', 1)[1] for line in headers.splitlines() if line.lower().startswith('location: ')]
if len(redirects) != 1:
    raise RuntimeError('Expected one official release asset redirect')
download_url = redirects[0]
chunk_size = 262144


def fetch_chunk(index):
    start = index * chunk_size
    end = min(start + chunk_size, expected_size) - 1
    target = scratch / f'{index:04d}.part'
    if target.exists() and target.stat().st_size == end - start + 1:
        return index
    for attempt in range(3):
        result = subprocess.run(['curl', '-fsS', '--connect-timeout', '12', '--max-time', '45',
                                 '-H', f'Range: bytes={start}-{end}', download_url, '-o', str(target)],
                                capture_output=True, text=True)
        if result.returncode == 0 and target.stat().st_size == end - start + 1:
            return index
    raise RuntimeError(f'Chunk {index} failed: {result.stderr.strip()}')


count = (expected_size + chunk_size - 1) // chunk_size
with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
    for index in executor.map(fetch_chunk, range(count)):
        print(f'chunk {index + 1}/{count}', flush=True)
archive = scratch / 'freerouting-cli-2.6.0-linux-x64.tar.gz'
with archive.open('wb') as output:
    for index in range(count):
        output.write((scratch / f'{index:04d}.part').read_bytes())
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
report = dict(asset=asset_url, archive=str(archive), size=archive.stat().st_size,
              sha256=digest, expectedSha256=expected_sha256, passed=digest == expected_sha256)
Path('reports/router-download-verification.json').write_text(json.dumps(report, indent=2) + '\n')
if not report['passed']:
    raise RuntimeError('Official router archive SHA-256 mismatch')
subprocess.run(['tar', '-tzf', str(archive)], check=True, stdout=subprocess.DEVNULL)
destination = Path.home() / '.local/share/easyeda-mcp/routers/freerouting-2.6.0'
destination.mkdir(parents=True, exist_ok=True)
subprocess.run(['tar', '-xzf', str(archive), '-C', str(destination)], check=True)
print(json.dumps(report), flush=True)
