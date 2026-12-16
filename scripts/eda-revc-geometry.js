const specification = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const horizontal=specification.width/2/.0254, vertical=specification.height/2/.0254, chamfer=specification.chamfer/.0254;
const outline = [ -horizontal+chamfer,-vertical,'L',horizontal-chamfer,-vertical,horizontal,-vertical+chamfer,horizontal,vertical-chamfer,horizontal-chamfer,vertical,-horizontal+chamfer,vertical,-horizontal,vertical-chamfer,-horizontal,-vertical+chamfer,-horizontal+chamfer,-vertical];
for (const item of await eda.pcb_PrimitivePolyline.getAll()) {
  if (item.getState_Layer()===11) await eda.pcb_PrimitivePolyline.modify(item.getState_PrimitiveId(),{polygon:eda.pcb_MathPolygon.createPolygon(outline)});
}
const holes=(await eda.pcb_PrimitivePad.getAll()).filter(item=>/^MH/.test(item.getState_PadNumber()));
const regions=await eda.pcb_PrimitiveRegion.getAll();
for (const [index,position] of specification.mountingHoles.entries()) {
  const hole=holes.find(item=>item.getState_PadNumber()===`MH${index+1}`);
  if (!hole) throw new Error('Mounting hole unavailable');
  await eda.pcb_PrimitivePad.modify(hole.getState_PrimitiveId(),{x:position[0]/.0254,y:position[1]/.0254,pad:['ELLIPSE',specification.mountingHoleDiameter/.0254,specification.mountingHoleDiameter/.0254],hole:['ROUND',specification.mountingHoleDiameter/.0254]});
  const region=regions.find(item=>item.getState_RegionName()===`MH${index+1}_D4_KEEPOUT`) ?? regions[index];
  if (!region) throw new Error('Mounting keepout unavailable');
  await eda.pcb_PrimitiveRegion.modify(region.getState_PrimitiveId(),{complexPolygon:eda.pcb_MathPolygon.createPolygon(['CIRCLE',position[0]/.0254,position[1]/.0254,specification.mountingKeepoutDiameter/2/.0254]),regionName:`MH${index+1}_D4_KEEPOUT`});
}
for (const pour of await eda.pcb_PrimitivePour.getAll()) {
  if ([15,16].includes(pour.getState_Layer())) await eda.pcb_PrimitivePour.modify(pour.getState_PrimitiveId(),{complexPolygon:eda.pcb_MathPolygon.createPolygon(['R',-horizontal+20,vertical-20,horizontal*2-40,vertical*2-40,0,0])});
  else await eda.pcb_PrimitivePour.delete(pour.getState_PrimitiveId());
}
const strings=await eda.pcb_PrimitiveString.getAll();
if (strings.length) await eda.pcb_PrimitiveString.delete(strings.map(item=>item.getState_PrimitiveId()));
await eda.pcb_Document.save();
return {outline,holes:specification.mountingHoles};
