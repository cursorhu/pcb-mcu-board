const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
for (const move of __CLI__.args.moves) {
  const via = await eda.pcb_PrimitiveVia.get(move.id);
  if (!via || via.net!==move.net || Math.hypot(via.x-move.before[0],via.y-move.before[1])>0.05) throw new Error('Via-clearance patch precondition failed');
  for (const {id,net,...properties} of move.lines) {
    const line = await eda.pcb_PrimitiveLine.get(id);
    if (!line || line.net!==net) throw new Error('Attached line precondition failed');
    await eda.pcb_PrimitiveLine.modify(id,properties);
  }
  await eda.pcb_PrimitiveVia.modify(move.id,{x:move.x,y:move.y});
}
await eda.pcb_Document.save();
return {moves:__CLI__.args.moves};
