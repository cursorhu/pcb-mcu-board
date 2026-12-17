const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
await eda.dmt_EditorControl.activateDocument(tab);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');

const api = eda.pcb_PrimitiveString;
const strings = await api.getAll();
const byId = new Map(strings.map(item => [item.getState_PrimitiveId(),item]));
const moves = [
  ['a44aa252cb4ca7b3','CAN DBG',{x:812,y:565}],
  ['5eb0ce88bcc805a8','LIN DBG',{x:766,y:-37}],
  ['4e2e4b03f33d3b66','CAN TERM',{x:752,y:76}],
  ['96c840e68b4e6db1','SWD',{x:-1014,y:-312}],
  ['dd1e3a5425076c3d','CS1',{text:'35 CS1',x:774,y:-680,mirror:false,fontSize:29.53}],
  ['eb4d9250d06a811f','GND',{text:'36-38 GND',x:974,y:-680,mirror:false,fontSize:29.53}]
];
const remove = [
  ['645968a7b6b11ad3','TX'],['0d2485262d02fac8','G'],['87f431cc5137a374','RX'],
  ['cbbd252120b03e3a','TX'],['6d7406677ff74851','G'],['aefcaf04a2d34c6b','RX'],
  ['8c3c86ca3b7040b0','GND'],['6f4c50474e154af5','GND'],
  ['ee149c9ddb8f6fd4','J11.1'],['f2d974279a9ddfd9','J12.1']
];
for (const [id,text] of [...moves,...remove]) {
  if (byId.get(id)?.getState_Text()!==text) throw new Error(`Unexpected ${text} primitive: ${id}`);
}
const gpio = strings.filter(item => item.getState_Layer()===3 && Math.abs(item.getState_X())<=900 &&
  [-614.5669,-653.937].some(y=>Math.abs(item.getState_Y()-y)<0.01));
if (gpio.length!==34) throw new Error(`Unexpected J12 legend count: ${gpio.length}`);
for (const item of gpio) {
  if (!await api.modify(item.getState_PrimitiveId(),{y:item.getState_Y()-15})) throw new Error('Cannot align J12 legend');
}
for (const [id,text,options] of moves) {
  if (!await api.modify(id,options)) throw new Error(`Cannot reposition ${text}`);
}
if (!await api.delete(remove.map(([id])=>id))) throw new Error('Cannot remove old legends');
for (const [x,y] of [[725,522],[725,-80]]) {
  if (!await api.create(3,x,y,'1 TX  2 G  3 RX','default',29.53,5.91,5,0,false,0,false,true)) {
    throw new Error('Cannot add ordered DBG legend');
  }
}

const attributes = eda.pcb_PrimitiveAttribute;
const designators = new Map((await attributes.getAll()).filter(item=>item.getState_Key()==='Designator')
  .map(item=>[item.getState_Value(),item.getState_PrimitiveId()]));
for (const [ref,x,y] of [['D4',675,-390],['D5',942,-370],['C29',895,-54],['C28',441,-307],['R28',500,-46]]) {
  const id = designators.get(ref);
  if (!id || !await attributes.modify(id,{x,y,rotation:0,alignMode:5})) throw new Error(`Cannot align ${ref}`);
}
await eda.pcb_Document.save();
return {gpioLegendsMoved:gpio.length};
