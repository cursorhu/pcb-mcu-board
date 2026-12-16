const args = __CLI__.args;
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
const must = (condition,message) => { if (!condition) throw new Error(message); return condition; };
must(projectId === 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe', 'Unexpected project');
const activate = async uuid => {
  const tab = must(await eda.dmt_EditorControl.openDocument(uuid), `Cannot open ${uuid}`);
  await eda.dmt_EditorControl.activateDocument(tab);
  must(await eda.dmt_EditorControl.waitForDocumentReady(tab,30000), `Cannot load ${uuid}`);
  return tab;
};
const signature = rows => JSON.stringify([...rows].sort((first,second) => first[0].localeCompare(second[0])));
const nets = new Set(['CAN_TX','CAN_RX','LIN_TX','LIN_RX']);
const pcbTab = await activate('d8438260eac7ffc6');
const copper = async () => ({
  lines:(await eda.pcb_PrimitiveLine.getAll()).filter(line => [1,2,15,16].includes(line.layer))
    .map(line => [line.primitiveId,line.net,line.layer,line.startX,line.startY,line.endX,line.endY,line.lineWidth]),
  vias:(await eda.pcb_PrimitiveVia.getAll()).map(via => [via.primitiveId,via.net,via.x,via.y,via.diameter,via.holeDiameter])
});
const baseline = await copper();
const placements = parts => parts.map(part => [part.designator,part.primitiveId,part.x,part.y,part.rotation,part.layer]);
must(signature(baseline.lines) === signature(args.baselineLines) && signature(baseline.vias) === signature(args.baselineVias) &&
  signature(placements(await eda.pcb_PrimitiveComponent.getAll())) === signature(args.baselineParts), 'PCB changed since qualification');
must(args.lines.every(line => nets.has(line.net) && [1,2,16].includes(line.layer) && line.width >= 6 &&
  [line.x1,line.y1,line.x2,line.y2,line.width].every(Number.isFinite)) &&
  args.vias.every(via => nets.has(via.net) && [via.x,via.y].every(Number.isFinite)), 'Unqualified copper');
const netlist = async () => {
  await eda.sch_Document.waitForAllDocsConsistent();
  const file = await eda.sch_ManufactureData.getNetlistFile('mcu-board-netlist','EasyEDA');
  return Object.values(JSON.parse(await file.text()).components);
};
const pinsOf = part => Object.entries(part.pinInfoMap).map(([number,pin]) => [number,pin.net || '']);
const schematicSnapshot = parts => signature(parts.map(part => [part.props.Designator,part.props['Unique ID'],part.props.Footprint,
  part.props['Supplier Part'],pinsOf(part).sort()]));
const persist = async () => must((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok, 'Save did not persist');
const device = (await eda.lib_Device.getByLcscIds([args.spec.lcsc])).find(item => item.otherProperty?.['Supplier Part'] === args.spec.lcsc);
must(device?.footprintUuid === args.spec.footprint && device.otherProperty['Manufacturer Part'] === args.spec.mpn, 'Wrong probe part');
const pageId = '69a845838e77b41d';
if (args.resume) {
  const oldTab = await activate(pageId);
  await eda.sch_Document.save();
  await persist();
  must(await eda.dmt_EditorControl.closeDocument(oldTab), 'Cannot close partial schematic');
}
await activate(pageId);
const refs = new Set(Object.keys(args.spec.headers));
const before = await netlist();
must(before.filter(part => !refs.has(part.props.Designator)).length === 97, 'Unexpected schematic inventory');
const partial = new Map((await eda.sch_PrimitiveComponent.getAll('part')).filter(part => refs.has(part.getState_Designator()))
  .map(part => [part.getState_Designator(),part]));
must(!partial.size || (args.resume && partial.size === 1 && partial.has('J14')), 'Unexpected partial probe circuit');
for (const [ref,{bus:group,schematicPosition:[x,y],pins:pinout}] of Object.entries(args.spec.headers)) {
  const expected = [['1',`${group}_TX`],['2','GND'],['3',`${group}_RX`]];
  must(signature(Object.entries(pinout)) === signature(expected) && args.poses[ref].fp === args.spec.footprint &&
    signature(args.poses[ref].pins.map(pin => [pin.n,pin.net])) === signature(expected), `Unexpected ${ref} pinout`);
  let edited = partial.get(ref);
  if (edited) {
    must(edited.getState_X() === x && edited.getState_Y() === args.resume.oldY, `Unexpected partial ${ref} pose`);
    const wire = must((await eda.sch_PrimitiveWire.getAll()).find(wire => wire.getState_PrimitiveId() === args.resume.wire),
      'Partial CAN TX wire missing');
    must(!wire.getState_Net() && await eda.sch_PrimitiveWire.delete(wire), 'Cannot remove incomplete CAN TX wire');
    edited = must(await eda.sch_PrimitiveComponent.modify(edited.getState_PrimitiveId(),{x,y}), `Cannot align ${ref}`);
  } else {
    const component = must(await eda.sch_PrimitiveComponent.create(device,x,y,undefined,0,false,true,true), `Cannot create ${ref}`);
    edited = must(await eda.sch_PrimitiveComponent.modify(component.getState_PrimitiveId(),{designator:ref}), `Cannot name ${ref}`);
  }
  const pins = await edited.getAllPins();
  must(pins.length === 3, `Wrong pin count: ${ref}`);
  for (const pin of pins) {
    const number = pin.getState_PinNumber(), net = must(new Map(expected).get(number), `Unknown pin: ${ref}.${number}`);
    const rotation = pin.getState_Rotation(), radians = rotation*Math.PI/180;
    const startX = pin.getState_X(), startY = pin.getState_Y();
    const endX = Math.round(startX+25*Math.cos(radians)), endY = Math.round(startY+25*Math.sin(radians));
    must(await eda.sch_PrimitiveWire.create([startX,startY,endX,endY]), `Cannot wire ${ref}.${number}`);
    if (net === 'GND') {
      must(await eda.sch_PrimitiveComponent.createNetFlag('Ground',net,endX,endY,(rotation+90)%360), `Cannot ground ${ref}.${number}`);
    } else {
      await eda.sch_PrimitiveAttribute.createNetLabel(endX,endY,net);
      const label = must((await eda.sch_PrimitiveAttribute.getAll()).find(attr => attr.getState_Key() === 'Name' &&
        attr.getState_Value() === net && attr.getState_X() === endX && attr.getState_Y() === endY), `Missing label ${net}`);
      must(await eda.sch_PrimitiveAttribute.modify(label.getState_PrimitiveId(),{fontSize:7,alignMode:9,keyVisible:false,valueVisible:true}),
        `Cannot style ${ref}.${number}`);
    }
  }
  const frameY = y+65;
  must(await eda.sch_PrimitiveRectangle.create(x-215,frameY,445,120,0,0,'#66869D','none',1), `Cannot frame ${group} debug`);
  must(await eda.sch_PrimitiveText.create(x-203,frameY-8,`${group} MCU LOGIC PROBE / 3.3 V / 1.27 mm`,0,'#173C56','Arial',11,true,false,false,1), `Cannot label ${group} block`);
}
const after = await netlist();
const added = new Map(after.filter(part => ['J14','J15'].includes(part.props.Designator)).map(part => [part.props.Designator,part]));
must(added.size === 2 && after.length === 99 && schematicSnapshot(after.filter(part => !added.has(part.props.Designator))) ===
  schematicSnapshot(before.filter(part => !refs.has(part.props.Designator))), 'Unexpected schematic change');
for (const [ref,part] of added) {
  must(part.props['Supplier Part'] === args.spec.lcsc && signature(pinsOf(part)) ===
    signature(args.poses[ref].pins.map(pin => [pin.n,pin.net])), `Probe netlist mismatch: ${ref}`);
}
must(await eda.sch_Drc.check(true,false,false) && !(await eda.sch_Drc.check(true,false,true)).length, 'Probe page ERC failed');
await eda.sch_Document.save();
await persist();
await eda.dmt_EditorControl.activateDocument(pcbTab);
must(await eda.pcb_Document.importChanges('9b1ef864e3e9bf8c',true), 'Cannot synchronize probe headers');
const parts = await eda.pcb_PrimitiveComponent.getAll();
must(parts.length === 99 && signature(placements(parts.filter(part => !added.has(part.designator)))) ===
  signature(args.baselineParts), 'Unexpected placement change after synchronization');
const imported = await copper();
for (const kind of ['lines','vias']) {
  must(signature(imported[kind]) === signature(baseline[kind]), `Synchronization changed ${kind}`);
}
for (const [ref,pose] of Object.entries(args.poses)) {
  const part = must(parts.find(item => item.designator === ref), `Missing ${ref}`);
  must(part.footprint.uuid === (added.get(ref)?.props.Footprint ?? pose.fp) && part.layer === pose.layer, `Wrong footprint: ${ref}`);
  must(await eda.pcb_PrimitiveComponent.modify(part.primitiveId,{x:pose.x,y:pose.y,rotation:pose.rot}), `Cannot place ${ref}`);
  const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(part.primitiveId);
  must(pins.length === pose.pins.length && pose.pins.every(expected => pins.some(pin =>
    pin.getState_PadNumber() === expected.n && pin.getState_Net() === expected.net &&
    Math.hypot(pin.getState_X()-expected.x,pin.getState_Y()-expected.y) < .15)), `Pin geometry mismatch: ${ref}`);
}
for (const via of args.vias) must(await eda.pcb_PrimitiveVia.create(via.net,via.x,via.y,12,24,undefined,undefined,undefined,true), `Cannot create ${via.net} via`);
for (const line of args.lines) must(await eda.pcb_PrimitiveLine.create(line.net,line.layer,line.x1,line.y1,line.x2,line.y2,line.width,true), `Cannot create ${line.net} track`);
const strings = await eda.pcb_PrimitiveString.getAll();
for (const {id,text,...options} of args.moveSilk) {
  must(strings.some(label => label.getState_PrimitiveId() === id && label.getState_Text() === text), `Stale silk: ${text}`);
  must(await eda.pcb_PrimitiveString.modify(id,options), `Cannot move silk: ${text}`);
}
for (const {text,x,y} of args.addSilk) {
  must(await eda.pcb_PrimitiveString.create(3,x/.0254,y/.0254,text,'default',.8/.0254,.15/.0254,5,0,false,0,false,true), `Cannot add ${text}`);
}
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
await eda.pcb_Document.startCalculatingRatline();
const ratlines = await eda.pcb_Document.getRatlines({limit:30});
must(drc.state === 'passed' && !drc.totalCount && !drc.failedItems && !ratlines.items.length && !ratlines.hasMore,
  JSON.stringify({drc:drc.violations.slice(0,20),ratlines:ratlines.items}));
await eda.pcb_Document.save();
await persist();
return {drc:0,erc:0,ratlines:0,components:parts.length,debugPinout:['TX','GND','RX']};
