const identity = {projectId:'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe',schematicName:'MCU Peripheral Board',pageName:'P1'};
const tab = await eda.dmt_EditorControl.openDocument('88852289654435b6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('MCU sheet unavailable');
const before = await eda.sch_SourcePrimitiveComponent.get({...identity,designator:'U1'});
if (!before.ok) throw new Error(JSON.stringify(before));
if (before.value.properties['Manufacturer Part'] === 'STM32G431VBT6') throw new Error('G431 already installed; inspect state before retry');
const replaced = await eda.sch_SourcePrimitiveComponent.replace({...identity,primitiveId:before.value.primitiveId,libraryUuid:'0819f05c4eef4c71ace90d822a990e87',name:'STM32G431VBT6'});
let created;
if (!replaced.ok) {
  if (replaced.error.code !== 'REPLACE_REJECTED') return {before,replaced};
  const devices = await eda.lib_Device.getByLcscIds(['C529359']);
  const device = devices.find(item => item.otherProperty?.['Supplier Part'] === 'C529359');
  if (!device) throw new Error('Exact G431 device unavailable');
  const primitive = await eda.sch_PrimitiveComponent.create(device,before.value.x,before.value.y,undefined,before.value.rotation,before.value.mirror,true,true);
  await eda.sch_PrimitiveComponent.delete(before.value.primitiveId);
  created = await eda.sch_PrimitiveComponent.modify(primitive.getState_PrimitiveId(),{designator:'U1',uniqueId:before.value.properties['Unique ID']});
}
const consistent = await eda.sch_Document.waitForAllDocsConsistent();
await eda.sch_Document.save();
const persisted = await eda.sch_SourceDocument.waitForPersistReady({projectId:identity.projectId,timeoutMs:60000});
const after = await eda.sch_SourcePrimitiveComponent.get({...identity,designator:'U1'});
if (!after.ok || after.value.properties['Manufacturer Part'] !== 'STM32G431VBT6') throw new Error('G431 identity readback failed');
return {before,replaced,created:created?.getState_PrimitiveId(),after,consistent,persisted};
