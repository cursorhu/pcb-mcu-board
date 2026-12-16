const args = __CLI__.args;
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
const schematicId = '9b1ef864e3e9bf8c';
const pageId = 'a62a886564f8dda5';
const pcbId = 'd8438260eac7ffc6';
const must = (value, message) => { if (!value) throw new Error(message); return value; };
must(projectId === 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe', 'Unexpected project');
const activate = async uuid => {
  const tab = must(await eda.dmt_EditorControl.openDocument(uuid), `Cannot open ${uuid}`);
  await eda.dmt_EditorControl.activateDocument(tab);
  must(await eda.dmt_EditorControl.waitForDocumentReady(tab,30000), `Document unavailable: ${uuid}`);
  return tab;
};
const signature = rows => JSON.stringify([...rows].sort((first,second) => first[0].localeCompare(second[0])));
const readCopper = async () => ({
  lines:(await eda.pcb_PrimitiveLine.getAll()).filter(line => [1,2,15,16].includes(line.layer))
    .map(line => [line.primitiveId,line.net,line.layer,line.startX,line.startY,line.endX,line.endY,line.lineWidth]),
  vias:(await eda.pcb_PrimitiveVia.getAll()).map(via => [via.primitiveId,via.net,via.x,via.y,via.diameter,via.holeDiameter])
});
const persist = async () => must((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok, 'Project persistence failed');
const netlist = async () => {
  await eda.sch_Document.waitForAllDocsConsistent();
  const file = await eda.sch_ManufactureData.getNetlistFile('mcu-board-netlist','EasyEDA');
  return Object.values(JSON.parse(await file.text()).components);
};
const pinsOf = part => Object.fromEntries(Object.entries(part.pinInfoMap).map(([number,pin]) => [number,pin.net || '']));
const snapshot = parts => signature(parts.map(part => [part.props.Designator,part.props['Unique ID'],part.props.Footprint,
  part.props['Supplier Part'],Object.entries(pinsOf(part)).sort()]));
const device = (await eda.lib_Device.getByLcscIds([args.headers.part])).find(item => item.otherProperty?.['Supplier Part'] === args.headers.part);
must(device?.footprintUuid === args.headers.footprint && device.otherProperty['Manufacturer Part'] === args.headers.mpn, 'Header library identity mismatch');
const scope = new Set(['NRST','BOOT0','+3V3','GND','SPI_CS0_MCU','SPI_CS1_MCU','UART_TX_MCU',
  ...Object.values(args.headers.addedPins).flatMap(extra => Object.values(extra))]);
const pcbTab = await activate(pcbId);
const baseline = await readCopper();
const placements = parts => parts.map(part => [part.designator,part.primitiveId,part.x,part.y,part.rotation,part.layer]);
must(signature(baseline.lines) === signature(args.baselineLines) && signature(baseline.vias) === signature(args.baselineVias) &&
  signature(placements(await eda.pcb_PrimitiveComponent.getAll())) === signature(args.baselineParts), 'PCB changed since routing qualification');
must(args.lines.every(line => scope.has(line.net) && [1,2,16].includes(line.layer) && line.width >= 6 &&
  [line.x1,line.y1,line.x2,line.y2,line.width].every(Number.isFinite)) &&
  args.vias.every(via => scope.has(via.net) && [via.x,via.y].every(Number.isFinite)), 'Unqualified new copper');
for (const [key,ids] of [['lines',args.deleteLines],['vias',args.deleteVias]]) {
  const byId = new Map(baseline[key].map(row => [row[0],row]));
  must(ids.every(id => scope.has(byId.get(id)?.[1]) && (key !== 'lines' || byId.get(id)[2] !== 15)), 'Deletion outside qualified scope');
}
const silks = await eda.pcb_PrimitiveString.getAll();
const silkMap = new Map(silks.map(label => [label.getState_PrimitiveId(),label.getState_Text()]));
must(args.removeSilk.length === 19 && args.removeSilk.every(([id,text]) => silkMap.get(id) === text), 'Old J13 legend changed');
const pageTab = await activate(pageId);
const parts = await eda.sch_PrimitiveComponent.getAll('part');
must(parts.map(part => part.getState_Designator()).sort().join(',') === (args.resumeSchematic ? 'J11,J12' : 'J11,J12,J13'), 'Unexpected header-page inventory');
const before = args.resumeSchematic ? args.baselineSchematic : await netlist();
const headerRefs = ['J11','J12'];
const unrelated = part => !['J11','J12','J13'].includes(part.props.Designator);
for (const ref of headerRefs) {
  const old = pinsOf(must(before.find(part => part.props.Designator === ref), `Missing original ${ref}`));
  const expected = {...Object.fromEntries(Object.entries(old).map(([number,net]) => [Number(number)+args.headers.retainedPinOffset,net])),
    ...args.headers.addedPins[ref]};
  must(signature(Object.entries(expected)) === signature(args.poses[ref].pins.map(pin => [pin.n,pin.net])), `${ref} map mismatch`);
}
const positions = {J11:[330,975],J12:[1020,975]};
const headings = {'57fe60c3093a20c0':'GPIO / PERIPHERAL CONNECTORS',
  '5fad3a4a23348293':'J11 / J12: 2x19 | 2.54 mm | 54 GPIO | 3.3 V logic',
  '5730d178d74eea65':'J12.34: switched 5V_DUT (100 mA design load) | Common GND',
  '3941beae8d93eea4':'J11 / GPIO A, SPI, I2C',
  'd700e44bf67e492f':'J12 / GPIO B, UART, SPI CS1, DUT POWER'};
const frames = {c93e2420270dbc95:{topLeftX:65,topLeftY:1055,width:620,height:500},
  a54036afb8f293a3:{topLeftX:755,topLeftY:1055,width:620,height:500}};
try {
  if (!args.resumeSchematic) {
  const wires = await eda.sch_PrimitiveWire.getAll();
  if (wires.length) must(await eda.sch_PrimitiveWire.delete(wires), 'Cannot remove old header wires');
  for (const type of ['netport','netflag']) {
    const labels = await eda.sch_PrimitiveComponent.getAll(type);
    if (labels.length) must(await eda.sch_PrimitiveComponent.delete(labels), 'Cannot remove old header labels');
  }
  must(await eda.sch_PrimitiveComponent.delete(parts.map(part => part.getState_PrimitiveId())), 'Cannot remove superseded header symbols');
  for (const ref of headerRefs) {
    const uniqueId = parts.find(part => part.getState_Designator() === ref).getState_UniqueId();
    const component = must(await eda.sch_PrimitiveComponent.create(device,...positions[ref],undefined,0,false,true,true), `Cannot create ${ref}`);
    const edited = must(await eda.sch_PrimitiveComponent.modify(component.getState_PrimitiveId(),{designator:ref,uniqueId}), `Cannot retain ${ref} linkage`);
    const pins = await edited.getAllPins();
    const byNumber = new Map(args.poses[ref].pins.map(pin => [pin.n,pin.net]));
    must(pins.length === 38 && new Set(pins.map(pin => pin.getState_PinNumber())).size === 38, `Invalid ${ref} symbol pin count`);
    for (const pin of pins) {
      const number = pin.getState_PinNumber(), net = must(byNumber.get(number), `No net for ${ref}.${number}`);
      const rotation = pin.getState_Rotation(), radians = rotation*Math.PI/180;
      const startX = pin.getState_X(), startY = pin.getState_Y();
      const endX = Math.round(startX+25*Math.cos(radians)), endY = Math.round(startY+25*Math.sin(radians));
      must(await eda.sch_PrimitiveWire.create([startX,startY,endX,endY]), `Cannot wire ${ref}.${number}`);
      const label = must(await eda.sch_PrimitiveComponent.createNetPort('BI',net,endX,endY,rotation), `Cannot label ${ref}.${number}`);
      const attr = (await eda.sch_PrimitiveAttribute.getAll(label.getState_PrimitiveId())).find(item => item.getState_Key() === 'Name');
      if (attr) await eda.sch_PrimitiveAttribute.modify(attr.getState_PrimitiveId(),{fontSize:7,keyVisible:false,valueVisible:true});
    }
  }
  for (const [id,content] of Object.entries(headings)) {
    must(await eda.sch_PrimitiveText.modify(id,{content,...(id === 'd700e44bf67e492f' ? {x:767} : {})}), 'Cannot update header sheet title');
  }
  for (const [id,geometry] of Object.entries(frames)) must(await eda.sch_PrimitiveRectangle.modify(id,geometry), 'Cannot resize header section');
  must(await eda.sch_PrimitiveRectangle.delete('da4495c0849284c9'), 'Cannot remove J13 frame');
  must(await eda.sch_PrimitiveText.delete('0636cb8da47f5f37'), 'Cannot remove J13 title');
  }
  const after = await netlist();
  must(after.length === before.length-1 && !after.some(part => part.props.Designator === 'J13') &&
    snapshot(after.filter(unrelated)) === snapshot(before.filter(unrelated)), 'Unexpected schematic inventory or pin change');
  const projectFootprints = new Map();
  for (const ref of headerRefs) {
    const part = must(after.find(item => item.props.Designator === ref), `Missing ${ref}`);
    must(part.props['Unique ID'] === before.find(item => item.props.Designator === ref).props['Unique ID'] &&
      part.props['Supplier Part'] === args.headers.part && part.props['Manufacturer Part'] === args.headers.mpn && part.props.Footprint &&
      signature(Object.entries(pinsOf(part))) === signature(args.poses[ref].pins.map(pin => [pin.n,pin.net])), `Native netlist mismatch: ${ref}`);
    projectFootprints.set(ref,part.props.Footprint);
  }
  const erc = await eda.sch_Drc.check(true,false,true);
  must(Array.isArray(erc) && !erc.length && await eda.sch_Drc.check(true,false,false), `ERC failed: ${JSON.stringify(erc)}`);
  await eda.sch_Document.save();
  await persist();
  await eda.dmt_EditorControl.activateDocument(pcbTab);
  must(await eda.pcb_Document.importChanges(schematicId,true), 'Cannot synchronize PCB from schematic');
  const synced = await eda.pcb_PrimitiveComponent.getAll();
  must(synced.length === 97 && !synced.some(part => part.designator === 'J13') &&
    signature(placements(synced.filter(part => !headerRefs.includes(part.designator)))) ===
    signature(args.baselineParts.filter(row => !['J11','J12','J13'].includes(row[0]))), 'Unexpected PCB inventory after synchronization');
  const imported = await readCopper();
  for (const [key,deleted] of [['lines',args.deleteLines],['vias',args.deleteVias]]) {
    const ids = new Set(deleted);
    must(signature(imported[key].filter(row => !ids.has(row[0]))) === signature(baseline[key].filter(row => !ids.has(row[0]))), `Synchronization changed retained ${key}`);
    const remaining = deleted.filter(id => imported[key].some(row => row[0] === id));
    if (remaining.length) must(await (key === 'lines' ? eda.pcb_PrimitiveLine : eda.pcb_PrimitiveVia).delete(remaining), `Cannot remove superseded ${key}`);
  }
  for (const [ref,pose] of Object.entries(args.poses)) {
    const part = must(synced.find(item => item.designator === ref), `Missing ${ref}`);
    must(part.footprint.uuid === (projectFootprints.get(ref) || pose.fp) && part.layer === pose.layer, `Unexpected layer or footprint: ${ref}`);
    must(await eda.pcb_PrimitiveComponent.modify(part.primitiveId,{x:pose.x,y:pose.y,rotation:pose.rot}), `Cannot place ${ref}`);
    const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(part.primitiveId);
    must(pins.length === pose.pins.length && pose.pins.every(expected => pins.some(pin =>
      pin.getState_PadNumber() === expected.n && (pin.getState_Net() || '') === expected.net &&
      Math.hypot(pin.getState_X()-expected.x,pin.getState_Y()-expected.y) < .15)), `${ref} pad geometry or pinout mismatch`);
  }
  for (const via of args.vias) must(await eda.pcb_PrimitiveVia.create(via.net,via.x,via.y,12,24,undefined,undefined,undefined,true), `Cannot create ${via.net} via`);
  for (const line of args.lines) must(await eda.pcb_PrimitiveLine.create(line.net,line.layer,line.x1,line.y1,line.x2,line.y2,line.width,true), `Cannot create ${line.net} track`);
  must(await eda.pcb_PrimitiveString.delete(args.removeSilk.map(([id]) => id)), 'Cannot remove J13 legend');
  for (const [id,text,x,y] of args.moveSilk) {
    must(silkMap.get(id) === text && await eda.pcb_PrimitiveString.modify(id,{x:x/.0254,y:y/.0254}), `Cannot move ${text}`);
  }
  for (const {text,x,y,layer,mirror} of args.addSilk) {
    must(await eda.pcb_PrimitiveString.create(layer,x/.0254,y/.0254,text,'default',.8/.0254,.15/.0254,5,0,false,0,mirror,true), `Cannot add ${text}`);
  }
  await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
  const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
  await eda.pcb_Document.startCalculatingRatline();
  const ratlines = await eda.pcb_Document.getRatlines({limit:40});
  must(drc.state === 'passed' && !drc.totalCount && !drc.failedItems && !drc.violations.length && !ratlines.items.length && !ratlines.hasMore,
    JSON.stringify({count:drc.totalCount,failed:drc.failedItems,violations:drc.violations.slice(0,25),ratlines:ratlines.items}));
  await eda.pcb_Document.save();
  await persist();
  return {parts:synced.length,moved:Object.keys(args.poses),drc:0,erc:0,ratlines:0};
} catch (error) {
  await eda.dmt_EditorControl.closeDocument(pcbTab);
  await eda.dmt_EditorControl.closeDocument(pageTab);
  throw error;
}
