const specification = __CLI__.args.specification ?? __CLI__.args;
const replaced = new Set(__CLI__.args.replaceRefs ?? ['J5','J7','J11','J12','J13']);
const removed = new Set(__CLI__.args.removeRefs ?? ['J2','J4','J6','J8','J9','J10']);
const created = [];
for (const sheet of specification.pages) {
  const tab = await eda.dmt_EditorControl.openDocument(sheet.uuid);
  if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('Sheet unavailable');
  const parts = await eda.sch_PrimitiveComponent.getAll('part');
  for (const part of parts) {
    if (replaced.has(part.getState_Designator()) || removed.has(part.getState_Designator())) {
      await eda.sch_PrimitiveComponent.delete(part.getState_PrimitiveId());
    }
  }
  for (const part of sheet.components) {
    if (!replaced.has(part.ref) && !['D7','R40'].includes(part.ref)) continue;
    if (parts.some(existing=>existing.getState_Designator()===part.ref) && !replaced.has(part.ref)) continue;
    const devices = await eda.lib_Device.getByLcscIds([part.lcsc]);
    const device = devices.find(item=>item.otherProperty?.['Supplier Part']===part.lcsc);
    if (!device) throw new Error(`Device unavailable ${part.ref}`);
    const primitive = await eda.sch_PrimitiveComponent.create(device, part.x, part.y, undefined, part.rotation, false, true, true);
    await eda.sch_PrimitiveComponent.modify(primitive.getState_PrimitiveId(), {designator:part.ref});
    created.push(part.ref);
  }
  await eda.sch_Document.save();
}
return {created};
