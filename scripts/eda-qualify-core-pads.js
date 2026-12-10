const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const all = await eda.pcb_PrimitiveComponent.getAll();
const changed = [];
for (const reference of ['U1','U2','U6']) {
  const component = all.find(item=>item.designator===reference);
  if (!component || component.rotation!==0) throw new Error(`Qualified orientation required: ${reference}`);
  for (const pin of await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(component.primitiveId)) {
    const number = Number(pin.getState_PadNumber());
    if (reference==='U2') {
      const expansion = pin.getState_SolderMaskAndPasteMaskExpansion() ?? {};
      const mask = pin.toAsync();
      mask.setState_SolderMaskAndPasteMaskExpansion({...expansion,topSolderMask:0.06/0.0254,bottomSolderMask:0.06/0.0254});
      await mask.done();
    }
    if (reference==='U6') {
      const expansion = pin.getState_SolderMaskAndPasteMaskExpansion() ?? {};
      const paste = pin.toAsync();
      paste.setState_SolderMaskAndPasteMaskExpansion({...expansion,topPasteMask:-100/0.0254,bottomPasteMask:-100/0.0254});
      await paste.done();
    }
    if ((reference==='U2' && number===29) || (reference==='U6' && number===9)) continue;
    const before = {id:pin.getState_PrimitiveId(),number,x:pin.getState_X(),y:pin.getState_Y(),pad:pin.getState_Pad(),rotation:pin.getState_Rotation()};
    if (Math.abs(before.rotation)>0.01) throw new Error(`Unexpected pad rotation: ${reference}.${number}`);
    const dx = before.x-component.x;
    const dy = before.y-component.y;
    const horizontal = Math.abs(dx)>Math.abs(dy);
    const normal = (reference==='U1' ? 7.75 : reference==='U2' ? 2.4 : 0.95)/0.0254;
    const longSide = (reference==='U1' ? 1.2 : reference==='U2' ? 0.95 : 0.5)/0.0254;
    const shortSide = (reference==='U6' ? 0.25 : 0.3)/0.0254;
    const x = horizontal ? component.x+Math.sign(dx)*normal : before.x;
    const y = horizontal ? before.y : component.y+Math.sign(dy)*normal;
    const pad = ['RECT',horizontal?longSide:shortSide,horizontal?shortSide:longSide,0];
    const editable = pin.toAsync();
    editable.setState_X(x);
    editable.setState_Y(y);
    editable.setState_Pad(pad);
    await editable.done();
    changed.push({reference,before,after:{x,y,pad}});
  }
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId:'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe',timeoutMs:60000});
if (!persist.ok) throw new Error('Pad override persistence failed');
for (const reference of ['U1','U2','U6']) {
  const component = all.find(item=>item.designator===reference);
  const actualPins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(component.primitiveId);
  for (const item of changed.filter(item=>item.reference===reference)) {
    const actual = actualPins.find(pin=>pin.getState_PrimitiveId()===item.before.id);
    if (!actual || Math.hypot(actual.getState_X()-item.after.x,actual.getState_Y()-item.after.y)>0.08 || Math.abs(actual.getState_Pad()[1]-item.after.pad[1])>0.08 || Math.abs(actual.getState_Pad()[2]-item.after.pad[2])>0.08) throw new Error(`Pad readback mismatch: ${reference}.${item.before.number}`);
  }
}
return {changed,persist,sources:{U1:'DS12288 Rev4 Figure72 p222',U2:'CP2102N Rev1.5 Table6.2 p35',U6:'TPS62162 SLVSAM2E DSG0008A example board layout'},scope:'Native PCB component pad overrides; library refresh requires reapplication and audits'};
