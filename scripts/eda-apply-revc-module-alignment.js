const args = __CLI__.args;
const require = (passed, message) => { if (!passed) throw new Error(message); return passed; };
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
require(projectId === 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe', 'Unexpected project');
const tab = require(await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6'), 'PCB unavailable');
await eda.dmt_EditorControl.activateDocument(tab);
require(await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000), 'PCB not ready');
const signature = rows => JSON.stringify([...rows].sort(([first], [second]) => first.localeCompare(second)));
const lines = (await eda.pcb_PrimitiveLine.getAll()).filter(line => [1,2,15,16].includes(line.layer))
  .map(line => [line.primitiveId,line.net,line.layer,line.startX,line.startY,line.endX,line.endY,line.lineWidth]);
const vias = (await eda.pcb_PrimitiveVia.getAll()).map(via => [via.primitiveId,via.net,via.x,via.y,via.diameter,via.holeDiameter]);
const parts = (await eda.pcb_PrimitiveComponent.getAll());
const poses = parts.map(part => [part.designator,part.primitiveId,part.x,part.y,part.rotation,part.layer]);
require(signature(lines) === signature(args.baselineLines) && signature(vias) === signature(args.baselineVias) &&
        signature(poses) === signature(args.baselineParts), 'Stale PCB baseline');
const references = new Set(['C8','C9','C13','J15','R29']);
const replacements = Object.entries(args.poses);
require(replacements.length === references.size && replacements.every(([ref, pose]) => references.has(ref) &&
        parts.some(part => part.designator === ref && part.primitiveId === pose.id && part.layer === pose.layer)), 'Unexpected placement target');
const scope = new Set(replacements.flatMap(([, pose]) => pose.pins.map(pin => pin.net)));
const safeLayer = layer => [1,2,16].includes(layer);
const lineIds = new Map(lines.map(line => [line[0],line]));
require(args.deleteLines.every(id => scope.has(lineIds.get(id)?.[1]) && safeLayer(lineIds.get(id)[2])) &&
        args.lines.every(line => scope.has(line.net) && safeLayer(line.layer) && line.width >= 6), 'Unqualified copper edit');
const strings = new Map((await eda.pcb_PrimitiveString.getAll()).map(label => [label.getState_PrimitiveId(),label.getState_Text()]));
require(args.strings.every(({id,text}) => strings.get(id) === text), 'Unexpected board legend');
require(await eda.pcb_PrimitiveLine.delete(args.deleteLines), 'Cannot remove old local leads');
for (const [ref, pose] of replacements) {
  require(await eda.pcb_PrimitiveComponent.modify(pose.id, {x:pose.x,y:pose.y,rotation:pose.rot,layer:pose.layer}), `Cannot place ${ref}`);
  const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(pose.id);
  require(pins.length === pose.pins.length && pose.pins.every(expected => pins.some(pin => pin.getState_PadNumber() === expected.n &&
    pin.getState_Net() === expected.net && pin.getState_Layer() === expected.layer &&
    Math.hypot(pin.getState_X()-expected.x,pin.getState_Y()-expected.y) < .15)), `Wrong ${ref} pin geometry`);
}
for (const line of args.lines) require(
  await eda.pcb_PrimitiveLine.create(line.net,line.layer,line.x1,line.y1,line.x2,line.y2,line.width,true), `Cannot route ${line.net}`);
for (const {id,text,x,y} of args.strings) require(await eda.pcb_PrimitiveString.modify(id,{x,y}), `Cannot move ${text}`);
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
await eda.pcb_Document.startCalculatingRatline();
const ratlines = await eda.pcb_Document.getRatlines({limit:30});
require(drc.state === 'passed' && !drc.totalCount && !drc.failedItems && !ratlines.items.length && !ratlines.hasMore,
  JSON.stringify({drc:drc.violations.slice(0,15),ratlines:ratlines.items}));
await eda.pcb_Document.save();
require((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok, 'PCB did not persist');
return {moved:[...references], drc:0, ratlines:0};
