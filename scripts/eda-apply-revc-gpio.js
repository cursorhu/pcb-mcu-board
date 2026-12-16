const args = __CLI__.args;
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (projectId !== 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe') throw new Error('Unexpected project');
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
await eda.dmt_EditorControl.activateDocument(tab);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const nets = new Set(args.nets);
if (!nets.size || Array.from(nets).some(net => !/^GPIO_P[A-F]\d+$/.test(net))) throw new Error('GPIO-only transaction required');
const allowed = new Set([1,2,16]);
if (args.lines.some(line => !nets.has(line.net) || !allowed.has(line.layer) ||
    ![line.x1,line.y1,line.x2,line.y2,line.width].every(Number.isFinite) || line.width < 5.5) ||
    args.vias.some(via => !nets.has(via.net) || ![via.x,via.y].every(Number.isFinite))) throw new Error('Unqualified route geometry');
const lines = (await eda.pcb_PrimitiveLine.getAll()).filter(line => [1,2,15,16].includes(line.layer));
const vias = await eda.pcb_PrimitiveVia.getAll();
const signature = values => JSON.stringify(values.sort((first,second) => first[0].localeCompare(second[0])));
if (signature(lines.map(line => [line.primitiveId,line.net,line.layer,line.startX,line.startY,line.endX,line.endY,line.lineWidth])) !== signature(args.baselineLines) ||
    signature(vias.map(via => [via.primitiveId,via.net,via.x,via.y,via.diameter,via.holeDiameter])) !== signature(args.baselineVias)) {
  throw new Error('PCB copper changed since offline qualification');
}
const parts = await eda.pcb_PrimitiveComponent.getAll();
if (signature(parts.map(part => [part.designator,part.primitiveId,part.x,part.y,part.rotation,part.layer])) !== signature(args.baselineParts)) {
  throw new Error('PCB placement changed since offline qualification');
}
if ((await eda.pcb_PrimitiveArc.getAll()).some(arc => nets.has(arc.net))) throw new Error('GPIO arcs are outside replacement scope');
const oldLines = lines.filter(line => nets.has(line.net)).map(line => line.primitiveId);
const oldVias = vias.filter(via => nets.has(via.net)).map(via => via.primitiveId);
const check = async () => {
  await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
  const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
  if (await eda.pcb_Document.getCalculatingRatlineStatus() !== 'active') await eda.pcb_Document.startCalculatingRatline();
  const ratlines = await eda.pcb_Document.getRatlines({limit:50});
  if (drc.state !== 'passed' || drc.totalCount || drc.failedItems || drc.violations.length || ratlines.items.length || ratlines.hasMore ||
      await eda.pcb_Document.getCalculatingRatlineStatus() !== 'active') {
    throw new Error(JSON.stringify({count:drc.totalCount,failed:drc.failedItems,violations:drc.violations.slice(0,20),ratlines:ratlines.items}));
  }
};
try {
  if (oldLines.length && !await eda.pcb_PrimitiveLine.delete(oldLines)) throw new Error('Cannot remove superseded GPIO tracks');
  if (oldVias.length && !await eda.pcb_PrimitiveVia.delete(oldVias)) throw new Error('Cannot remove superseded GPIO vias');
  for (const via of args.vias) {
    if (!await eda.pcb_PrimitiveVia.create(via.net,via.x,via.y,12,24,undefined,undefined,undefined,true)) throw new Error(`Cannot add ${via.net} via`);
  }
  for (const line of args.lines) {
    if (!await eda.pcb_PrimitiveLine.create(line.net,line.layer,line.x1,line.y1,line.x2,line.y2,line.width,true)) throw new Error(`Cannot add ${line.net} track`);
  }
  await check();
} catch (error) {
  const closed = await eda.dmt_EditorControl.closeDocument(tab);
  throw new Error(`Native GPIO transaction rejected (editor closed: ${closed}): ${error.message}`);
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000});
if (!persist.ok) throw new Error('GPIO transaction save did not persist');
return {nets:[...nets],oldLines:oldLines.length,oldVias:oldVias.length,newLines:args.lines.length,newVias:args.vias.length,drc:0,ratlines:0,persist};
