const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const copper = [
  {id:'4483a3319f69d00b',startX:1123.7,startY:159.4,endX:1213.7,endY:159.4,lineWidth:12},
  {id:'0732848d7cd1058f',startX:1213.7,startY:159.4,endX:1218.7,endY:154.4,lineWidth:12},
  {id:'00b84f5897a377c7',startX:1218.7,startY:154.4,endX:1288.7,endY:154.4,lineWidth:12},
  {id:'b18ea1c71368643c',startX:1288.7,startY:154.4,endX:1293.7,endY:159.4,lineWidth:12}
];
for (const {id,...coordinates} of copper) {
  const before = await eda.pcb_PrimitiveLine.get(id);
  if (!before || before.net !== 'LIN_VSUP') throw new Error(`LIN patch precondition failed: ${id}`);
  await eda.pcb_PrimitiveLine.modify(id,coordinates);
}
const strings = await eda.pcb_PrimitiveString.getAll();
const obsolete = strings.filter(item=>Math.abs(item.y*0.0254+38.8)<0.02 && item.x*0.0254>=-2.1 && item.x*0.0254<=10.5);
const oldGpio = strings.find(item=>item.text==='GPIO' && Math.abs(item.y*0.0254+31)<0.02);
if (oldGpio) obsolete.push(oldGpio);
if (obsolete.length) await eda.pcb_PrimitiveString.delete(obsolete.map(item=>item.primitiveId));
const labels = [
  {old:'MCU PERIPHERAL TEST',text:'MCU PERIPHERAL TEST',x:14,y:-23,height:0.9},
  {old:'STM32G474 / RevA',text:'STM32G474 / RevB',x:14,y:-24.5,height:0.8},
  {old:'3V3 I/O ONLY',text:'3V3 I/O ONLY',x:14,y:-26,height:0.8},
  {text:'Designed by cursorhu',x:14,y:-28,height:1.0},
  {text:'J11 GPIO C/D/E',x:-37,y:8,height:0.8},
  {text:'J12 GPIO B/E',x:-34,y:-21.5,height:0.8},
  {text:'J13 GPIO A/B/C',x:4,y:-23,height:0.8}
];
const made = [];
for (const label of labels) {
  const found = strings.find(item=>item.text===(label.old ?? label.text) || item.text===label.text);
  const properties = {text:label.text,x:label.x/0.0254,y:label.y/0.0254,fontSize:label.height/0.0254};
  if (found) {
    await eda.pcb_PrimitiveString.modify(found.primitiveId,properties);
  } else {
    const item = await eda.pcb_PrimitiveString.create(3,properties.x,properties.y,label.text,'default',properties.fontSize,6,3,0,false,0,false,true);
    made.push({id:item.getState_PrimitiveId(),...label});
  }
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId:'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe',timeoutMs:60000});
if (!persist.ok) throw new Error('RevB refinement persistence failed');
return {copper,deletedLabels:obsolete.map(item=>item.text),labels,made,persist};
