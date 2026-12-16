const { pages, design } = __CLI__.args;
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (projectId !== design.projectUuid) throw new Error('Unexpected project');
const must = (value, operation) => {
  if (!value) throw new Error(operation);
  return value;
};
const exact = (await eda.lib_Device.getByLcscIds(['C2908601'])).find(device => device.otherProperty?.['Supplier Part'] === 'C2908601');
must(exact?.footprintUuid === '628e6ad9961541e1b7dc794c33b4a4f7', 'XH-3A library mismatch');
const result = [];
for (const [index, page] of pages.entries()) {
  const sheet = design.pages[index];
  if (__CLI__.args.startPage !== undefined && index < __CLI__.args.startPage) continue;
  const tab = must(await eda.dmt_EditorControl.openDocument(sheet.uuid), `Open ${page.name}`);
  must(await eda.dmt_EditorControl.activateDocument(tab), `Activate ${page.name}`);
  must(await eda.dmt_EditorControl.waitForDocumentReady(tab, 20000), `Load ${page.name}`);
  if ((await eda.dmt_Schematic.getCurrentSchematicPageInfo())?.uuid !== sheet.uuid) throw new Error('Unexpected schematic page');
  const parts = new Map((await eda.sch_PrimitiveComponent.getAll('part')).map(part => [part.getState_Designator(), part]));
  const relevant = page.rewire === 'page' ? sheet.components : index === 0 ? sheet.components.filter(part => ['R40', 'D7'].includes(part.ref)) : [];
  if (relevant.some(part => !parts.has(part.ref))) throw new Error(`Component inventory mismatch on ${page.name}`);
  const positions = index === 0 ? {R40:[225,170,0],D7:[495,170,0]} : page.moves ?? {};
  if (relevant.length) {
    const isTarget = page.rewire === 'page' ? () => true : (marker => marker.getState_Y() < 110);
    const wires = (await eda.sch_PrimitiveWire.getAll()).filter(wire => page.rewire === 'page' || wire.getState_Line().flat().every((value, position) => position % 2 === 0 || value < 110));
    if (wires.length) must(await eda.sch_PrimitiveWire.delete(wires), 'Remove superseded wires');
    for (const type of ['netport', 'netflag']) {
      const markers = (await eda.sch_PrimitiveComponent.getAll(type)).filter(isTarget);
      if (markers.length) must(await eda.sch_PrimitiveComponent.delete(markers), 'Remove superseded labels');
    }
    if (index === 3 && parts.get('J5').getState_ManufacturerId() !== 'XH-3A') {
      const old = parts.get('J5');
      const uniqueId = old.getState_UniqueId();
      const replacement = must(await eda.sch_PrimitiveComponent.create(exact, ...positions.J5.slice(0, 2), undefined, 0, false, true, true), 'Create XH-3A');
      must(await eda.sch_PrimitiveComponent.delete(old.getState_PrimitiveId()), 'Remove old CAN header');
      const current = must(await eda.sch_PrimitiveComponent.modify(replacement.getState_PrimitiveId(), {designator:'J5',uniqueId}), 'Restore CAN reference and linkage');
      if (current.getState_UniqueId() !== uniqueId) throw new Error('J5 unique ID not preserved');
      parts.set('J5', current);
    }
    const pins = new Map();
    for (const component of relevant) {
      const part = parts.get(component.ref);
      const [x, y, rotation] = positions[component.ref];
      const moved = must(await eda.sch_PrimitiveComponent.modify(part.getState_PrimitiveId(), {x,y,rotation}), `Move ${component.ref}`);
      for (const pin of await moved.getAllPins()) {
        const number = pin.getState_PinNumber();
        if (!(number in component.nets)) throw new Error(`Unexpected pin ${component.ref}.${number}`);
        const net = component.nets[number];
        if (net) pins.set(`${component.ref}.${number}`, {net,x:pin.getState_X(),y:pin.getState_Y(),rotation:pin.getState_Rotation()});
      }
    }
    for (const [first, second] of index === 0 ? [['R40.2','D7.1']] : page.links ?? []) {
      const start = pins.get(first), end = pins.get(second);
      if (!start || !end || start.net !== end.net || start.x >= end.x || start.rotation !== 0 || end.rotation !== 180) throw new Error(`Unqualified wire ${first} → ${second}`);
      const elbow = (start.x + end.x)/2;
      const vertices = start.y === end.y ? [start.x,start.y,end.x,end.y] : [start.x,start.y,elbow,start.y,elbow,end.y,end.x,end.y];
      must(await eda.sch_PrimitiveWire.create(vertices), `Link ${first} → ${second}`);
      const label = must(await eda.sch_PrimitiveComponent.createNetPort('BI',start.net,start.x+40,start.y,0), `Label ${start.net}`);
      const attr = (await eda.sch_PrimitiveAttribute.getAll(label.getState_PrimitiveId())).find(item => item.getState_Key() === 'Name');
      if (attr) await eda.sch_PrimitiveAttribute.modify(attr.getState_PrimitiveId(), {x:start.x+50,y:start.y+10,fontSize:7,keyVisible:false,valueVisible:true});
      pins.delete(first);
      pins.delete(second);
    }
    for (const [id, pin] of pins) {
      const angle = pin.rotation * Math.PI / 180;
      const x = Math.round(pin.x+25*Math.cos(angle)), y = Math.round(pin.y+25*Math.sin(angle));
      must(await eda.sch_PrimitiveWire.create([pin.x,pin.y,x,y]), `Wire ${id}`);
      if (pin.net === 'GND' && pin.rotation === 270) {
        must(await eda.sch_PrimitiveComponent.createNetFlag('Ground',pin.net,x,y,0), `Ground ${id}`);
      } else if (pin.net.startsWith('+') && pin.rotation === 90) {
        must(await eda.sch_PrimitiveComponent.createNetFlag('Power',pin.net,x,y,0), `Supply ${id}`);
      } else {
        const marker = must(await eda.sch_PrimitiveComponent.createNetPort('BI',pin.net,x,y,pin.rotation), `Label ${id}`);
        const attr = (await eda.sch_PrimitiveAttribute.getAll(marker.getState_PrimitiveId())).find(item => item.getState_Key() === 'Name');
        if (attr) await eda.sch_PrimitiveAttribute.modify(attr.getState_PrimitiveId(), {fontSize:7,keyVisible:false,valueVisible:true});
      }
    }
  }
  const existing = await eda.sch_PrimitiveText.getAll();
  const headers = existing.filter(text => text.getState_X() === 80).sort((first, second) => second.getState_Y()-first.getState_Y());
  if (headers.length !== 4) throw new Error(`Unexpected header text count on ${page.name}`);
  for (const [position, content] of [page.title, ...page.notes].entries()) {
    must(await eda.sch_PrimitiveText.modify(headers[position].getState_PrimitiveId(), {x:80,y:[1145,1110,1090][position],content}), 'Update sheet header');
  }
  must(await eda.sch_PrimitiveText.delete(headers[3].getState_PrimitiveId()), 'Remove legacy note');
  for (const [x,y,width,height,label] of page.blocks) {
    must(await eda.sch_PrimitiveRectangle.create(x,y,width,height,0,0,'#66869D','none',1), `Frame ${label}`);
    must(await eda.sch_PrimitiveText.create(x+12,y-9,label,0,'#173C56','Arial',11,true,false,false,1), `Heading ${label}`);
  }
  await eda.dmt_Schematic.modifySchematicPageTitleBlock(true, {Version:{showTitle:true,showValue:true,value:'RevC'}});
  must(await eda.dmt_Schematic.modifySchematicPageName(sheet.uuid,page.name), `Rename ${page.name}`);
  await eda.sch_Document.waitForAllDocsConsistent();
  await eda.sch_Document.save();
  result.push({uuid:sheet.uuid,name:page.name,blocks:page.blocks.length});
}
const persisted = await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000});
must(persisted.ok, 'Schematic persistence failed');
return {pages:result,persisted};
