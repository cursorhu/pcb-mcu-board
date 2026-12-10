const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const relocations = [
  {id:'9f94bb7495de2af6',net:'NRST',dx:0.5,dy:-0.5},
  {id:'a2339f1d851b0090',net:'GPIO_PB1',dx:0.5,dy:0.5},
  {id:'770547ab3b22911d',net:'I2C_SCL',dx:-4,dy:4},
  {id:'46c303b8c1f0cf70',net:'SWO_JTDO',dx:-4,dy:4}
];
const moved = [];
for (const specification of relocations) {
  const via = await eda.pcb_PrimitiveVia.get(specification.id);
  if (!via || via.net !== specification.net) throw new Error(`Via repair precondition failed: ${specification.id}`);
  const attached = [];
  for (const line of await eda.pcb_PrimitiveLine.getAll()) {
    if (line.net!==via.net) continue;
    const update = {};
    if (Math.hypot(line.startX-via.x,line.startY-via.y)<0.05) {
      update.startX=line.startX+specification.dx;
      update.startY=line.startY+specification.dy;
    }
    if (Math.hypot(line.endX-via.x,line.endY-via.y)<0.05) {
      update.endX=line.endX+specification.dx;
      update.endY=line.endY+specification.dy;
    }
    if (Object.keys(update).length) {
      await eda.pcb_PrimitiveLine.modify(line.primitiveId,update);
      attached.push({id:line.primitiveId,...update});
    }
  }
  await eda.pcb_PrimitiveVia.modify(via.primitiveId,{x:via.x+specification.dx,y:via.y+specification.dy});
  moved.push({...specification,before:{x:via.x,y:via.y},attached});
}
const pgLines = (await eda.pcb_PrimitiveLine.getAll()).filter(line=>line.net==='BUCK_PG');
if (!await eda.pcb_PrimitiveLine.delete(pgLines.map(line=>line.primitiveId))) throw new Error('PG restoration deletion failed');
await eda.pcb_Document.save();
return {moved,removedPgLines:pgLines.map(line=>line.primitiveId)};
