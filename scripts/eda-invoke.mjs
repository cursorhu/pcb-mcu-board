import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join, resolve } from 'node:path';
import { tmpdir } from 'node:os';

const projectRoot = fileURLToPath(new URL('..', import.meta.url));
const cli = resolve(projectRoot, 'scripts/eda-cli.sh');
const projectPath = resolve(projectRoot, process.env.EDA_PROJECT_PATH ?? 'output/easyeda-pro/mcu-peripheral-test-board/MCU Peripheral Test Board.eprj3');
const [codeFile, argumentFile] = process.argv.slice(2);
if (!codeFile) throw new Error('Usage: node scripts/eda-invoke.mjs CODE_FILE [ARGUMENT_FILE]');
const sessions = spawnSync('bash', [cli, 'session', 'list'], { encoding: 'utf8' });
if (sessions.status !== 0) throw new Error(sessions.stderr || sessions.stdout);
const sessionResult = JSON.parse(sessions.stdout);
const matches = sessionResult.value.filter(session => session.status === 'alive' &&
  (process.env.EDA_SESSION_ID ? session.sessionId === process.env.EDA_SESSION_ID : session.path === projectPath));
if (matches.length !== 1) throw new Error(`Expected one active project session; found ${matches.length}`);
const options = ['invoke', '--session', matches[0].sessionId, '--ext-uuid', 'eda', '--timeout', '900000', '--code-file', resolve(codeFile)];
let temporaryDirectory;
if (argumentFile) {
  const argumentText = readFileSync(argumentFile, 'utf8');
  const argumentsObject = JSON.parse(argumentText);
  if (Buffer.byteLength(argumentText) > 32768) {
    temporaryDirectory = mkdtempSync(join(tmpdir(), 'mcu-eda-invoke-'));
    const generatedPath = join(temporaryDirectory, 'invoke.js');
    writeFileSync(generatedPath, `return await (async (__CLI__) => {\n${readFileSync(codeFile, 'utf8')}\n})(${JSON.stringify({args:argumentsObject})});\n`);
    options[options.indexOf('--code-file')+1] = generatedPath;
  } else {
    options.push('--args', argumentText);
  }
}
const response = spawnSync('bash', [cli, ...options], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
if (temporaryDirectory) rmSync(temporaryDirectory, {recursive:true});
if (response.error) throw response.error;
process.stdout.write(response.stdout ?? '');
process.stderr.write(response.stderr ?? '');
if (response.status !== 0) process.exit(response.status ?? 1);
const result = JSON.parse(response.stdout);
if (!result.ok || result.value?.ok === false) process.exitCode = 1;
