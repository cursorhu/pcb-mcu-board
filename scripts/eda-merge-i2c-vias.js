const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const remove = await eda.pcb_PrimitiveVia.get('770547ab3b22911d');
const keep = await eda.pcb_PrimitiveVia.get('e6d7e061b5d97d5a');
if (remove?.net!=='I2C_SCL' || keep?.net!=='I2C_SCL') throw new Error('I2C via merge precondition failed');
const changes = [];
for (const line of await eda.pcb_PrimitiveLine.getAll()) {
  if (line.net!=='I2C_SCL') continue;
  const start = Math.hypot(line.startX-remove.x,line.startY-remove.y)<0.05;
  const end = Math.hypot(line.endX-remove.x,line.endY-remove.y)<0.05;
  if (!start && !end) continue;
  const opposite = start ? [line.endX,line.endY] : [line.startX,line.startY];
  if (Math.hypot(opposite[0]-keep.x,opposite[1]-keep.y)<0.05) {
    await eda.pcb_PrimitiveLine.delete([line.primitiveId]);
    changes.push({id:line.primitiveId,deleted:true});
    continue;
  }
  const properties = start ? {startX:keep.x,startY:keep.y} : {endX:keep.x,endY:keep.y};
  await eda.pcb_PrimitiveLine.modify(line.primitiveId,properties);
  changes.push({id:line.primitiveId,...properties});
}
await eda.pcb_PrimitiveVia.delete([remove.primitiveId]);
await eda.pcb_Document.save();
return {removed:remove.primitiveId,kept:keep.primitiveId,changes};
