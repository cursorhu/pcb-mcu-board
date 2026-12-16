const specification = __CLI__.args.specification;
const sheet = specification.pages[__CLI__.args.pageIndex];
const tab = await eda.dmt_EditorControl.openDocument(sheet.uuid);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('Sheet unavailable');
const wires = await eda.sch_PrimitiveWire.getAll();
if (wires.length) await eda.sch_PrimitiveWire.delete(wires);
for (const type of ['netflag','netport']) {
  const markers = await eda.sch_PrimitiveComponent.getAll(type);
  if (markers.length) await eda.sch_PrimitiveComponent.delete(markers);
}
const current = await eda.dmt_Schematic.getCurrentSchematicPageInfo();
const parts = await eda.sch_PrimitiveComponent.getAll('part');
let connected = 0;
for (const part of sheet.components) {
  const primitive = parts.find(item=>item.getState_Designator()===part.ref);
  if (!primitive) throw new Error(`Missing ${part.ref}`);
  for (const pin of await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(primitive.getState_PrimitiveId())) {
    const net = part.nets[pin.getState_PinNumber()];
    if (net && pin.noConnected) {
      const result = await eda.sch_SourcePin.setNoConnect({projectId:specification.projectUuid,schematicName:'MCU Peripheral Board',pageName:current.name,primitiveId:primitive.getState_PrimitiveId(),pinId:pin.getState_PrimitiveId(),noConnect:false});
      if (!result.ok) throw new Error('NC clearing failed');
      await eda.sch_Document.waitForAllDocsConsistent();
    }
    if (!net) {
      const result = await eda.sch_SourcePin.setNoConnect({projectId:specification.projectUuid,schematicName:'MCU Peripheral Board',pageName:current.name,primitiveId:primitive.getState_PrimitiveId(),pinId:pin.getState_PrimitiveId(),noConnect:true});
      if (!result.ok) throw new Error('NC failed');
      continue;
    }
    const angle = pin.getState_Rotation()*Math.PI/180;
    const startX=pin.getState_X(), startY=pin.getState_Y();
    const endX=startX+Math.cos(angle)*25, endY=startY+Math.sin(angle)*25;
    try {
      await eda.sch_PrimitiveWire.create([startX,startY,endX,endY]);
    } catch (error) { throw new Error(`Wire ${part.ref}.${pin.getState_PinNumber()}: ${error.message}`); }
    let marker;
    try {
      marker = await eda.sch_PrimitiveComponent.createNetPort('BI',net,endX,endY,pin.getState_Rotation());
    } catch (error) { throw new Error(`Port ${part.ref}.${pin.getState_PinNumber()}: ${error.message}`); }
    const attribute = (await eda.sch_PrimitiveAttribute.getAll(marker.getState_PrimitiveId())).find(item=>item.getState_Key()==='Name');
    if (attribute) await eda.sch_PrimitiveAttribute.modify(attribute.getState_PrimitiveId(),{fontSize:6,keyVisible:false,valueVisible:true});
    connected++;
  }
}
await eda.sch_Document.waitForAllDocsConsistent();
await eda.sch_Document.save();
return {page:sheet.uuid,connected};
