const args = __CLI__.args;
if (args.action === 'chunk') {
  const staged = globalThis.__mcuFabricationExport;
  if (!staged || staged.kind !== args.kind || staged.prefix !== args.prefix) throw new Error('Fabrication export cache mismatch');
  const bytes = staged.bytes.subarray(args.offset,args.offset+2097152);
  let binary = '';
  for (let offset=0;offset<bytes.length;offset+=16384) binary += String.fromCharCode(...bytes.subarray(offset,offset+16384));
  return {kind:args.kind,offset:args.offset,size:bytes.length,base64:btoa(binary)};
}
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const methods = {
  gerber: () => eda.pcb_ManufactureData.getGerberFile(`${args.prefix}_Gerber`),
  bom: () => eda.pcb_ManufactureData.getBomFile(`${args.prefix}_BOM`, 'csv'),
  cpl: () => eda.pcb_ManufactureData.getPickAndPlaceFile(`${args.prefix}_CPL`, 'csv', 'mm'),
  ibom: () => eda.pcb_ManufactureData.getInteractiveBomFile(`${args.prefix}_iBOM`)
};
if (!methods[args.kind]) throw new Error(`Unknown fabrication artifact: ${args.kind}`);
const file = await methods[args.kind]();
if (!file?.size) throw new Error(`Empty fabrication artifact: ${args.kind}`);
const bytes = new Uint8Array(await file.arrayBuffer());
globalThis.__mcuFabricationExport = {kind:args.kind,prefix:args.prefix,bytes};
return {kind:args.kind, size:bytes.length, originalName:file.name,staged:true};
