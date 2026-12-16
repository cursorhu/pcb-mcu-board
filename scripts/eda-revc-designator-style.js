const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const changed=[];
for (const attribute of await eda.pcb_PrimitiveAttribute.getAll()) {
  if (attribute.getState_Key()!=='Designator') continue;
  await eda.pcb_PrimitiveAttribute.modify(attribute.getState_PrimitiveId(),{fontSize:.8/.0254,lineWidth:.15/.0254,keyVisible:false,valueVisible:true});
  changed.push({id:attribute.getState_PrimitiveId(),reference:attribute.getState_Value()});
}
if (changed.length!==100) throw new Error(`Unexpected designator count ${changed.length}`);
await eda.pcb_Document.save();
const persist=await eda.sch_SourceDocument.waitForPersistReady({projectId:'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe',timeoutMs:60000});
if (!persist.ok) throw new Error('Designator persistence failed');
return {changed,heightMm:.8,strokeMm:.15,humanSilkscreenReview:'pending_required_before_fabrication',persist};
