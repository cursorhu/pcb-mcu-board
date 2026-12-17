const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
await eda.dmt_EditorControl.activateDocument(tab);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const parts = new Map((await eda.pcb_PrimitiveComponent.getAll()).map(part => [part.designator, part]));
const header = parts.get('J1');
const pads = header && await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(header.primitiveId);
if (!pads || pads.length !== 3 || pads.some(pad => pad.getState_Layer() !== 12 ||
  ({'1':'SWDIO_TMS','2':'GND','3':'SWCLK_TCK'})[pad.getState_PadNumber()] !== pad.getState_Net())) {
  throw new Error('PCB is missing the three-pin through-hole SWD header');
}
for (const [ref, pose] of Object.entries(args.poses)) {
  if (!parts.has(ref) || !await eda.pcb_PrimitiveComponent.modify(parts.get(ref).primitiveId, pose)) {
    throw new Error(`Cannot place ${ref}`);
  }
}
for (const [api, primitives] of [
  [eda.pcb_PrimitiveLine, await eda.pcb_PrimitiveLine.getAll()],
  [eda.pcb_PrimitiveVia, await eda.pcb_PrimitiveVia.getAll()]
]) {
  const ids = primitives.filter(item => args.retiredNets.includes(item.net) && (!item.layer || [1,2,15,16].includes(item.layer)))
    .map(item => item.primitiveId);
  if (ids.length && !await api.delete(ids)) throw new Error('Cannot delete obsolete JTAG copper');
}
const actual = new Map((await eda.pcb_PrimitiveComponent.getAll()).map(part => [part.designator, part]));
return Object.fromEntries(Object.keys(args.poses).map(ref => {
  const {x,y,rotation,layer} = actual.get(ref);
  return [ref, {x,y,rotation,layer}];
}));
