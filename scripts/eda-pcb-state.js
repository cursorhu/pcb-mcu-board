const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (!projectId) throw new Error('PCB project unavailable');
const lines = await eda.pcb_PrimitiveLine.getAll();
const vias = await eda.pcb_PrimitiveVia.getAll();
const arcs = await eda.pcb_PrimitiveArc.getAll();
const regions = await eda.pcb_PrimitiveRegion.getAll();
const pours = await eda.pcb_PrimitivePour.getAll();
const rebuilt = await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
const pouredFillCounts = [];
for (const pour of await eda.pcb_PrimitivePour.getAll()) {
  const region = await pour.getCopperRegion();
  pouredFillCounts.push({id:pour.getState_PrimitiveId(),name:pour.getState_PourName(),net:pour.getState_Net(),layer:pour.getState_Layer(),fillCount:region?.getState_PourFills()?.length ?? 0});
}
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000});
if (!persist.ok) throw new Error('PCB check persistence failed');
return {
  unit:'mil',
  rebuiltPourCount:rebuilt.length,
  pouredFillCounts,
  lines:lines.filter(line=>[1,2,15,16].includes(line.layer)).map(line=>({id:line.primitiveId,net:line.net,layer:line.layer,x1:line.startX,y1:line.startY,x2:line.endX,y2:line.endY,width:line.lineWidth})),
  vias:vias.map(via=>({id:via.primitiveId,net:via.net,x:via.x,y:via.y,diameter:via.diameter,drill:via.holeDiameter})),
  arcs:arcs.filter(arc=>[1,2,15,16].includes(arc.layer)),
  regions:regions.map(region=>({id:region.getState_PrimitiveId(),name:region.getState_RegionName(),layer:region.getState_Layer(),rules:region.getState_RuleType(),polygon:region.getState_ComplexPolygon().getSource()})),
  pours,
  stackup:await eda.pcb_Layer.getStackup(),
  rules:await eda.pcb_Drc.getCurrentRuleConfiguration(),
  netRules:await eda.pcb_Drc.getNetRules(),
  netClasses:await eda.pcb_Drc.getAllNetClasses(),
  drc,
  persist
};
