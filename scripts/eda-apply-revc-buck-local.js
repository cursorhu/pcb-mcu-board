const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (projectId !== 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe') throw new Error('Unexpected project');
for (const source of args.remove) {
  const actual = await eda.pcb_PrimitiveLine.get(source.id);
  if (!actual || actual.net !== source.net || actual.layer !== 2 ||
      [['startX','x1'],['startY','y1'],['endX','x2'],['endY','y2'],['lineWidth','width']]
        .some(([key, recorded]) => Math.abs(actual[key] - source[recorded]) > .01)) throw new Error(`Copper changed: ${source.id}`);
}
for (const source of args.pours) {
  const actual = await eda.pcb_PrimitivePour.get(source.id);
  if (!actual || actual.getState_PourName() !== source.name || actual.getState_Net() !== source.net ||
      JSON.stringify(actual.getState_ComplexPolygon().getSource()) !== JSON.stringify(source.before)) throw new Error(`Pour changed: ${source.name}`);
}
await eda.pcb_PrimitiveLine.delete(args.remove.map(source => source.id));
for (const trace of args.add) {
  if (!await eda.pcb_PrimitiveLine.create(trace.net, 2, ...trace.start, ...trace.end, trace.width)) throw new Error(`Track creation failed: ${trace.net}`);
}
for (const pour of args.pours) {
  if (!await eda.pcb_PrimitivePour.modify(pour.id, {complexPolygon:eda.pcb_MathPolygon.createPolygon(pour.rectangle),
    pourPriority:pour.priority, preserveSilos:false})) throw new Error(`Pour modification failed: ${pour.name}`);
}
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000});
if (!persist.ok) throw new Error('Buck copper persistence failed');
return {removed:args.remove.length, added:args.add.length, pours:args.pours.map(pour=>pour.name), persist};
