const specification = __CLI__.args.specification;
const addedPins = __CLI__.args.addedPins;
let tab = await eda.dmt_EditorControl.openDocument(specification.pages[4].uuid);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('IO page unavailable');
const old = (await eda.sch_PrimitiveComponent.getAll('part')).find(part=>part.getState_Designator()==='J11');
if (old && !await eda.sch_PrimitiveComponent.delete(old.getState_PrimitiveId())) throw new Error('Old GPIO header removal failed');
await eda.sch_Document.save();
tab = await eda.dmt_EditorControl.openDocument(specification.pages[0].uuid);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('MCU page unavailable');
const mcu = (await eda.sch_PrimitiveComponent.getAll('part')).find(part=>part.getState_Designator()==='U1');
const current = await eda.dmt_Schematic.getCurrentSchematicPageInfo();
const made = [];
for (const pin of await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(mcu.getState_PrimitiveId())) {
  const number = pin.getState_PinNumber();
  const net = addedPins[number];
  if (!net) continue;
  const nc = await eda.sch_SourcePin.setNoConnect({projectId:specification.projectUuid,schematicName:'MCU Peripheral Board',pageName:current.name,primitiveId:mcu.getState_PrimitiveId(),pinId:pin.getState_PrimitiveId(),noConnect:false});
  if (!nc.ok) throw new Error(`NC removal failed U1.${number}`);
  await eda.sch_Document.waitForAllDocsConsistent();
  const angle = pin.getState_Rotation()*Math.PI/180;
  const x = pin.getState_X(), y=pin.getState_Y();
  const endX = Math.round(x+Math.cos(angle)*45), endY=Math.round(y+Math.sin(angle)*45);
  try {
  await eda.sch_PrimitiveWire.create([x,y,endX,endY]);
  } catch (error) { throw new Error(`Expansion wire U1.${number} ${x},${y} to ${endX},${endY}: ${error.message}`); }
  let marker;
  try { marker=await eda.sch_PrimitiveComponent.createNetPort('BI',net,endX,endY,pin.getState_Rotation()); }
  catch (error) { throw new Error(`Expansion port U1.${number} ${net}: ${error.message}`); }
  const name=(await eda.sch_PrimitiveAttribute.getAll(marker.getState_PrimitiveId())).find(item=>item.getState_Key()==='Name');
  if (name) await eda.sch_PrimitiveAttribute.modify(name.getState_PrimitiveId(),{valueVisible:true,keyVisible:false,fontSize:6});
  made.push({number,net});
}
await eda.sch_Document.waitForAllDocsConsistent();
await eda.sch_Document.save();
return {added:made};
