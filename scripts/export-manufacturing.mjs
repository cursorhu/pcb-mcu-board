import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const prefix = 'MCU_RevB_REVIEW_ONLY';
const outDir = resolve('output/manufacturing-review');
mkdirSync(outDir, { recursive:true });
const files = [];
function invoke(argumentFile, argumentsObject) {
  writeFileSync(argumentFile,JSON.stringify(argumentsObject));
  const response = spawnSync(process.execPath,['scripts/eda-invoke.mjs','scripts/eda-export-fab.js',argumentFile],{
    encoding:'utf8',maxBuffer:16*1024*1024
  });
  if (response.status !== 0) throw new Error(response.stderr || response.stdout);
  const result = JSON.parse(response.stdout);
  if (!result.ok) throw new Error(`Fabrication invocation failed: ${argumentsObject.kind}`);
  return result.value;
}
for (const [kind, suffix] of [['gerber','Gerber.zip'], ['bom','BOM.csv'], ['cpl','CPL.csv'], ['ibom','iBOM.html']]) {
  const argumentFile = join(tmpdir(), `mcu-fab-${process.pid}-${kind}.json`);
  const staged = invoke(argumentFile,{kind,prefix});
  if (staged.kind !== kind || !staged.staged || !staged.size) throw new Error(`Export failed: ${kind}`);
  const chunks = [];
  for (let offset=0;offset<staged.size;offset+=2097152) {
    const chunk = invoke(argumentFile,{kind,prefix,action:'chunk',offset});
    const bytes = Buffer.from(chunk.base64,'base64');
    if (chunk.kind!==kind || chunk.offset!==offset || bytes.length!==chunk.size) throw new Error(`Export chunk mismatch: ${kind}`);
    chunks.push(bytes);
  }
  const bytes = Buffer.concat(chunks);
  if (bytes.length !== staged.size) throw new Error(`Export size mismatch: ${kind}`);
  const path = join(outDir,`${prefix}_${suffix}`);
  writeFileSync(path,bytes);
  files.push({kind,path,bytes:bytes.length,sha256:createHash('sha256').update(bytes).digest('hex')});
}
console.log(JSON.stringify({ok:true,transport:'native_cli',prefix,files,errors:[]},null,2));
