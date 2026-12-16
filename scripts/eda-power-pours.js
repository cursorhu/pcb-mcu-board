const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const existing = await eda.pcb_PrimitivePour.getAll();
const made = [];
for (const specification of __CLI__.args.pours) {
  const polygon = eda.pcb_MathPolygon.createPolygon(['R', specification.x0/0.0254, specification.y1/0.0254,
    (specification.x1-specification.x0)/0.0254, (specification.y1-specification.y0)/0.0254,0,0]);
  const previous = existing.find(pour=>new RegExp(`^${specification.name}[0-9]*$`).test(pour.getState_PourName()));
  const pour = previous
    ? await eda.pcb_PrimitivePour.modify(previous.getState_PrimitiveId(),{complexPolygon:polygon,preserveSilos:false})
    : await eda.pcb_PrimitivePour.create(specification.net,specification.layer,polygon,'solid',false,specification.name,specification.priority ?? 0,6,true);
  if (!pour) throw new Error(`Power pour creation failed: ${specification.name}`);
  made.push({id:pour.getState_PrimitiveId(),...specification});
}
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId:'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe',timeoutMs:60000});
if (!persist.ok) throw new Error('Power pour persistence failed');
const regions = [];
for (const pour of await eda.pcb_PrimitivePour.getAll()) {
  if (!made.some(item=>item.id===pour.getState_PrimitiveId())) continue;
  const region = await pour.getCopperRegion();
  regions.push({id:pour.getState_PrimitiveId(),name:pour.getState_PourName(),net:pour.getState_Net(),layer:pour.getState_Layer(),fills:region?.getState_PourFills()});
}
return {made,regions,persist};
