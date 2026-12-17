const projectId = 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe';
const schematicName = 'MCU Peripheral Board';
const pageName = 'USB Console';
const ensure = (condition,message) => {
  if (!condition) throw new Error(message);
  return condition;
};
const activate = async uuid => {
  const tab = ensure(await eda.dmt_EditorControl.openDocument(uuid), `Cannot open ${uuid}`);
  await eda.dmt_EditorControl.activateDocument(tab);
  ensure(await eda.dmt_EditorControl.waitForDocumentReady(tab,30000), `Document not ready: ${uuid}`);
};
const getParts = async () => {
  await eda.sch_Document.waitForAllDocsConsistent();
  return Object.values(JSON.parse(await (await eda.sch_ManufactureData.getNetlistFile('revc-usb-console','EasyEDA')).text()).components);
};
const pins = {'1':'','2':'','3':'GND','4':'USB_DP','5':'USB_DM','6':'USB_3V3','7':'VBUS_USB','8':'USB_VBUS_SENSE',
  '9':'USB_RST_N','10':'','11':'USB_ACTIVE','12':'GND','13':'','14':'','15':'','16':'','17':'CP_RX','18':'CP_TX','19':'','20':'','21':'GND'};
let phase = 'preflight';
try {
  ensure((await eda.dmt_Project.getCurrentProjectInfo())?.uuid === projectId, 'Unexpected project');
  await activate('0c4b45e51b94865e');
  const before = await getParts();
  const baseline = before.find(part => part.props.Designator === 'U2');
  ensure(baseline?.props['Unique ID'] === 'gge32' && baseline.props['Supplier Part'] === 'C1550553', 'Unexpected U2 baseline');
  const original = ensure((await eda.sch_PrimitiveComponent.getAll('part')).find(part => part.getState_Designator() === 'U2'), 'Missing U2');
  const candidate = (await eda.lib_Device.getByLcscIds(['C1550542']))
    .find(device => device.otherProperty?.['Supplier Part'] === 'C1550542');
  ensure(candidate?.otherProperty['Manufacturer Part'] === 'CP2102N-A02-GQFN20' &&
    candidate.footprintUuid === '9185ea0ec32c41b39bb7379698aaac36', 'Wrong QFN20 part');
  const oldWires = ['0d7c3b8693be8d08','3c7dcf407bcf1807'];
  const wires = await eda.sch_PrimitiveWire.getAll();
  ensure(oldWires.every(id => wires.some(wire => wire.getState_PrimitiveId() === id)), 'Unexpected USB wiring baseline');
  phase = 'remove-old-wires';
  ensure(await eda.sch_PrimitiveWire.delete(oldWires), 'Cannot remove obsolete U2 wires');
  phase = 'remove-old-symbol';
  ensure(await eda.sch_PrimitiveComponent.delete(original.getState_PrimitiveId()), 'Cannot remove old U2');
  await eda.sch_Document.waitForAllDocsConsistent();
  phase = 'create-new-symbol';
  const replacement = ensure(await eda.sch_PrimitiveComponent.create(candidate,950,895,undefined,0,false,true,true), 'Cannot place QFN20');
  const newId = replacement.getState_PrimitiveId();
  phase = 'name-new-symbol';
  ensure(await eda.sch_PrimitiveComponent.modify(newId,{designator:'U2',uniqueId:'gge32'}), 'Cannot retain U2 identity');
  await eda.sch_Document.waitForAllDocsConsistent();
  phase = 'wire-new-symbol';
  const geometry = await eda.sch_SourcePin.getGeometry({projectId,schematicName,pageName,primitiveId:newId});
  ensure(geometry.ok && geometry.value.length === 21, 'Unexpected QFN20 pin geometry');
  const wired = [
    ['17',1030,905,1050,905], ['18',1030,915,1050,915], ['21',1030,945,1050,945],
    ['11',1030,845,1100,845,'USB_ACTIVE'], ['12',1030,855,1100,855,'GND']
  ];
  for (const [number,x,y,endX,endY,net] of wired) {
    ensure(geometry.value.some(pin => pin.pinNumber === number && pin.x === x && pin.y === y), `Unexpected pad position U2.${number}`);
    ensure(await eda.sch_PrimitiveWire.create([x,y,endX,endY],net), `Cannot wire U2.${number}`);
  }
  ensure(await eda.sch_PrimitiveWire.create([795,645,795,680],'USB_ACTIVE'), 'Cannot retain JP1 power control');
  for (const [number,net] of Object.entries(pins)) {
    if (net) continue;
    const pin = geometry.value.find(item => item.pinNumber === number);
    ensure(pin && (await eda.sch_SourcePin.setNoConnect({projectId,schematicName,pageName,primitiveId:newId,pinId:pin.pinId,noConnect:true})).ok,
      `Cannot mark U2.${number} NC`);
  }
  phase = 'verify-netlist';
  const after = await getParts();
  const canonical = parts => parts.filter(part => part.props.Designator !== 'U2')
    .sort((first,second) => first.props.Designator.localeCompare(second.props.Designator));
  const actual = after.find(part => part.props.Designator === 'U2');
  const netMap = Object.fromEntries(Object.entries(actual.pinInfoMap).map(([number,pin]) => [number,pin.net || '']));
  ensure(actual.props['Unique ID'] === 'gge32' && actual.props['Supplier Part'] === 'C1550542' &&
    JSON.stringify(netMap) === JSON.stringify(pins) && JSON.stringify(canonical(after)) === JSON.stringify(canonical(before)),
    `Unexpected QFN20 netlist: ${JSON.stringify(netMap)}`);
  const violations = await eda.sch_Drc.check(true,false,true);
  ensure(!violations.length && await eda.sch_Drc.check(true,false,false), `ERC: ${JSON.stringify(violations)}`);
  await eda.sch_Document.save();
  ensure((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok, 'Schematic persistence failed');
  await activate('d8438260eac7ffc6');
  phase = 'synchronize-pcb';
  ensure(await eda.pcb_Document.importChanges('9b1ef864e3e9bf8c',true), 'Cannot sync U2 to PCB');
  const pcbPart = ensure((await eda.pcb_PrimitiveComponent.getAll()).find(part => part.designator === 'U2'), 'Missing U2 on PCB');
  ensure(await eda.pcb_PrimitiveComponent.modify(pcbPart.primitiveId,{x:-566.9,y:381.82,rotation:270}), 'Cannot place U2 on PCB');
  return {erc:0,pins:netMap};
} catch (error) {
  throw new Error(`${phase}: ${error.message}`);
}
