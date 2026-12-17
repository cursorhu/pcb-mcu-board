const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
await eda.dmt_EditorControl.activateDocument(tab);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const api = eda.pcb_PrimitiveString;
const changes = [
  ['96c840e68b4e6db1','SWD/JTAG','SWD',-1014,-325],
  ['1c0af56fd03d8873','RESET','RESET',-1022,-95],
  ['7f0fd224cff022e7','LIN','LIN',867,-287]
];
for (const [id,before,text,x,y] of changes) {
  const current = await api.get(id);
  if (![text,before].includes(current?.getState_Text()) || !await api.modify(id,{text,x,y})) {
    throw new Error(`Cannot update ${text} legend`);
  }
}
const labels = await api.getAll();
for (const [text,y] of [['DIO',-385],['GND',-485],['CLK',-585]]) {
  const exists = labels.some(label => label.getState_Layer() === 3 && label.getState_Text() === text &&
    Math.hypot(label.getState_X()+915,label.getState_Y()-y) < 2);
  if (!exists && !await api.create(3,-915,y,text,'default',.8/.0254,.15/.0254,5,0,false,0,false,true)) {
    throw new Error(`Cannot mark SWD ${text}`);
  }
}
const j1 = (await eda.pcb_PrimitiveAttribute.getAll()).find(attr =>
  attr.getState_Key() === 'Designator' && attr.getState_Value() === 'J1');
if (!j1 || !await eda.pcb_PrimitiveAttribute.modify(j1.getState_PrimitiveId(), {
  x:-1104,y:-485,rotation:90,fontSize:.8/.0254,lineWidth:.15/.0254,alignMode:5,keyVisible:false,valueVisible:true
})) throw new Error('Cannot restore J1 designator');
await eda.pcb_Document.save();
return {labels:['SWD','DIO','GND','CLK','RESET','LIN']};
