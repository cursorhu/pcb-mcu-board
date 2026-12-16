const plan = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
const restrictions = [2, 6, 5, 7, 8];
const isMount = region => region.getState_Layer() === 12 &&
  JSON.stringify(region.getState_RuleType()) === JSON.stringify(restrictions) &&
  region.getState_ComplexPolygon().getSource()[0] === 'CIRCLE' &&
  Math.abs(region.getState_ComplexPolygon().getSource()[3] - plan.holes[0].keepoutRadius) < .002;
const existing = (await eda.pcb_PrimitiveRegion.getAll()).filter(isMount);
if (existing.length && !await eda.pcb_PrimitiveRegion.delete(existing.map(region => region.getState_PrimitiveId()))) {
  throw new Error('Old mounting keepouts could not be cleared');
}
for (const item of plan.holes) {
  const polygon = eda.pcb_MathPolygon.createPolygon(['CIRCLE', ...item.after, item.keepoutRadius]);
  if (!await eda.pcb_PrimitiveRegion.create(12, polygon, restrictions, `${item.number}_D4_KEEPOUT`)) {
    throw new Error(`Mounting keepout unavailable: ${item.number}`);
  }
}
const actual = (await eda.pcb_PrimitiveRegion.getAll()).filter(isMount)
  .map(region => region.getState_ComplexPolygon().getSource());
if (actual.length !== plan.holes.length || plan.holes.some(({after:[x, y]}) =>
  !actual.some(([, horizontal, vertical]) => Math.hypot(horizontal - x, vertical - y) < .002))) {
  throw new Error(`Mounting keepout coordinates differ: ${JSON.stringify(actual)}`);
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000});
if (!persist.ok) throw new Error('Mounting keepout persistence failed');
return {actual, persist};
