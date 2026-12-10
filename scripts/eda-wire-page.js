const sheet = specification.pages.find(item => item.uuid === __CLI__.args.page);
if (!sheet) throw new Error('Unknown page');
const tab = await eda.dmt_EditorControl.openDocument(sheet.uuid);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('Page not ready');
const current = await eda.dmt_Schematic.getCurrentSchematicPageInfo();
if (current.uuid !== sheet.uuid) throw new Error('Page mismatch');
if ((await eda.sch_PrimitiveWire.getAll()).length && !__CLI__.args.onlyReferences) throw new Error('Page already wired; inspect before rerunning');
const all = await eda.sch_PrimitiveComponent.getAll('part');
const installed = new Map(all.map(part => [part.getState_Designator(), part]));
const output = [];
for (const part of sheet.components) {
  if (__CLI__.args.onlyReferences && !__CLI__.args.onlyReferences.includes(part.ref)) continue;
  const primitive = installed.get(part.ref);
  if (!primitive) throw new Error(`Missing component ${part.ref}`);
  const id = primitive.getState_PrimitiveId();
  const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(id);
  for (const pin of pins) {
    const number = pin.getState_PinNumber();
    const net = part.nets[number];
    const pinId = pin.getState_PrimitiveId();
    if (net === undefined || net === null) {
      const nc = await eda.sch_SourcePin.setNoConnect({projectId:specification.projectUuid,schematicName:'MCU Peripheral Board',pageName:current.name,primitiveId:id,pinId,noConnect:true});
      if (!nc.ok) throw new Error(`${part.ref}.${number}: NC ${JSON.stringify(nc)}`);
      output.push({ref:part.ref, pin:number, net:null, noConnect:true});
      continue;
    }
    const x = pin.getState_X();
    const y = pin.getState_Y();
    const rotation = pin.getState_Rotation();
    const angle = rotation * Math.PI / 180;
    const length = part.ref === 'U1' ? 35 : 20;
    const endpointX = Math.round(x + Math.cos(angle)*length);
    const endpointY = Math.round(y + Math.sin(angle)*length);
    await eda.sch_PrimitiveWire.create([x,y,endpointX,endpointY]);
    const supply = ['+3V3','+5V_SYS','+5V_DUT','USB_3V3','VBUS_USB','VDDA_3V3','VREF_3V3','LIN_VSUP'].includes(net);
    if (net === 'GND' && rotation === 270) {
      await eda.sch_PrimitiveComponent.createNetFlag('Ground',net,endpointX,endpointY,0);
    } else if (supply && rotation === 90) {
      await eda.sch_PrimitiveComponent.createNetFlag('Power',net,endpointX,endpointY,0);
    } else {
      await eda.sch_PrimitiveComponent.createNetPort('BI',net,endpointX,endpointY,rotation);
    }
    output.push({ref:part.ref,pin:number,net,x,y,endpointX,endpointY});
  }
}
if (!__CLI__.args.onlyReferences) {
  await eda.sch_PrimitiveText.create(80,-55,sheet.title,0,'#17365D','Arial',16,true);
  for (let index=0;index<sheet.notes.length;index++) {
    await eda.sch_PrimitiveText.create(80,-90-index*18,sheet.notes[index],0,undefined,'Arial',8);
  }
}
await eda.sch_Document.waitForAllDocsConsistent();
await eda.sch_Document.save();
return {page:sheet.uuid,pageName:current.name,pins:output};
