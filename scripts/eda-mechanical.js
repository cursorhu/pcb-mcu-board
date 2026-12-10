const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const existing = await eda.pcb_PrimitivePad.getAll();
const created = [];
for (const [index, position] of [[-45,35],[45,35],[-45,-35],[45,-35]].entries()) {
  const reference = `MH${index+1}`;
  if (existing.some(pad=>pad.getState_PadNumber()===reference)) continue;
  const pad = await eda.pcb_PrimitivePad.create(12, reference, position[0]/0.0254, position[1]/0.0254, 0, ['ELLIPSE',3.2/0.0254,3.2/0.0254], '', ['ROUND',3.2/0.0254], 0, 0, 0, false, 0, undefined, null, null, true);
  if (!pad) throw new Error(`Mounting hole failed: ${reference}`);
  created.push({reference,id:pad.getState_PrimitiveId(),hole:pad.getState_Hole(),metallization:pad.getState_Metallization()});
}
await eda.pcb_Document.save();
return {created};
