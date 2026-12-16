const must = (value, message) => { if (!value) throw new Error(message); return value; };
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
must(projectId === 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe', 'Unexpected project');
const tab = must(await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6'), 'PCB unavailable');
await eda.dmt_EditorControl.activateDocument(tab);
must(await eda.dmt_EditorControl.waitForDocumentReady(tab,30000), 'PCB not ready');
const strings = new Map((await eda.pcb_PrimitiveString.getAll()).map(label => [label.getState_PrimitiveId(),label]));
const labels = [
  ['f4f3b0d37c5588b9','BOOT',-26.4,17.85], ['a67436547840c1a0','USB RUN',-25.0,-4.1],
  ['1873920ee39d1d3c','SDA',-22.88,17.03],
  ['c151b8b1fd513f71','SCK',20.85,14.45], ['e2f57b2fa3b2d3f9','MOSI',20.85,13.37],
  ['a77f6b96c325846e','4: 9-16V IN',10.7,-13.15], ['ed51d87c981a4c52','3: VSUP OUT',10.7,-14.32],
  ['21c1b4ddd0779556','TX G RX',23.5,-17.19],
  ['467f398ed7316c46','PD2',-12.95,-15.61], ['323922acfe0f2d12','PB7',-9.88,-15.61],
];
const designators = new Map((await eda.pcb_PrimitiveAttribute.getAll()).filter(attr => attr.getState_Key() === 'Designator')
  .map(attr => [attr.getState_Value(),attr.getState_PrimitiveId()]));
const moved = [['D2',21.2,14.65,0], ['R32',-9.74,-13.88,0], ['SW2',-28.6,15.5,90]];
must(labels.every(([id,text]) => strings.get(id)?.getState_Text() === text) && moved.every(([ref]) => designators.has(ref)), 'Unexpected silkscreen');
for (const [id,text,x,y] of labels) must(await eda.pcb_PrimitiveString.modify(id,{x:x/.0254,y:y/.0254}), `Cannot move ${text}`);
for (const [ref,x,y,rotation] of moved) must(await eda.pcb_PrimitiveAttribute.modify(designators.get(ref),
  {x:x/.0254,y:y/.0254,rotation,alignMode:5}), `Cannot move ${ref}`);
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
must(drc.state === 'passed' && !drc.totalCount && !drc.failedItems, JSON.stringify(drc.violations.slice(0,12)));
await eda.pcb_Document.save();
must((await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000})).ok, 'Silkscreen did not persist');
return {labels:labels.length, designators:moved.length, drc:0};
