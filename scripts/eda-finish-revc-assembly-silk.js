const args = __CLI__.args.finalSilk;
const ensure = (passed, message) => { if (!passed) throw new Error(message); return passed; };
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
ensure(projectId === 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe', 'Unexpected project');
const tab = ensure(await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6'), 'PCB unavailable');
await eda.dmt_EditorControl.activateDocument(tab);
ensure(await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000), 'PCB not ready');
const labels = new Map((await eda.pcb_PrimitiveString.getAll()).map(label => [label.getState_PrimitiveId(), label.getState_Text()]));
const designators = new Map((await eda.pcb_PrimitiveAttribute.getAll()).filter(attr => attr.getState_Key() === 'Designator')
  .map(attr => [attr.getState_Value(), attr.getState_PrimitiveId()]));
ensure(args.labels.every(label => [label.from, `${label.from}: TX G RX`, label.text].includes(labels.get(label.id))) &&
  args.obsolete.every(id => !labels.has(id) || labels.get(id) === 'TX G RX') &&
  Object.keys(args.designators).every(ref => designators.has(ref)), 'Unexpected initial legends');
for (const {id,text,xMm,yMm} of args.labels) ensure(await eda.pcb_PrimitiveString.modify(id,
  {text,x:xMm/.0254,y:yMm/.0254,alignMode:5,rotation:0,fontSize:.74/.0254,lineWidth:.15/.0254}), `Cannot format ${text}`);
const obsolete = args.obsolete.filter(id => labels.has(id));
if (obsolete.length) ensure(await eda.pcb_PrimitiveString.delete(obsolete), 'Cannot remove redundant legends');
for (const [ref,[x,y]] of Object.entries(args.designators)) ensure(await eda.pcb_PrimitiveAttribute.modify(designators.get(ref),
  {x:x/.0254,y:y/.0254,alignMode:5,layer:3,rotation:0,mirror:false,fontSize:.74/.0254,lineWidth:.15/.0254,
    keyVisible:false,valueVisible:true}), `Cannot place ${ref} legend`);
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
ensure(drc.state === 'passed' && !drc.totalCount && !drc.failedItems, JSON.stringify(drc.violations.slice(0,15)));
await eda.pcb_Document.save();
ensure((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok, 'PCB did not persist');
return {drc:drc.totalCount};
