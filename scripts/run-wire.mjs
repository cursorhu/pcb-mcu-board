import { readFileSync, writeFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';

const specification = JSON.parse(readFileSync('design/board-design.json','utf8'));
const pageIndex = Number(process.argv[2]);
if (!Number.isInteger(pageIndex) || !specification.pages[pageIndex]) throw new Error('Page index required');
writeFileSync('/tmp/mcu-wire-page.js',`const specification=${JSON.stringify(specification)};\n${readFileSync('scripts/eda-wire-page.js','utf8')}`);
const onlyReferences = process.argv.slice(3);
writeFileSync('/tmp/mcu-wire-args.json',JSON.stringify({page:specification.pages[pageIndex].uuid,...(onlyReferences.length ? {onlyReferences} : {})}));
const result = spawnSync('node',['scripts/eda-invoke.mjs','/tmp/mcu-wire-page.js','/tmp/mcu-wire-args.json'],{encoding:'utf8',maxBuffer:20*1024*1024});
writeFileSync(`reports/wiring-page-${pageIndex+1}${onlyReferences.length ? '-'+onlyReferences.join('-') : ''}.json`,result.stdout);
if (result.status !== 0) throw new Error(result.stdout+result.stderr);
const response = JSON.parse(result.stdout);
console.log(JSON.stringify({page:pageIndex+1,pins:response.value.pins.length}));
