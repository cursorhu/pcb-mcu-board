const specification = __CLI__.args;
const schematicId = '9b1ef864e3e9bf8c';
const schematicName = 'MCU Peripheral Board';
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (projectId !== 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe') throw new Error('Unexpected project');

async function activate(uuid) {
  const tab = await eda.dmt_EditorControl.openDocument(uuid);
  if (!tab || !await eda.dmt_EditorControl.activateDocument(tab) || !await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error(`Unavailable sheet ${uuid}`);
  if ((await eda.dmt_Schematic.getCurrentSchematicPageInfo())?.uuid !== uuid) throw new Error(`Unexpected active sheet for ${uuid}`);
}

async function checkedPort(id, expected, replacement) {
  const port = (await eda.sch_PrimitiveComponent.getAll('netport')).find(item => item.getState_PrimitiveId() === id);
  if (!port || ![expected, replacement].includes(port.getState_Name())) throw new Error(`Unexpected port ${id}: ${port?.getState_Name()}`);
  return port;
}

async function addDevice(device, ref, x, y, rotation) {
  const part = await eda.sch_PrimitiveComponent.create(device, x, y, undefined, rotation, false, true, true);
  if (!part) throw new Error(`Could not create ${ref}`);
  const named = await eda.sch_PrimitiveComponent.modify(part.getState_PrimitiveId(), {designator: ref});
  if (named?.getState_Designator() !== ref) throw new Error(`Designator mismatch ${ref}`);
  return named;
}

const usbPage = '0c4b45e51b94865e';
const linPage = '69a845838e77b41d';
const supplierIds = [...new Set([specification.rdReplacement, ...specification.devices.map(device => device[1])])];
const candidates = await eda.lib_Device.getByLcscIds(supplierIds);
const devices = new Map(candidates.map(part => [part.otherProperty?.['Supplier Part'], part]));
for (const id of supplierIds) if (!devices.has(id)) throw new Error(`Missing exact library part ${id}`);
const geometries = new Map();
for (const id of supplierIds) {
  const part = devices.get(id);
  const geometry = await eda.lib_Symbol.getGeometry(part.symbolUuid, part.libraryUuid);
  if (!geometry?.pins?.length) throw new Error(`Missing symbol geometry ${id}`);
  geometries.set(id, geometry);
}
for (const [ref, id, , , nets] of specification.devices) {
  const pins = new Set(geometries.get(id).pins.map(pin => pin.pinNumber));
  if (Object.keys(nets).some(number => !pins.has(number))) throw new Error(`Unmapped pin ${ref}`);
}
await activate(linPage);
await checkedPort(specification.linPortToRename, 'LIN_12V_IN', 'LIN_FUSED');
await activate(usbPage);
for (const id of specification.usbPortsToRename) await checkedPort(id, 'VBUS_USB', 'VBUS_RAW');
const originalRd = (await eda.sch_PrimitiveComponent.getAll('part')).filter(part => ['R9', 'R10'].includes(part.getState_Designator()));
if (originalRd.length !== 2) throw new Error('Missing CC terminations');
for (const part of originalRd) {
  const geometry = geometries.get(specification.rdReplacement);
  const angle = part.getState_Rotation() * Math.PI / 180;
  const originals = await part.getAllPins();
  for (const pin of geometry.pins) {
    const actual = originals.find(item => item.getState_PinNumber() === pin.pinNumber);
    const x = part.getState_X() + pin.x * Math.cos(angle) - pin.y * Math.sin(angle);
    const y = part.getState_Y() + pin.x * Math.sin(angle) + pin.y * Math.cos(angle);
    if (!actual || Math.hypot(x - actual.getState_X(), y - actual.getState_Y()) > 0.01) throw new Error('Rd replacement requires rewiring');
  }
}

const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo(schematicId);
const existing = pages.find(item => item.name === specification.sheet);
const pageId = existing?.uuid ?? await eda.dmt_Schematic.createSchematicPage(schematicId);
if (!pageId) throw new Error('Protection page creation failed');
if ((await eda.dmt_Schematic.getSchematicPageInfo(pageId))?.name !== specification.sheet) {
  await eda.dmt_Schematic.modifySchematicPageName(pageId, specification.sheet);
}
await activate(pageId);
if ((await eda.sch_PrimitiveComponent.getAll('part')).length) throw new Error('Protection page is not empty');
await eda.dmt_Schematic.modifySchematicPageTitleBlock(true, {
  Size:{showTitle:false, showValue:false, value:'A3'},
  Version:{showTitle:true, showValue:true, value:'RevC'},
});
await eda.sch_PrimitiveText.create(180, 1070, specification.title, 0, null, null, 16, true);
for (const [x, y, text] of specification.notes) await eda.sch_PrimitiveText.create(x, y, text, 0, null, null, 9);
for (const [ref, id, x, y, nets] of specification.devices) {
  const part = await addDevice(devices.get(id), ref, x, y, 0);
  for (const pin of await part.getAllPins()) {
    const number = pin.getState_PinNumber();
    const net = nets[number];
    if (!net) {
      const marked = await eda.sch_SourcePin.setNoConnect({projectId, schematicName, pageName:specification.sheet, primitiveId:part.getState_PrimitiveId(), pinId:pin.getState_PrimitiveId(), noConnect:true});
      if (!marked.ok) throw new Error(`Could not mark ${ref}.${number} NC`);
      continue;
    }
    const angle = pin.getState_Rotation() * Math.PI / 180;
    const startX = pin.getState_X(), startY = pin.getState_Y();
    const endX = Math.round(startX + Math.cos(angle) * 25), endY = Math.round(startY + Math.sin(angle) * 25);
    if (!await eda.sch_PrimitiveWire.create([startX, startY, endX, endY])) throw new Error(`Wire rejected ${ref}.${number}`);
    const marker = await eda.sch_PrimitiveComponent.createNetPort('BI', net, endX, endY, pin.getState_Rotation());
    if (!marker) throw new Error(`Port rejected ${ref}.${number}`);
    const attribute = (await eda.sch_PrimitiveAttribute.getAll(marker.getState_PrimitiveId())).find(item => item.getState_Key() === 'Name');
    if (attribute) await eda.sch_PrimitiveAttribute.modify(attribute.getState_PrimitiveId(), {fontSize:6, keyVisible:false, valueVisible:true});
  }
}
await eda.sch_Document.waitForAllDocsConsistent();
await eda.sch_Document.save();

await activate(usbPage);
for (const id of specification.usbPortsToRename) {
  const port = await checkedPort(id, 'VBUS_USB', 'VBUS_RAW');
  await port.setState_Name('VBUS_RAW').done();
  await checkedPort(id, 'VBUS_RAW', 'VBUS_RAW');
}
for (const original of originalRd) {
  const ref = original.getState_Designator();
  const x = original.getState_X(), y = original.getState_Y(), angle = original.getState_Rotation();
  if (!await eda.sch_PrimitiveComponent.delete(original.getState_PrimitiveId())) throw new Error(`Could not replace ${ref}`);
  await addDevice(devices.get(specification.rdReplacement), ref, x, y, angle);
}
await eda.sch_Document.save();

await activate(linPage);
const linPort = await checkedPort(specification.linPortToRename, 'LIN_12V_IN', 'LIN_FUSED');
await linPort.setState_Name('LIN_FUSED').done();
await checkedPort(specification.linPortToRename, 'LIN_FUSED', 'LIN_FUSED');
await eda.sch_Document.waitForAllDocsConsistent();
await eda.sch_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000});
if (!persist.ok) throw new Error('Protection schematic did not persist');
return {pageId, devices:specification.devices.length, persist};
