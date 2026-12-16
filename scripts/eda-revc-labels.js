const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const previous = await eda.pcb_PrimitiveString.getAll();
if (previous.length) await eda.pcb_PrimitiveString.delete(previous.map(item=>item.getState_PrimitiveId()));
const made=[];
for (const label of __CLI__.args.labels) {
  const item = await eda.pcb_PrimitiveString.create(label.layer,label.x/.0254,label.y/.0254,label.text,'default',label.height/.0254,label.stroke/.0254,label.align,label.rotation,false,0,label.mirror ?? false,true);
  if (!item) throw new Error(`Label failed: ${label.text}`);
  made.push({id:item.getState_PrimitiveId(),...label});
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId:'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe',timeoutMs:60000});
if (!persist.ok) throw new Error('Label persistence failed');
return {made,persist,humanSilkscreenReview:'pending'};
