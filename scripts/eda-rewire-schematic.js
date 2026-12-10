const specification = __CLI__.args.specification;
const plan = __CLI__.args.plan;
const pageIndex = __CLI__.args.pageIndex;
const sheet = specification.pages[pageIndex];
const tab = await eda.dmt_EditorControl.openDocument(sheet.uuid);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('Page unavailable');
const wires = await eda.sch_PrimitiveWire.getAll();
if (wires.length && !await eda.sch_PrimitiveWire.delete(wires)) throw new Error('Wire cleanup failed');
for (const type of ['netflag','netport']) {
  const markers = await eda.sch_PrimitiveComponent.getAll(type);
  if (markers.length && !await eda.sch_PrimitiveComponent.delete(markers)) throw new Error('Marker cleanup failed');
}
const covered = new Set();
const groups = plan.pages[pageIndex].groups;
for (const group of groups) {
  for (const node of group.nodes) covered.add(node);
  for (const route of group.routes) await eda.sch_PrimitiveWire.create(route,group.net);
}
const all = await eda.sch_PrimitiveComponent.getAll('part');
const installed = new Map(all.map(part => [part.getState_Designator(), part]));
const output = [];
for (const part of sheet.components) {
  const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(installed.get(part.ref).getState_PrimitiveId());
  for (const pin of pins) {
    const number = pin.getState_PinNumber();
    const node = `${part.ref}.${number}`;
    const net = part.nets[number];
    if (!net || covered.has(node)) continue;
    const x = pin.getState_X(), y = pin.getState_Y(), rotation = pin.getState_Rotation();
    const angle = rotation * Math.PI / 180;
    const length = part.ref === 'U1' ? 45 : 25;
    let endpointX = Math.round(x + Math.cos(angle)*length);
    let endpointY = Math.round(y + Math.sin(angle)*length);
    const route = [x,y,endpointX,endpointY];
    const supply = ['+3V3','+5V_SYS','+5V_DUT','USB_3V3','VBUS_USB','VDDA_3V3','VREF_3V3','LIN_VSUP'].includes(net);
    const passive = /^[RCL]/.test(part.ref);
    if (passive && [90,270].includes(rotation) && net !== 'GND' && !supply) {
      endpointX += 30;
      route.push(endpointX,endpointY);
    }
    await eda.sch_PrimitiveWire.create(route);
    if (net === 'GND' && rotation === 270) {
      await eda.sch_PrimitiveComponent.createNetFlag('Ground',net,endpointX,endpointY,0);
    } else if (supply && rotation === 90) {
      await eda.sch_PrimitiveComponent.createNetFlag('Power',net,endpointX,endpointY,0);
    } else {
      const marker = await eda.sch_PrimitiveComponent.createNetPort('BI',net,endpointX,endpointY,passive ? (rotation === 180 ? 180 : 0) : rotation);
      const attributes = await eda.sch_PrimitiveAttribute.getAll(marker.getState_PrimitiveId());
      const name = attributes.find(attribute => attribute.getState_Key() === 'Name');
      const changes = {valueVisible:true,keyVisible:false,fontSize:part.ref === 'U1' ? 6 : 7};
      if (part.ref === 'U1' && [90,270].includes(rotation)) {
        changes.y = endpointY + (rotation === 90 ? 42 : -42);
        changes.alignMode = rotation === 90 ? 2 : 8;
      }
      if (name) await eda.sch_PrimitiveAttribute.modify(name.getState_PrimitiveId(),changes);
    }
    output.push({node,net});
  }
}
await eda.sch_Document.waitForAllDocsConsistent();
await eda.sch_Document.save();
return {page:sheet.uuid,groups:groups.length,remotePins:output.length};
