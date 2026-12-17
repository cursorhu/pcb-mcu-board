const projectId = 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe';
const schematicName = 'MCU Peripheral Board';
const pageName = 'MCU Clock Debug';
const ensure = (condition, message) => {
  if (!condition) throw new Error(message);
  return condition;
};
const activate = async uuid => {
  const tab = ensure(await eda.dmt_EditorControl.openDocument(uuid), `Cannot open ${uuid}`);
  await eda.dmt_EditorControl.activateDocument(tab);
  ensure(await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000), `Document not ready: ${uuid}`);
};
const getParts = async () => {
  await eda.sch_Document.waitForAllDocsConsistent();
  const file = await eda.sch_ManufactureData.getNetlistFile('revc-swd3', 'EasyEDA');
  return Object.values(JSON.parse(await file.text()).components);
};
ensure((await eda.dmt_Project.getCurrentProjectInfo())?.uuid === projectId, 'Unexpected project');
await activate('88852289654435b6');
const previous = await getParts();
const old = previous.find(part => part.props.Designator === 'J1');
ensure(old?.props['Supplier Part'] === 'C5155080' && old.props['Unique ID'] === 'gge22', 'Unexpected J1 baseline');
const parts = await eda.sch_PrimitiveComponent.getAll('part');
const schematicParts = new Map(parts.map(part => [part.getState_Designator(), part.getState_PrimitiveId()]));
const candidate = (await eda.lib_Device.getByLcscIds(['C9900019266']))
  .find(device => device.otherProperty?.['Supplier Part'] === 'C9900019266');
ensure(candidate?.footprintUuid === '28ec716cb96a485887b9d342b47ecf21', 'Unexpected 2.54 mm header footprint');
const wires = await eda.sch_PrimitiveWire.getAll();
const oldWireIds = ['0cb215c15ec8b9a6', '4bed2d6eaec12ea1', '6e252e6d057d28b1', '3bef926643cb6807',
  '040d6d209fe02425', '93956b1418f208bc', '2a0a40fa7dbe72eb', 'b8dcecdc19096dad', '9a4041672f3f180e'];
ensure(oldWireIds.every(id => wires.some(wire => wire.getState_PrimitiveId() === id)), 'Unexpected debug wiring baseline');
const power = (await eda.sch_PrimitiveComponent.getAll('netflag'))
  .find(marker => marker.getState_X() === 1170 && marker.getState_Y() === 470 && marker.getState_Name() === '+3V3');
ensure(power, 'Missing old debug power marker');
const header = ensure(await eda.sch_PrimitiveComponent.create(candidate, 1235, 430, undefined, 0, false, true, true), 'Cannot place J1');
const headerId = header.getState_PrimitiveId();
ensure(await eda.sch_PrimitiveWire.delete(oldWireIds), 'Cannot delete old header wires');
ensure(await eda.sch_PrimitiveComponent.delete(schematicParts.get('J1')), 'Cannot delete old header');
ensure(await eda.sch_PrimitiveComponent.delete(power.getState_PrimitiveId()), 'Cannot delete old power marker');
ensure(await eda.sch_PrimitiveComponent.modify(headerId, {designator:'J1', uniqueId:'gge22'}), 'Cannot retain J1 identity');
await eda.sch_Document.waitForAllDocsConsistent();
const geometry = async primitiveId => {
  const result = await eda.sch_SourcePin.getGeometry({projectId, schematicName, pageName, primitiveId});
  return ensure(result?.ok && result.value, 'Cannot read source pins');
};
const pins = await geometry(headerId);
for (const [number, net, vertical] of [['1','SWDIO_TMS',440], ['2','GND',430], ['3','SWCLK_TCK',420]]) {
  ensure(pins.some(pin => pin.pinNumber === number && pin.x === 1215 && pin.y === vertical), `Unexpected J1.${number} geometry`);
  const route = net === 'GND' ? [1215,430,1160,430,1160,390] : [1215,vertical,1180,vertical];
  ensure(await eda.sch_PrimitiveWire.create(route, net === 'GND' ? undefined : net), `Cannot wire J1.${number}`);
}
const mcuId = schematicParts.get('U1');
const mcuPins = await geometry(mcuId);
for (const number of ['78','90']) {
  const pin = ensure(mcuPins.find(item => item.pinNumber === number), `Missing U1.${number}`);
  const result = await eda.sch_SourcePin.setNoConnect({projectId, schematicName, pageName, primitiveId:mcuId, pinId:pin.pinId, noConnect:true});
  ensure(result?.ok, `Cannot mark U1.${number} NC`);
}
const actual = new Map((await getParts()).map(part => [part.props.Designator, part]));
ensure(actual.size === previous.length, 'Unexpected schematic inventory change');
const headerNets = {'1':'SWDIO_TMS', '2':'GND', '3':'SWCLK_TCK'};
const nets = part => Object.fromEntries(Object.entries(part.pinInfoMap).map(([pin, info]) => [pin, info.net || '']));
for (const part of previous) {
  const ref = part.props.Designator;
  const expected = ref === 'J1' ? headerNets : nets(part);
  if (ref === 'U1') expected['78'] = expected['90'] = '';
  ensure(JSON.stringify(nets(actual.get(ref))) === JSON.stringify(expected), `Unexpected schematic net change at ${ref}: ${JSON.stringify(nets(actual.get(ref)))}`);
}
const violations = await eda.sch_Drc.check(true, false, true);
ensure(!violations.length && await eda.sch_Drc.check(true, false, false), `ERC: ${JSON.stringify(violations)}`);
for (const [id,content] of [['15f84909a420406a','3-pin SWD (2.54 mm): 1 SWDIO / 2 GND / 3 SWCLK | No VTref or nRESET'],
  ['1ae7ec50a3b9eee9','SWD / 2.54 mm']]) {
  ensure(await eda.sch_PrimitiveText.modify(id,{content}), `Cannot update SWD sheet text ${id}`);
}
await eda.sch_Document.save();
ensure((await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000})).ok, 'Schematic persistence failed');
await activate('d8438260eac7ffc6');
ensure(await eda.pcb_Document.importChanges('9b1ef864e3e9bf8c', true), 'Cannot sync PCB from schematic');
return {headerNets, erc:0};
