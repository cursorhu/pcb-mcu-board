import hashlib
import json
from pathlib import Path


root = Path('docs/evidence')
sources = {}
for result_file in sorted(root.glob('*results.json')):
    result = json.loads(result_file.read_text())
    for record in result if isinstance(result, list) else []:
        if record.get('path') and record.get('status') == 'downloaded-and-pdf-validated':
            sources.setdefault(record['path'], []).append({'recordFile': str(result_file), **record})
entries = []
issues = []
for source in sorted(root.glob('*.pdf')):
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    records = sources.get(str(source), [])
    for record in records:
        if record['sha256'] != digest:
            issues.append({'file': str(source), 'issue': 'source_record_hash_mismatch', 'record': record['recordFile']})
    entries.append({'file': str(source), 'bytes': source.stat().st_size, 'sha256': digest,
                    'sources': records, 'sourceTraceability': 'linked' if records else 'source_record_pending',
                    'textExtract': str(source.with_suffix('.txt')) if source.with_suffix('.txt').exists() else None})
result = {'date': '2026-12-10', 'recordedHashesPassed': not issues, 'issues': issues, 'pdfCount': len(entries),
          'unlinkedFiles': [entry['file'] for entry in entries if not entry['sources']], 'documents': entries,
          'qualificationScope': 'Archived document identity and existing download provenance; engineering qualification tracked separately'}
Path('docs/evidence/manifest.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({key: result[key] for key in ['recordedHashesPassed', 'pdfCount', 'unlinkedFiles', 'issues']}))
raise SystemExit(bool(issues))
