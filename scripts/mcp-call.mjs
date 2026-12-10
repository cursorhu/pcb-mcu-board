import { pathToFileURL, fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

const toolRoot = process.env.EDA_TOOL_ROOT ?? '/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools';
const sdkRoot = resolve(toolRoot, 'easyeda-all-in-one-mcp/node_modules/@modelcontextprotocol/sdk/dist/esm');
const { Client } = await import(pathToFileURL(resolve(sdkRoot, 'client/index.js')));
const { StdioClientTransport } = await import(pathToFileURL(resolve(sdkRoot, 'client/stdio.js')));
const [toolName, argumentText = '{}'] = process.argv.slice(2);
if (!toolName) throw new Error('Usage: node scripts/mcp-call.mjs TOOL [JSON_ARGUMENTS]');
const client = new Client({ name: 'mcu-peripheral-board', version: '0.1.0' });
const transport = new StdioClientTransport({
  command: 'bash',
  args: [fileURLToPath(new URL('./easyeda-mcp.sh', import.meta.url))],
  stderr: 'inherit',
});
try {
  await client.connect(transport);
  const response = toolName === 'tools/list'
    ? await client.listTools()
    : await client.callTool({ name: toolName, arguments: JSON.parse(argumentText) }, undefined, { timeout: 900000 });
  console.log(JSON.stringify(response, null, 2));
  if (response.isError) process.exitCode = 1;
  for (const item of response.content ?? []) {
    if (item.type !== 'text') continue;
    let result;
    try { result = JSON.parse(item.text); } catch { continue; }
    if (result.error || result.__error) process.exitCode = 1;
  }
} finally {
  await client.close();
}
