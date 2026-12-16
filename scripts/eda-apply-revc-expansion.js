const plan = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (!projectId) throw new Error('PCB project unavailable');
const same = (actual, expected) => actual.length === expected.length && actual.every((value, index) =>
  typeof value === 'number' ? Math.abs(value - expected[index]) < .001 : value === expected[index]);
const indexed = items => new Map(items.map(item => [item.primitiveId ?? item.getState_PrimitiveId(), item]));
const must = (result, name) => {
  if (!result) throw new Error(`Native PCB operation failed: ${name}`);
  return result;
};
const outline = must(await eda.pcb_PrimitivePolyline.get(plan.outline.id), 'outline');
const outlineSource = outline.getState_Polygon().getSource();
const outlineX = outlineSource.filter(value => typeof value === 'number').filter((_value, index) => index % 2 === 0);
const currentWidth = (Math.max(...outlineX) - Math.min(...outlineX)) * .0254;
if (outline.getState_Layer() !== 11 || ![48, 55, 60, plan.boardWidthMm].some(width => Math.abs(width - currentWidth) < .001)) {
  throw new Error('Outline baseline does not match');
}
const components = indexed(await eda.pcb_PrimitiveComponent.getAll());
const vias = indexed(await eda.pcb_PrimitiveVia.getAll());
const pads = indexed((await eda.pcb_PrimitivePad.getAll()).filter(item => /^MH/.test(item.getState_PadNumber())));
const regions = indexed(await eda.pcb_PrimitiveRegion.getAll());
const strings = indexed(await eda.pcb_PrimitiveString.getAll());
for (const item of plan.components) {
  const actual = components.get(item.id);
  if (actual?.designator !== item.ref) throw new Error(`Placement changed: ${item.ref}`);
}
for (const item of plan.vias) {
  const actual = vias.get(item.id);
  if (actual?.net !== item.net) throw new Error(`Via baseline changed: ${item.id}`);
}
for (const item of plan.holes) {
  if (pads.get(item.id)?.getState_PadNumber() !== item.number) throw new Error(`Mounting baseline changed: ${item.number}`);
}
for (const item of plan.strings) {
  if (strings.get(item.id)?.getState_Text() !== item.text) throw new Error(`Silkscreen baseline changed: ${item.id}`);
}
const polygon = source => eda.pcb_MathPolygon.createPolygon(source);
if (!same(outlineSource, plan.outline.after)) must(await eda.pcb_PrimitivePolyline.modify(plan.outline.id, {polygon:polygon(plan.outline.after)}), 'board edge');
for (const item of plan.holes) {
  const [x, y] = item.after;
  const pad = pads.get(item.id);
  if (Math.hypot(pad.getState_X() - x, pad.getState_Y() - y) > .1) must(await eda.pcb_PrimitivePad.modify(item.id, {x, y}), item.number);
  const source = ['CIRCLE', x, y, item.keepoutRadius];
  const region = regions.get(item.region) ?? [...regions.values()].find(other => same(other.getState_ComplexPolygon().getSource(), source));
  if (!region) must(await eda.pcb_PrimitiveRegion.create(12, polygon(source), [2, 6, 5, 7, 8], `${item.number}_D4_KEEPOUT`), item.number);
  else if (!same(region.getState_ComplexPolygon().getSource(), source)) {
    must(await eda.pcb_PrimitiveRegion.modify(region.getState_PrimitiveId(), {complexPolygon:polygon(source)}), item.region);
  }
}
for (const item of plan.components) {
  const [x, y] = item.after;
  const actual = components.get(item.id);
  if (!same([actual.x, actual.y], item.after)) must(await eda.pcb_PrimitiveComponent.modify(item.id, {x, y}), item.ref);
}
for (const item of plan.vias) {
  const [x, y] = item.after;
  const actual = vias.get(item.id);
  if (!same([actual.x, actual.y], item.after)) must(await eda.pcb_PrimitiveVia.modify(item.id, {x, y}), item.id);
}
const toTrack = line => ({id:line.primitiveId, net:line.net, layer:line.layer, width:line.lineWidth,
  x1:line.startX, y1:line.startY, x2:line.endX, y2:line.endY});
const groupKey = ({net, layer, width}) => `${net}/${layer}/${width}`;
const groupLines = lines => {
  const groups = new Map();
  for (const line of lines) {
    const key = groupKey(line);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(line);
  }
  return groups;
};
const covered = (line, groups) => {
  const pool = groups.get(groupKey(line)) ?? [];
  const dx = line.x2 - line.x1;
  const dy = line.y2 - line.y1;
  const length = Math.hypot(dx, dy);
  const tolerance = .004;
  if (length < tolerance) return true;
  const spans = [];
  for (const other of pool) {
    const endpoints = [[other.x1 - line.x1, other.y1 - line.y1], [other.x2 - line.x1, other.y2 - line.y1]];
    if (endpoints.some(([x, y]) => Math.abs(x * dy - y * dx) > tolerance * length)) continue;
    const projections = endpoints.map(([x, y]) => (x * dx + y * dy) / length).sort((first, second) => first - second);
    if (projections[1] >= -tolerance && projections[0] <= length + tolerance) spans.push(projections);
  }
  let end = 0;
  for (const [start, finish] of spans.sort((first, second) => first[0] - second[0])) {
    if (start > end + tolerance) return false;
    end = Math.max(end, finish);
    if (end >= length - tolerance) return true;
  }
  return false;
};
const targetGroups = groupLines(plan.targetLines);
const actual = (await eda.pcb_PrimitiveLine.getAll()).filter(line => [1, 2, 15, 16].includes(line.layer)).map(toTrack);
const retained = actual.filter(line => covered(line, targetGroups));
const removal = actual.filter(line => !covered(line, targetGroups));
if (removal.length) must(await eda.pcb_PrimitiveLine.delete(removal.map(line => line.id)), 'stale copper');
let actualGroups = groupLines(retained);
let added = 0;
for (const item of plan.targetLines) {
  if (covered(item, actualGroups)) continue;
  try {
    must(await eda.pcb_PrimitiveLine.create(item.net, item.layer, item.x1, item.y1, item.x2, item.y2, item.width, true), item.net);
    added++;
    const key = groupKey(item);
    actualGroups.set(key, [...(actualGroups.get(key) ?? []), item]);
  } catch (error) {
    actualGroups = groupLines((await eda.pcb_PrimitiveLine.getAll()).map(toTrack));
    if (!covered(item, actualGroups)) throw new Error(`Track ${item.net} ${item.x1},${item.y1} to ${item.x2},${item.y2}: ${error.message}`);
  }
}
const final = (await eda.pcb_PrimitiveLine.getAll()).filter(line => [1, 2, 15, 16].includes(line.layer)).map(toTrack);
const finalGroups = groupLines(final);
const missing = plan.targetLines.filter(line => !covered(line, finalGroups));
const extra = final.filter(line => !covered(line, targetGroups));
for (const item of plan.strings) {
  const [x, y] = item.after;
  const actual = strings.get(item.id);
  if (!same([actual.getState_X(), actual.getState_Y()], item.after)) must(await eda.pcb_PrimitiveString.modify(item.id, {x, y}), item.id);
}
for (let pass = 0; pass < 2; pass++) {
  const oldGround = [...new Set((await eda.pcb_PrimitivePour.getAll()).filter(pour => pour.getState_Net() === 'GND').map(pour => pour.getState_PrimitiveId()))];
  if (!oldGround.length) break;
  must(await eda.pcb_PrimitivePour.delete(oldGround), 'replace GND pours');
}
if ((await eda.pcb_PrimitivePour.getAll()).some(pour => pour.getState_Net() === 'GND')) throw new Error('Stale ground pour');
for (const pour of plan.groundPours) {
  must(await eda.pcb_PrimitivePour.create('GND', pour.layer, polygon(pour.polygon), pour.fill, pour.preserve, pour.name, pour.priority, pour.width), pour.name);
}
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000});
if (!persist.ok) throw new Error('PCB persistence failed');
return {components:plan.components.map(item => item.ref), removed:removal.length, added, vias:plan.vias.length, missing, extra, persist};
