const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
const labels = await eda.pcb_PrimitiveString.getAll();
const changed = [];
for (const item of args.labels) {
  const before = labels.filter(label => label.getState_Layer() === item.layer &&
    [item.text, item.previous].includes(label.getState_Text()));
  if (before.length > 1 || (!before.length && item.previous)) throw new Error(`Silk baseline differs: ${item.text}`);
  const x = item.x / .0254;
  const y = item.y / .0254;
  if (before.length && before[0].getState_Text() === item.text &&
      Math.hypot(before[0].getState_X() - x, before[0].getState_Y() - y) < .001) continue;
  const modified = before.length
    ? await eda.pcb_PrimitiveString.modify(before[0].getState_PrimitiveId(), {text:item.text, x, y})
    : await eda.pcb_PrimitiveString.create(item.layer, x, y, item.text, 'default', 0.8 / .0254, 0.15 / .0254, 5, 0, false, 0, false, true);
  if (!modified) throw new Error(`Silk change failed: ${item.text}`);
  changed.push(item.text);
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000});
if (!persist.ok) throw new Error('Silkscreen persistence failed');
return {changed, persist};
