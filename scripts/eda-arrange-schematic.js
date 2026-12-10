const specification = __CLI__.args;
const output = [];
for (const sheet of specification.pages) {
  const tab = await eda.dmt_EditorControl.openDocument(sheet.uuid);
  if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('Page unavailable');
  const components = await eda.sch_PrimitiveComponent.getAll('part');
  const installed = new Map(components.map(part => [part.getState_Designator(), part]));
  const parts = [];
  for (const part of sheet.components) {
    const primitive = installed.get(part.ref);
    if (!primitive) throw new Error(part.ref);
    if (part.ref === 'D1' || part.ref === 'J3' || part.ref === 'D3' || part.ref === 'D6') {
      await eda.sch_PrimitiveComponent.modify(primitive.getState_PrimitiveId(), {rotation:180});
    }
    await eda.sch_PrimitiveComponent.modify(primitive.getState_PrimitiveId(), {x:part.x,y:part.y});
    const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(primitive.getState_PrimitiveId());
    parts.push({ref:part.ref,id:primitive.getState_PrimitiveId(),x:part.x,y:part.y,pins:pins.map(pin=>({number:pin.getState_PinNumber(),x:pin.getState_X(),y:pin.getState_Y(),rotation:pin.getState_Rotation()}))});
  }
  await eda.sch_Document.save();
  output.push({uuid:sheet.uuid,parts});
}
return output;
