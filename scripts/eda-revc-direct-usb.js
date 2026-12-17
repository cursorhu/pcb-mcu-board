const project = await eda.dmt_Project.getCurrentProjectInfo();
const projectId = project?.uuid;
const ensure = (value, message) => {
  if (!value) throw new Error(message);
  return value;
};
const activate = async uuid => {
  const tab = ensure(await eda.dmt_EditorControl.openDocument(uuid), `Cannot open ${uuid}`);
  await eda.dmt_EditorControl.activateDocument(tab);
  ensure(await eda.dmt_EditorControl.waitForDocumentReady(tab,30000), `Cannot activate ${uuid}`);
};
const netlist = async () => {
  await eda.sch_Document.waitForAllDocsConsistent();
  const file = await eda.sch_ManufactureData.getNetlistFile('revc-direct-usb', 'EasyEDA');
  return Object.fromEntries(Object.values(JSON.parse(await file.text()).components)
    .map(part => [part.props.Designator,part]));
};
const persist = async () => {
  await eda.sch_Document.save();
  ensure((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok,'Schematic save failed');
};
ensure(projectId,'No active project');
await activate('88852289654435b6');
const before = await netlist();
ensure(before.JP1?.props['Unique ID'] === 'gge106' && before.J14?.props['Supplier Part'] === 'C5372826' &&
  before.J15?.props['Supplier Part'] === 'C5372826','Unexpected hardware baseline');
await activate('1c137eda970d2d24');
ensure(await eda.sch_PrimitiveWire.delete(['9397b010367189d7','2b99a5e316c50f0d']),'Cannot remove JP1 wiring');
ensure(await eda.sch_PrimitiveComponent.delete('3e77d4d628b4f2bc'),'Cannot remove JP1');
await eda.sch_Document.waitForAllDocsConsistent();
ensure(await eda.sch_PrimitiveWire.create([[280,890,380,890],[380,890,380,835],[380,890,420,890],
  [420,890,420,930],[420,930,480,930]],'USB_ACTIVE'),'Cannot wire power switch to USB_ACTIVE');
ensure(await eda.sch_PrimitiveText.modify('6cc672bc5c1e9858',{
  content:'USB_ACTIVE enables main power after USB configuration | 5V_DUT default OFF (100 mA)'
}),'Cannot update power note');
await persist();
await activate('0c4b45e51b94865e');
ensure(await eda.sch_PrimitiveText.modify('cf11aa847be8662c',{
  content:'Program and verify CP2102N MaxPower = 500 mA before normal USB-powered operation'
}),'Cannot update USB note');
await persist();
await activate('69a845838e77b41d');
await activate('88852289654435b6');
const swd = (await eda.sch_PrimitiveComponent.getAll('part')).find(part => part.getState_Designator() === 'J1');
const candidate = ensure(swd?.getState_Component(),'Missing existing 2.54 mm SWD header');
ensure(before.J1.props['Supplier Part'] === 'C9900019266','Unexpected model for the SWD header');
await activate('69a845838e77b41d');
for (const [ref, id, x, y, note, bus] of [
  ['J14','05a3ede5b6f63230',285,490,'e386d246038b6c7f','CAN'],
  ['J15','f3c21d297e33ede8',1020,365,'bfbe7fa997c1deec','LIN']
]) {
  ensure(await eda.sch_PrimitiveComponent.delete(id),`Cannot remove ${ref}`);
  await eda.sch_Document.waitForAllDocsConsistent();
  const header = ensure(await eda.sch_PrimitiveComponent.create(candidate,x,y,undefined,0,false,true,true),`Cannot place ${ref}`);
  ensure(await eda.sch_PrimitiveComponent.modify(header.getState_PrimitiveId(),{
    designator:ref, uniqueId:before[ref].props['Unique ID']
  }),`Cannot retain ${ref} identity`);
  ensure(await eda.sch_PrimitiveText.modify(note,{content:`${bus} MCU LOGIC PROBE / 3.3 V / 2.54 mm`}),`Cannot update ${ref} note`);
}
await persist();
await activate('88852289654435b6');
const after = await netlist();
ensure(!after.JP1 && Object.keys(after).length === Object.keys(before).length-1,'Unexpected component change');
for (const [ref, part] of Object.entries(after)) {
  const previous = before[ref];
  const expected = Object.fromEntries(Object.entries(previous.pinInfoMap)
    .map(([pin, data]) => [pin,data.net === 'SYS_EN' ? 'USB_ACTIVE' : data.net]));
  const actual = Object.fromEntries(Object.entries(part.pinInfoMap).map(([pin, data]) => [pin,data.net]));
  ensure(JSON.stringify(actual) === JSON.stringify(expected),`Unexpected ${ref} nets: ${JSON.stringify(actual)}`);
  if (['J14','J15'].includes(ref)) ensure(part.props['Supplier Part'] === 'C9900019266',`Wrong ${ref} part`);
  else ensure(part.props['Supplier Part'] === previous.props['Supplier Part'],`Unexpected ${ref} part change`);
}
const erc = await eda.sch_Drc.check(true,false,true);
ensure(!erc.length && await eda.sch_Drc.check(true,false,false),`ERC: ${JSON.stringify(erc)}`);
await persist();
await activate('d8438260eac7ffc6');
ensure(await eda.pcb_Document.importChanges('9b1ef864e3e9bf8c',true),'Cannot sync PCB');
return {erc:0,parts:Object.keys(after).length};
