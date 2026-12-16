const {projectUuid, pages} = __CLI__.args;
if ((await eda.dmt_Project.getCurrentProjectInfo())?.uuid !== projectUuid) throw new Error('Unexpected project');
const geometry = {};
for (const {uuid} of pages) {
  const tab = await eda.dmt_EditorControl.openDocument(uuid);
  await eda.dmt_EditorControl.activateDocument(tab);
  if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error(`Cannot open ${uuid}`);
  if ((await eda.dmt_Schematic.getCurrentSchematicPageInfo())?.uuid !== uuid) throw new Error('Unexpected schematic sheet');
  geometry[uuid] = {
    parts: await Promise.all((await eda.sch_PrimitiveComponent.getAll('part')).map(async part => [
      part.getState_Designator(), part.getState_X(), part.getState_Y(), part.getState_Rotation(),
      (await part.getAllPins()).map(pin => [pin.getState_PinNumber(), pin.getState_X(), pin.getState_Y(), pin.getState_Rotation()]),
    ])),
    boxes: (await eda.sch_PrimitiveRectangle.getAll()).map(frame => frame.getState_PrimitiveId()),
    texts: (await eda.sch_PrimitiveText.getAll()).map(text => [text.getState_PrimitiveId(), text.getState_X(), text.getState_Y(), text.getState_Content()]),
  };
}
return geometry;
