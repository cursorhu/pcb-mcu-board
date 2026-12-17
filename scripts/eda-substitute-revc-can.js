const spec = __CLI__.args;
const ensure = (pass, message) => { if (!pass) throw new Error(message); return pass; };
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
ensure(projectId === 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe', 'Unexpected project');
const activate = async uuid => {
  const tab = ensure(await eda.dmt_EditorControl.openDocument(uuid), `Cannot open ${uuid}`);
  await eda.dmt_EditorControl.activateDocument(tab);
  ensure(await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000), `Document unavailable: ${uuid}`);
  return tab;
};
const json = value => JSON.stringify(value);
const getNetlist = async () => {
  await eda.sch_Document.waitForAllDocsConsistent();
  const file = await eda.sch_ManufactureData.getNetlistFile('mcu-board-netlist','EasyEDA');
  return Object.values(JSON.parse(await file.text()).components);
};
const substitution = (parts, ref) => parts.find(part => part.props.Designator === ref);
const netMap = part => Object.fromEntries(Object.entries(part.pinInfoMap).map(([number,pin]) => [number,pin.net || '']));
const unaffected = parts => parts.filter(part => part.props.Designator !== spec.reference)
  .sort((first,second) => first.props.Designator.localeCompare(second.props.Designator));
const devices = await eda.lib_Device.getByLcscIds([spec.before.lcsc,spec.after.lcsc]);
const [originalDevice, replacement] = [spec.before,spec.after].map(item => {
  const device = devices.find(entry => entry.otherProperty?.['Supplier Part'] === item.lcsc);
  ensure(device?.otherProperty?.['Manufacturer Part'] === item.mpn && device.footprintUuid === spec.libraryFootprint, `Wrong library item ${item.lcsc}`);
  return device;
});
const readSymbol = (uuid, library) => eda.lib_Symbol.getGeometry(uuid, library);
const readBoard = async () => ({
  lines:(await eda.pcb_PrimitiveLine.getAll()).map(line => [line.primitiveId,line.net,line.layer,line.startX,line.startY,line.endX,line.endY,line.lineWidth]),
  vias:(await eda.pcb_PrimitiveVia.getAll()).map(via => [via.primitiveId,via.net,via.x,via.y,via.diameter,via.holeDiameter]),
  positions:(await eda.pcb_PrimitiveComponent.getAll()).map(part => [part.designator === spec.reference ? null : part.primitiveId,
    part.designator,part.x,part.y,part.rotation,part.layer,part.footprint.uuid])
});
const pinGeometry = async id => (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id)).map(pin =>
  [pin.getState_PadNumber(),pin.getState_Net(),pin.getState_X(),pin.getState_Y(),pin.getState_Layer(),pin.getState_Pad()])
  .sort((first,second) => first[0].localeCompare(second[0]));
const canonicalBoard = board => Object.fromEntries(Object.entries(board).map(([key,items]) => [key,items.map(json).sort()]));
const findPcbPart = async () => ensure((await eda.pcb_PrimitiveComponent.getAll())
  .find(part => part.designator === spec.reference), 'U8 missing from PCB');
const pcbTab = await activate('d8438260eac7ffc6');
const initialBoard = canonicalBoard(await readBoard());
const initialPins = await pinGeometry((await findPcbPart()).primitiveId);
await activate('69a845838e77b41d');
const before = await getNetlist();
const oldNet = ensure(substitution(before,spec.reference), 'U8 missing from netlist');
const matchesPart = (net, item) => net.props['Supplier Part'] === item.lcsc && net.props['Manufacturer Part'] === item.mpn;
ensure((matchesPart(oldNet,spec.before) || matchesPart(oldNet,spec.after)) && oldNet.props['Unique ID'] === spec.uniqueId &&
  oldNet.props.Footprint === spec.projectFootprint && json(netMap(oldNet)) === json(spec.pins), 'Unexpected U8 baseline');
const geometry = await Promise.all([readSymbol(originalDevice.symbolUuid,originalDevice.libraryUuid),
  readSymbol(replacement.symbolUuid,replacement.libraryUuid),readSymbol(oldNet.props.Symbol,'project')]);
ensure(geometry.every(symbol => json(symbol.pins) === json(geometry[0].pins) &&
  json(symbol.bodyBBox) === json(geometry[0].bodyBBox)), 'Symbol pin locations differ');
if (matchesPart(oldNet,spec.before)) {
  const old = ensure((await eda.sch_PrimitiveComponent.getAll('part'))
    .find(part => part.getState_Designator() === spec.reference), 'U8 missing from sheet');
  const draft = ensure(await eda.sch_PrimitiveComponent.create(replacement,old.getState_X(),old.getState_Y(),undefined,
    old.getState_Rotation(),old.getState_Mirror(),true,true), 'Cannot place replacement');
  ensure(await eda.sch_PrimitiveComponent.delete(old.getState_PrimitiveId()), 'Cannot remove original U8');
  const newId = draft.getState_PrimitiveId();
  ensure(await eda.sch_PrimitiveComponent.modify(newId,{designator:spec.reference,uniqueId:spec.uniqueId}), 'Cannot retain BOM/PCB linkage');
  for (const attr of await eda.sch_PrimitiveAttribute.getAll(newId)) {
    const key = attr.getState_Key();
    const position = {Designator:{x:245,y:920,fontSize:9},Name:{x:245,y:855}}[key];
    if (position) ensure(await eda.sch_PrimitiveAttribute.modify(attr.getState_PrimitiveId(),
      {...position,keyVisible:false,valueVisible:true}), `Cannot preserve ${key} placement`);
  }
}
const after = await getNetlist();
const changed = ensure(substitution(after,spec.reference), 'Updated U8 missing');
ensure(json(unaffected(before)) === json(unaffected(after)) && changed.props['Unique ID'] === oldNet.props['Unique ID'] &&
  changed.props.Footprint === oldNet.props.Footprint && changed.props['Supplier Part'] === spec.after.lcsc &&
  changed.props['Manufacturer Part'] === spec.after.mpn && json(netMap(changed)) === json(spec.pins), 'Unexpected netlist difference');
const erc = await eda.sch_Drc.check(true,false,true);
ensure(Array.isArray(erc) && !erc.length && await eda.sch_Drc.check(true,false,false), JSON.stringify(erc));
const persist = async () => ensure((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok, 'Save did not persist');
await eda.sch_Document.save();
await persist();
await eda.dmt_EditorControl.activateDocument(pcbTab);
ensure(await eda.pcb_Document.importChanges('9b1ef864e3e9bf8c',true), 'Cannot synchronize from schematic');
ensure(json(canonicalBoard(await readBoard())) === json(initialBoard) &&
  json(await pinGeometry((await findPcbPart()).primitiveId)) === json(initialPins), 'Unexpected PCB geometry difference');
const designator = ensure((await eda.pcb_PrimitiveAttribute.getAll()).find(attr =>
  attr.getState_Key() === 'Designator' && attr.getState_Value() === spec.reference), 'PCB designator unavailable');
ensure(await eda.pcb_PrimitiveAttribute.modify(designator.getState_PrimitiveId(),
  {...spec.pcbDesignator,mirror:false,keyVisible:false,valueVisible:true}), 'Cannot restore original U8 silkscreen');
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
await eda.pcb_Document.startCalculatingRatline();
const ratlines = await eda.pcb_Document.getRatlines({limit:30});
ensure(drc.state === 'passed' && !drc.totalCount && !drc.failedItems && !ratlines.items.length && !ratlines.hasMore,
  JSON.stringify({drc:drc.violations.slice(0,15),ratlines:ratlines.items}));
await eda.pcb_Document.save();
await persist();
return {before:spec.before,after:spec.after,unchangedCopper:true,unchangedPinout:true,erc:0,drc:0,ratlines:0};
