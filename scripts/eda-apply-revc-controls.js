const args = __CLI__.args;
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
const pageId = '88852289654435b6';
const pcbId = 'd8438260eac7ffc6';
const schematicId = '9b1ef864e3e9bf8c';
const must = (value, message) => { if (!value) throw new Error(message); return value; };
must(projectId === 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe', 'Unexpected project');
const activate = async uuid => {
  const tab = await eda.dmt_EditorControl.openDocument(uuid);
  await eda.dmt_EditorControl.activateDocument(tab);
  must(await eda.dmt_EditorControl.waitForDocumentReady(tab,30000), `Document unavailable: ${uuid}`);
  return tab;
};
const signature = rows => JSON.stringify(rows.sort((first,second) => first[0].localeCompare(second[0])));
const readCopper = async () => ({
  lines: (await eda.pcb_PrimitiveLine.getAll()).filter(line => [1,2,15,16].includes(line.layer))
    .map(line => [line.primitiveId,line.net,line.layer,line.startX,line.startY,line.endX,line.endY,line.lineWidth]),
  vias: (await eda.pcb_PrimitiveVia.getAll()).map(via => [via.primitiveId,via.net,via.x,via.y,via.diameter,via.holeDiameter])
});
const removedParts = new Set(['SW3','R8']);
const scope = new Set(['NRST','BOOT0','SYS_EN','USB_ACTIVE','DUT_EN','USER_BTN','+3V3','GND']);
const pcbTab = await activate(pcbId);
const baseline = await readCopper();
const placements = parts => parts.map(part => [part.designator,part.primitiveId,part.x,part.y,part.rotation,part.layer]);
must(signature(baseline.lines) === signature(args.baselineLines) && signature(baseline.vias) === signature(args.baselineVias) &&
     signature(placements(await eda.pcb_PrimitiveComponent.getAll())) === signature(args.baselineParts), 'PCB changed since routing qualification');
const silks = await eda.pcb_PrimitiveString.getAll();
const labelIds = {BOOT:'f4f3b0d37c5588b9',RESET:'1c0af56fd03d8873',USER:'54c320c443a02d72'};
for (const [text,id] of Object.entries(labelIds)) {
  must(silks.some(label => label.getState_PrimitiveId() === id && label.getState_Text() === text), `PCB label changed: ${text}`);
}
must(args.lines.every(line => scope.has(line.net) && line.net !== 'USER_BTN' && [1,2,16].includes(line.layer) &&
     [line.x1,line.y1,line.x2,line.y2,line.width].every(Number.isFinite) && line.width >= 6) &&
     args.vias.every(via => scope.has(via.net) && via.net !== 'USER_BTN' && [via.x,via.y].every(Number.isFinite)), 'Unqualified new copper');
for (const [ids,rows,layer] of [[args.deleteLines,baseline.lines,2],[args.deleteVias,baseline.vias,null]]) {
  const byId = new Map(rows.map(row => [row[0],row]));
  must(ids.every(id => scope.has(byId.get(id)?.[1]) && (!layer || byId.get(id)[layer] !== 15)), 'Deletion outside qualified scope');
}
const pageTab = await activate(pageId);
const parts = await eda.sch_PrimitiveComponent.getAll('part');
const mcu = must(parts.find(part => part.getState_Designator() === 'U1'), 'MCU missing');
const unused = must((await mcu.getAllPins()).find(pin => pin.getState_PinNumber() === '69'), 'U1.69 missing');
const wires = await eda.sch_PrimitiveWire.getAll();
const removeWires = ['2b12ab0f892c71c9','89155168c2646119','5cb03ed65d8c2aa4'];
const removeFlags = ['a24f0873d1dc834e','31319fff5bc63023'];
const doomed = parts.filter(part => removedParts.has(part.getState_Designator()));
must(doomed.length === 2 && wires.some(wire => wire.getState_PrimitiveId() === removeWires[0] && wire.getState_Net() === 'USER_BTN') &&
     removeWires.every(id => wires.some(wire => wire.getState_PrimitiveId() === id)), 'Schematic USER input baseline changed');
const flags = await eda.sch_PrimitiveComponent.getAll('netflag');
must(removeFlags.every(id => flags.some(flag => flag.getState_PrimitiveId() === id)), 'USER input power markers changed');
const persist = async () => must((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok, 'Project persistence failed');
const netlist = async () => {
  await eda.sch_Document.waitForAllDocsConsistent();
  const file = await eda.sch_ManufactureData.getNetlistFile('mcu-board-netlist','EasyEDA');
  return JSON.parse(await file.text()).components;
};
const snapshot = entries => signature(Object.values(entries).map(part => [part.props.Designator,
  part.props['Unique ID'],part.props.Footprint,part.props['Manufacturer Part'],part.props['Supplier Part'],
  Object.entries(part.pinInfoMap).sort().map(([number,pin]) => [number,pin.net || ''])]));
const expected = await netlist();
for (const [key,part] of Object.entries(expected)) {
  if (removedParts.has(part.props.Designator)) delete expected[key];
  if (part.props.Designator === 'U1') {
    must(part.pinInfoMap['69'].net === 'USER_BTN', 'U1.69 is not the expected user input');
    part.pinInfoMap['69'].net = '';
  }
}
try {
  must(await eda.sch_PrimitiveWire.delete(removeWires), 'Cannot remove USER button wires');
  must(await eda.sch_PrimitiveComponent.delete([...doomed.map(part => part.getState_PrimitiveId()),...removeFlags]), 'Cannot remove USER button circuit');
  must(await eda.sch_PrimitiveText.modify('ac3f18e12b774483',{content:'nTRST BIAS'}), 'Cannot update MCU sheet heading');
  await eda.sch_Document.save();
  await persist();
  const nc = await eda.sch_SourcePin.setNoConnect({projectId,schematicName:'MCU Peripheral Board',pageName:'MCU Clock Debug',
    primitiveId:mcu.getState_PrimitiveId(),pinId:unused.getState_PrimitiveId(),noConnect:true});
  must(nc.ok, 'Cannot mark U1.69 NC');
  await persist();
  must(snapshot(await netlist()) === snapshot(expected), 'Unexpected native schematic netlist change');
  const erc = await eda.sch_Drc.check(true,false,true);
  must(Array.isArray(erc) && !erc.length && await eda.sch_Drc.check(true,false,false), `ERC failed: ${JSON.stringify(erc)}`);
  await eda.dmt_EditorControl.activateDocument(pcbTab);
  must(await eda.pcb_Document.importChanges(schematicId,true), 'Cannot synchronize PCB from schematic');
  const synced = await eda.pcb_PrimitiveComponent.getAll();
  must(signature(placements(synced)) === signature(args.baselineParts.filter(row => !removedParts.has(row[0]))), 'Unexpected PCB component change after synchronization');
  const importedCopper = await readCopper();
  for (const [key,deleted] of [['lines',args.deleteLines],['vias',args.deleteVias]]) {
    const ids = new Set(deleted);
    must(signature(importedCopper[key].filter(row => !ids.has(row[0]))) === signature(baseline[key].filter(row => !ids.has(row[0]))),
         `Schematic synchronization changed retained ${key}`);
  }
  const deleteLines = args.deleteLines.filter(id => importedCopper.lines.some(row => row[0] === id));
  const deleteVias = args.deleteVias.filter(id => importedCopper.vias.some(row => row[0] === id));
  if (deleteLines.length) must(await eda.pcb_PrimitiveLine.delete(deleteLines), 'Cannot remove superseded tracks');
  if (deleteVias.length) must(await eda.pcb_PrimitiveVia.delete(deleteVias), 'Cannot remove superseded vias');
  for (const [ref,pose] of Object.entries(args.poses)) {
    const part = must(synced.find(item => item.designator === ref), `Missing ${ref}`);
    must(part.footprint.uuid === pose.fp && part.layer === pose.layer, `Unexpected footprint or layer: ${ref}`);
    must(await eda.pcb_PrimitiveComponent.modify(part.primitiveId,{x:pose.x,y:pose.y,rotation:pose.rot}), `Cannot place ${ref}`);
    const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(part.primitiveId);
    must(pins.length === pose.pins.length && pose.pins.every(expectedPin => pins.some(pin =>
      pin.getState_PadNumber() === expectedPin.n && pin.getState_Net() === expectedPin.net &&
      Math.hypot(pin.getState_X()-expectedPin.x,pin.getState_Y()-expectedPin.y) < .15)), `${ref} pad geometry or pinout mismatch`);
  }
  for (const via of args.vias) must(await eda.pcb_PrimitiveVia.create(via.net,via.x,via.y,12,24,undefined,undefined,undefined,true), `Cannot create ${via.net} via`);
  for (const line of args.lines) must(await eda.pcb_PrimitiveLine.create(line.net,line.layer,line.x1,line.y1,line.x2,line.y2,line.width,true), `Cannot create ${line.net} track`);
  must(await eda.pcb_PrimitiveString.delete(labelIds.USER), 'Cannot remove USER silkscreen');
  for (const [text,x,y] of [['BOOT',20.1,14.35],['RESET',22,-22.25]]) {
    must(await eda.pcb_PrimitiveString.modify(labelIds[text],{x:x/.0254,y:y/.0254}), `Cannot move ${text} silkscreen`);
  }
  must(await eda.pcb_PrimitiveString.create(3,-22.45/.0254,14.5/.0254,'USB RUN','default',.8/.0254,.15/.0254,5,0,false,0,false,true), 'Cannot add JP1 silkscreen');
  await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
  const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
  await eda.pcb_Document.startCalculatingRatline();
  const ratlines = await eda.pcb_Document.getRatlines({limit:30});
  must(!drc.totalCount && !drc.failedItems && drc.state === 'passed' && !drc.violations.length && !ratlines.items.length && !ratlines.hasMore,
       JSON.stringify({count:drc.totalCount,failed:drc.failedItems,violations:drc.violations.slice(0,20),ratlines:ratlines.items}));
  await eda.pcb_Document.save();
  await persist();
  return {parts:synced.length,moved:Object.keys(args.poses),removed:[...removedParts],drc:0,erc:0,ratlines:0};
} catch (error) {
  await eda.dmt_EditorControl.closeDocument(pcbTab);
  await eda.dmt_EditorControl.closeDocument(pageTab);
  throw error;
}
