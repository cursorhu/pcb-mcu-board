import { readFileSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';

const specification = JSON.parse(readFileSync('design/board-design.json', 'utf8'));
const pageIndex = Number(process.argv[2]);
if (!Number.isInteger(pageIndex) || !specification.pages[pageIndex]) throw new Error('Page index required');
const template = readFileSync('scripts/eda-capture-page.js', 'utf8');
writeFileSync('/tmp/mcu-capture-page.js', `const specification=${JSON.stringify(specification)};\n${template}`);
writeFileSync('/tmp/mcu-capture-args.json', JSON.stringify({ page: specification.pages[pageIndex].uuid }));
const result = spawnSync('node', ['scripts/eda-invoke.mjs', '/tmp/mcu-capture-page.js', '/tmp/mcu-capture-args.json'], { encoding: 'utf8', maxBuffer: 20*1024*1024 });
writeFileSync(`reports/capture-page-${pageIndex+1}.json`, result.stdout);
if (result.status !== 0) throw new Error(result.stdout+result.stderr);
const response = JSON.parse(result.stdout);
console.log(JSON.stringify({page:pageIndex+1, components:response.value.components.length}));
