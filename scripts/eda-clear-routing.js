const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const cleared = {};
for (const namespace of ['pcb_PrimitiveLine','pcb_PrimitiveArc']) {
  const items = await eda[namespace].getAll();
  const ids = items.filter(item=>[1,2,15,16].includes(item.getState_Layer())).map(item=>item.getState_PrimitiveId());
  if (ids.length) await eda[namespace].delete(ids);
  cleared[namespace] = ids.length;
}
const vias = await eda.pcb_PrimitiveVia.getAllPrimitiveId();
if (vias.length) await eda.pcb_PrimitiveVia.delete(vias);
cleared.vias = vias.length;
await eda.pcb_Document.save();
return cleared;
