const args = __CLI__.args;
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
const must = (value, message) => { if (!value) throw new Error(message); return value; };
must(projectId === 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe', 'Unexpected project');
const tab = must(await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6'), 'PCB unavailable');
await eda.dmt_EditorControl.activateDocument(tab);
must(await eda.dmt_EditorControl.waitForDocumentReady(tab,30000), 'PCB not ready');
const signature = rows => JSON.stringify([...rows].sort((first,second) => first[0].localeCompare(second[0])));
const lines = (await eda.pcb_PrimitiveLine.getAll()).filter(line => [1,2,15,16].includes(line.layer))
  .map(line => [line.primitiveId,line.net,line.layer,line.startX,line.startY,line.endX,line.endY,line.lineWidth]);
const vias = (await eda.pcb_PrimitiveVia.getAll()).map(via => [via.primitiveId,via.net,via.x,via.y,via.diameter,via.holeDiameter]);
const parts = await eda.pcb_PrimitiveComponent.getAll();
const poses = parts.map(part => [part.designator,part.primitiveId,part.x,part.y,part.rotation,part.layer]);
must(signature(lines) === signature(args.baselineLines) && signature(vias) === signature(args.baselineVias) &&
     signature(poses) === signature(args.baselineParts), 'Stale PCB baseline');
const scope = new Set(args.frontServiceFinish ? ['+3V3'] : args.frontService
  ? ['GND','+3V3','BOOT0','NRST','USB_ACTIVE','SYS_EN','SPI_CS1','SPI_CS1_MCU','UART_CTS_MCU','UART_TX','JTDI','SWO_JTDO','SWCLK_TCK','SWDIO_TMS']
  : ['BOOT0','+3V3','USB_ACTIVE','SYS_EN','SPI_CS1','SPI_CS1_MCU','UART_CTS','UART_CTS_MCU']);
const references = new Set(args.frontServiceFinish ? [] : args.frontService ? ['J1','SW1','JP1','R32'] : ['SW2','JP1','R32','R36']);
if (args.frontServiceFinish) must(parts.some(part => part.designator === 'J1' && part.layer === 1), 'SWD has not moved to Top');
must(Object.keys(args.poses).length === references.size && Object.entries(args.poses).every(([ref,pose]) => references.has(ref) &&
     parts.some(part => part.designator === ref && part.footprint.uuid === pose.fp &&
       (args.frontService && ref === 'J1' ? part.layer === 2 && pose.layer === 1 : part.layer === pose.layer))), 'Unexpected placement target');
const lineIds = new Map(lines.map(line => [line[0],line]));
const viaIds = new Map(vias.map(via => [via[0],via]));
must(args.deleteLines.every(id => scope.has(lineIds.get(id)?.[1]) && lineIds.get(id)[2] !== 15) &&
     args.deleteVias.every(id => scope.has(viaIds.get(id)?.[1])) &&
     args.lines.every(line => scope.has(line.net) && [1,2,16].includes(line.layer) && line.width >= 6) &&
     args.vias.every(via => scope.has(via.net)), 'Copper change outside qualified scope');
const strings = new Map((await eda.pcb_PrimitiveString.getAll()).map(label => [label.getState_PrimitiveId(),label.getState_Text()]));
must(args.strings.every(({id,text}) => strings.get(id) === text), 'Unexpected board legend');
const designators = new Map((await eda.pcb_PrimitiveAttribute.getAll()).filter(attr => attr.getState_Key() === 'Designator')
  .map(attr => [attr.getState_Value(),attr.getState_PrimitiveId()]));
must(Object.keys(args.designators).every(ref => designators.has(ref)), 'Missing designator');
if (args.deleteLines.length) must(await eda.pcb_PrimitiveLine.delete(args.deleteLines), 'Cannot remove old tracks');
if (args.deleteVias.length) must(await eda.pcb_PrimitiveVia.delete(args.deleteVias), 'Cannot remove old vias');
for (const [ref,pose] of Object.entries(args.poses)) {
  const part = parts.find(part => part.designator === ref);
  must(await eda.pcb_PrimitiveComponent.modify(part.primitiveId,{x:pose.x,y:pose.y,rotation:pose.rot,layer:pose.layer}), `Cannot place ${ref}`);
  const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(part.primitiveId);
  must(pins.length === pose.pins.length && pose.pins.every(expected => pins.some(pin => pin.getState_PadNumber() === expected.n &&
    pin.getState_Net() === expected.net && pin.getState_Layer() === expected.layer &&
    Math.hypot(pin.getState_X()-expected.x,pin.getState_Y()-expected.y) < .15)), `Wrong ${ref} pin geometry`);
}
for (const via of args.vias) must(await eda.pcb_PrimitiveVia.create(via.net,via.x,via.y,12,24,undefined,undefined,undefined,true), `Cannot route via ${via.net}`);
for (const line of args.lines) must(await eda.pcb_PrimitiveLine.create(line.net,line.layer,line.x1,line.y1,line.x2,line.y2,line.width,true), `Cannot route ${line.net}`);
for (const {id,text,x,y,layer} of args.strings) must(await eda.pcb_PrimitiveString.modify(id,layer ? {x,y,layer} : {x,y}), `Cannot move ${text}`);
for (const [text,x,y,rotation] of args.newStrings ?? []) must(
  await eda.pcb_PrimitiveString.create(3,x/.0254,y/.0254,text,'default',.8/.0254,.15/.0254,5,rotation,false,0,false,true), `Cannot print ${text}`);
for (const [ref,[x,y,rotation,visible]] of Object.entries(args.designators)) {
  const style = {x:x/.0254,y:y/.0254,alignMode:5,fontSize:.8/.0254,lineWidth:.15/.0254,keyVisible:false,
    valueVisible:visible ?? !['J14','J15'].includes(ref)};
  if (rotation !== undefined) Object.assign(style,{rotation,layer:3,mirror:false});
  must(await eda.pcb_PrimitiveAttribute.modify(designators.get(ref),style), `Cannot move ${ref} silk`);
}
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
await eda.pcb_Document.startCalculatingRatline();
const ratlines = await eda.pcb_Document.getRatlines({limit:30});
must(drc.state === 'passed' && !drc.totalCount && !drc.failedItems && !ratlines.items.length && !ratlines.hasMore,
  JSON.stringify({drc:drc.violations.slice(0,15),ratlines:ratlines.items}));
await eda.pcb_Document.save();
must((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok, 'PCB did not persist');
return {moved:[...references], drc:0, ratlines:0};
