const args = __CLI__.args;
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (projectId !== 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe') throw new Error('Unexpected project');
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
await eda.dmt_EditorControl.activateDocument(tab);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const components = new Map((await eda.pcb_PrimitiveComponent.getAll()).map(part => [part.designator, part]));
const activeCopper = new Set([1, 2, 15, 16]);
const oldLines = (await eda.pcb_PrimitiveLine.getAll()).filter(track => activeCopper.has(track.layer));
const oldVias = await eda.pcb_PrimitiveVia.getAll();
const oldArcs = (await eda.pcb_PrimitiveArc.getAll()).filter(track => activeCopper.has(track.layer));
const pours = new Map((await eda.pcb_PrimitivePour.getAll()).map(pour => [pour.getState_PrimitiveId(), pour]));
if (oldArcs.length || components.size !== args.expectedParts.length) throw new Error('PCB inventory changed');
const sameIds = (found, expected) => found.length === expected.length && found.every(id => expected.includes(id));
if (!sameIds(oldLines.map(track => track.primitiveId), args.expectedLineIds) || !sameIds(oldVias.map(via => via.primitiveId), args.expectedViaIds)) throw new Error('Copper changed since the layout snapshot');
for (const expected of args.expectedParts) {
  const part = components.get(expected.des);
  if (!part || part.primitiveId !== expected.id || Math.hypot(part.x - expected.x, part.y - expected.y) > .005 || part.layer !== expected.layer || Math.abs(part.rotation - expected.rot) > .005) {
    throw new Error(`Source placement changed: ${expected.des}`);
  }
}
if (!args.qualifiedOffline || !args.routeText || !args.expectedParts.length) throw new Error('A complete prequalified transaction is required');
const snapshotPours = (args.powerPours ?? []).map(specification => {
  const source = pours.get(specification.id);
  if (!source || source.getState_Net() !== specification.net) throw new Error(`Unexpected power pour: ${specification.id}`);
  return specification;
});
const beforeDrc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
const violationTypes = result => result.violations.map(item => item.errorType).sort().join('|');
if (beforeDrc.failedItems || violationTypes(beforeDrc) !== args.expectedDrcTypes.slice().sort().join('|')) throw new Error('Source DRC differs from the qualified baseline');
const must = (result, operation) => {
  if (!result) throw new Error(`Native PCB operation failed: ${operation}`);
};
async function clearCopper() {
  const lines = (await eda.pcb_PrimitiveLine.getAll()).filter(track => activeCopper.has(track.layer)).map(track => track.primitiveId);
  const vias = (await eda.pcb_PrimitiveVia.getAll()).map(via => via.primitiveId);
  if (lines.length) must(await eda.pcb_PrimitiveLine.delete(lines), 'delete copper lines');
  if (vias.length) must(await eda.pcb_PrimitiveVia.delete(vias), 'delete vias');
}
async function restoreCopper(text) {
  must(await eda.pcb_Document.importAutoRouteSesFile(new File([text], 'route.ses', {type:'text/plain'})), 'import SES');
}
async function save() {
  await eda.pcb_Document.save();
  const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000});
  if (!persist.ok) throw new Error('PCB persistence failed');
  return persist;
}
async function modifyPosition(reference, position) {
  const id = components.get(reference).primitiveId;
  must(await eda.pcb_PrimitiveComponent.modify(id, {x:position.x, y:position.y}), reference);
  const actual = await eda.pcb_PrimitiveComponent.get(id);
  if (Math.hypot(actual.x-position.x, actual.y-position.y) > .01) throw new Error(`Placement mismatch: ${reference}`);
}
async function modifyPour(specification, polygon) {
  const shape = eda.pcb_MathPolygon.createPolygon(polygon);
  must(await eda.pcb_PrimitivePour.modify(specification.id, {complexPolygon:shape}), specification.id);
}
let drc;
try {
  await clearCopper();
  for (const [reference, position] of Object.entries(args.place)) await modifyPosition(reference, position);
  for (const specification of snapshotPours) await modifyPour(specification, specification.after);
  await restoreCopper(args.routeText);
  await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
  drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
  if (drc.failedItems || drc.violations.some(item => item.errorType !== 'No Connection' || item.obj1Type !== 'Copper Region(Filled)')) {
    const counts = drc.violations.reduce((values, item) => ({...values, [item.errorType]:(values[item.errorType] ?? 0) + 1}), {});
    throw new Error(JSON.stringify({failedItems:drc.failedItems, counts, violations:drc.violations.slice(0,24)}));
  }
} catch (error) {
  must(await eda.dmt_EditorControl.closeDocument(tab), 'discard unsaved PCB edits');
  throw new Error(`Candidate rejected: ${error.message}`);
}
return {moved:Object.keys(args.place), beforeReopenDrc:drc.violations, fabricationReleased:false, persist:await save()};
