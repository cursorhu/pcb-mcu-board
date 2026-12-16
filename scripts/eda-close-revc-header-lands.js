const { extensions } = __CLI__.args;
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (projectId !== 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe') throw new Error('Unexpected project');
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
await eda.dmt_EditorControl.activateDocument(tab);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const traces = new Map((await eda.pcb_PrimitiveLine.getAll()).map(line => [line.primitiveId,line]));
const pads = new Map();
for (const part of (await eda.pcb_PrimitiveComponent.getAll()).filter(part => ['J11','J12'].includes(part.designator))) {
  for (const pad of await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(part.primitiveId)) pads.set(pad.getState_PrimitiveId(),pad);
}
await eda.pcb_Document.startCalculatingRatline();
const pending = await eda.pcb_Document.getRatlines({limit:100});
if (pending.hasMore || pending.items.length !== extensions.filter(item => item.pending).length) throw new Error('Unexpected number of pending terminals');
for (const {padId,trace,pending:expectedPending,x1,y1,x2,y2} of extensions) {
  const line = traces.get(trace.id);
  const pad = pads.get(padId);
  if (pad?.getState_Net() !== trace.net || !line || JSON.stringify([line.net,line.layer,line.startX,line.startY,line.endX,line.endY,line.lineWidth]) !==
    JSON.stringify([trace.net,trace.layer,trace.x1,trace.y1,trace.x2,trace.y2,trace.width]) ||
    expectedPending !== pending.items.some(item => item.net === trace.net && [item.startId,item.endId].includes(padId) && [item.startId,item.endId].includes(trace.id)) ||
    !((x1 === trace.x1 && y1 === trace.y1) || (x1 === trace.x2 && y1 === trace.y2)) ||
    ![x1,y1,x2,y2].every(Number.isFinite) || Math.hypot(x2-x1,y2-y1)*.0254 > .39) throw new Error(`Unqualified terminal ${padId}`);
}
for (const {trace,x1,y1,x2,y2} of extensions) {
  if (!await eda.pcb_PrimitiveLine.create(trace.net,trace.layer,x1,y1,x2,y2,trace.width,true)) throw new Error(`Failed to land ${trace.net}`);
}
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
await eda.pcb_Document.startCalculatingRatline();
const ratlines = await eda.pcb_Document.getRatlines({limit:100});
if (drc.state !== 'passed' || drc.totalCount || drc.failedItems || ratlines.items.length || ratlines.hasMore) {
  throw new Error(JSON.stringify({drc:drc.violations.slice(0,20),ratlines:ratlines.items}));
}
await eda.pcb_Document.save();
const saved = await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000});
if (!saved.ok) throw new Error('PCB persistence failed');
return {extensions:extensions.length,drc:0,ratlines:0};
