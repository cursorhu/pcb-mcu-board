const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
for (const [namespace,key] of [['pcb_PrimitiveLine','deleteLines'],['pcb_PrimitiveVia','deleteVias']]) {
  const all = await eda[namespace].getAll();
  for (const item of args[key]) {
    const actual = all.find(primitive=>primitive.primitiveId===item.id);
    if (!actual || actual.net!==item.net) throw new Error(`Patch precondition failed: ${item.id}`);
  }
}
if (args.deleteLines.length && !await eda.pcb_PrimitiveLine.delete(args.deleteLines.map(line=>line.id))) throw new Error('Line deletion failed');
if (args.deleteVias.length && !await eda.pcb_PrimitiveVia.delete(args.deleteVias.map(via=>via.id))) throw new Error('Via deletion failed');
await eda.pcb_Document.save();
return {deletedLines:args.deleteLines,deletedVias:args.deleteVias};
