const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (projectId !== 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe') throw new Error('Unexpected project');
const attributes = new Map((await eda.pcb_PrimitiveAttribute.getAll()).map(attr => [attr.getState_PrimitiveId(), attr.getState_Value()]));
const labels = new Map((await eda.pcb_PrimitiveString.getAll()).map(label => [label.getState_PrimitiveId(), label.getState_Text()]));
if (args.attributes.length !== 100 || args.attributes.some(attr => attributes.get(attr.id) !== attr.name) ||
    args.strings.some(label => labels.get(label.id) !== label.text)) throw new Error('Silkscreen identity mismatch');
for (const {id, name, ...position} of args.attributes) {
  if (!await eda.pcb_PrimitiveAttribute.modify(id, {...position, alignMode:5, fontSize:.8/.0254, lineWidth:.15/.0254,
    keyVisible:false, valueVisible:true})) throw new Error(`Designator update failed: ${name}`);
}
for (const {id, text, newText, ...position} of args.strings) {
  if (!await eda.pcb_PrimitiveString.modify(id, {...position, ...(newText ? {text:newText} : {})})) throw new Error(`Interface legend update failed: ${text}`);
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000});
if (!persist.ok) throw new Error('Silkscreen persistence failed');
return {designators:args.attributes.length, interfaceLabels:args.strings.length, persist};
