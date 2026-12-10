const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const existing = await eda.pcb_PrimitiveRegion.getAll();
const created = [];
for (const [index, position] of [[-45,35],[45,35],[-45,-35],[45,-35]].entries()) {
  const name = `MH${index+1}_D6.5_KEEPOUT`;
  if (existing.some(region=>region.getState_RegionName()===name)) continue;
  const polygon = eda.pcb_MathPolygon.createPolygon(['CIRCLE', position[0]/0.0254, position[1]/0.0254, 3.25/0.0254]);
  const region = await eda.pcb_PrimitiveRegion.create(12,polygon,[2,5,6,7,8],name,0,true);
  if (!region) throw new Error(`Keepout failed: ${name}`);
  created.push({name,id:region.getState_PrimitiveId(),source:region.getState_ComplexPolygon().getSource(),rules:region.getState_RuleType()});
}
await eda.pcb_Document.save();
return {created};
