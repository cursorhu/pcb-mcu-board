const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const existing = await eda.pcb_PrimitiveString.getAll();
const made = [];
for (const label of args.labels) {
  const found = existing.find(item=>Math.hypot(item.x-label.x/0.0254,item.y-label.y/0.0254)<0.1);
  if (found) {
    await eda.pcb_PrimitiveString.modify(found.primitiveId,{text:label.text,fontSize:label.height/0.0254});
    continue;
  }
  const item = await eda.pcb_PrimitiveString.create(3,label.x/0.0254,label.y/0.0254,label.text,'default',label.height/0.0254,6,3,0,false,0,false,true);
  if (!item) throw new Error(`Label creation failed: ${label.text}`);
  made.push({id:item.getState_PrimitiveId(),...label});
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId:'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe',timeoutMs:60000});
if (!persist.ok) throw new Error('Label persistence failed');
return {made,visualReview:'not_performed_human_required',persist};
