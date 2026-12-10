const sheet=__CLI__.args.pages[__CLI__.args.pageIndex ?? 3];
const tab=await eda.dmt_EditorControl.openDocument(sheet.uuid);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('Page unavailable');
const all=await eda.sch_PrimitiveComponent.getAll('part');
for (const reference of (__CLI__.args.replaceReferences ?? ['D5','R27'])) {
  const previous=all.find(part=>part.getState_Designator()===reference);
  const specification=sheet.components.find(part=>part.ref===reference);
  const devices=await eda.lib_Device.getByLcscIds([specification.lcsc]);
  const device=devices.find(part=>part.otherProperty?.['Supplier Part']===specification.lcsc);
  if (!previous||!device)throw new Error(reference);
  await eda.sch_PrimitiveComponent.delete(previous.getState_PrimitiveId());
  const created=await eda.sch_PrimitiveComponent.create(device,specification.x,specification.y,undefined,specification.rotation,false,true,true);
  await eda.sch_PrimitiveComponent.modify(created.getState_PrimitiveId(),{designator:reference});
}
await eda.sch_Document.save();
return {replaced:__CLI__.args.replaceReferences ?? ['D5','R27']};
