const args = __CLI__.args;
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (projectId !== args.projectId) throw new Error('Unexpected project');
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
await eda.dmt_EditorControl.activateDocument(tab);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const parts = await eda.pcb_PrimitiveComponent.getAll();
const ref = args.ref ?? 'J5';
if (!['J5','C3'].includes(ref)) throw new Error(`Unsupported local change: ${ref}`);
const oldHeader = parts.find(part => part.designator === ref);
const exact = '33e8cc7ded32af82';
if (!oldHeader || (ref === 'J5' && !['1fba60eeb7003c62',exact].includes(oldHeader.footprint?.uuid))) {
  throw new Error(`Unexpected original footprint for ${ref}`);
}
const oldLines = new Map((await eda.pcb_PrimitiveLine.getAll()).map(line => [line.primitiveId, line]));
for (const line of args.deleteLines) {
  const original = oldLines.get(line.id);
  if (!original || original.net !== line.net || original.layer !== line.layer) throw new Error(`Unexpected native track ${line.id}`);
}
if (ref === 'J5' && oldHeader.footprint.uuid !== exact && !await eda.pcb_Document.importChanges('9b1ef864e3e9bf8c',true)) {
  throw new Error('Cannot sync the XH header from the schematic');
}
const imported = await eda.pcb_PrimitiveComponent.getAll();
const oldPoses = new Map(parts.filter(part => part.designator !== ref).map(part => [part.designator, [part.x,part.y,part.rotation,part.layer].join(':')]));
if (imported.length !== parts.length || imported.some(part => part.designator !== ref && oldPoses.get(part.designator) !== [part.x,part.y,part.rotation,part.layer].join(':'))) {
  throw new Error('Unexpected component placement change');
}
const header = imported.find(part => part.designator === ref);
if (ref === 'J5' && (header?.footprint?.uuid !== exact || header.getState_SupplierId() !== 'C2908601')) {
  throw new Error('Exact HCTL XH-3A footprint not present');
}
const {x,y,rot,layer} = args.pose;
if (!await eda.pcb_PrimitiveComponent.modify(header.primitiveId,{x,y,rotation:rot,layer})) throw new Error(`Cannot place ${ref}`);
const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(header.primitiveId);
if (pins.length !== args.pins.length || args.pins.some(expected => !pins.some(pin =>
  pin.getState_PadNumber() === expected.n && pin.getState_Net() === expected.net &&
  Math.hypot(pin.getState_X()-expected.x,pin.getState_Y()-expected.y) < .15 &&
  Math.abs(pin.getState_Pad()[1]-expected.pad[1]) < .15))) {
  await eda.pcb_PrimitiveComponent.modify(header.primitiveId,{x:header.x,y:header.y,rotation:header.rotation,layer:header.layer});
  throw new Error(`${ref} pad geometry or pinout mismatch`);
}
const current = new Map((await eda.pcb_PrimitiveLine.getAll()).map(line => [line.primitiveId,line]));
if (args.deleteLines.some(line => current.get(line.id)?.net !== line.net)) throw new Error('Copper changed during synchronization');
if (!await eda.pcb_PrimitiveLine.delete(args.deleteLines.map(line => line.id))) throw new Error('Cannot remove superseded copper');
const added = [];
for (const line of args.addLines) {
  const track = await eda.pcb_PrimitiveLine.create(line.net,line.layer,line.x1,line.y1,line.x2,line.y2,line.width,true);
  if (!track) throw new Error(`Cannot add ${line.net} track`);
  added.push(track.getState_PrimitiveId());
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000});
if (!persist.ok) throw new Error('PCB save did not persist');
return {ref,footprint:header.footprint.uuid,pose:args.pose,removed:args.deleteLines.map(line => line.id),added,persist};
