const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
return {
  fills: (await eda.pcb_PrimitiveFill.getAll()).map(item => ({id:item.getState_PrimitiveId(),layer:item.getState_Layer(),net:item.getState_Net(),polygon:item.getState_ComplexPolygon().getSource()})),
  polylines: (await eda.pcb_PrimitivePolyline.getAll()).map(item => ({id:item.getState_PrimitiveId(),layer:item.getState_Layer(),polygon:item.getState_Polygon().getSource()})),
  holes: (await eda.pcb_PrimitivePad.getAll()).filter(item => /^MH/.test(item.getState_PadNumber())).map(item => ({id:item.getState_PrimitiveId(),number:item.getState_PadNumber(),x:item.getState_X(),y:item.getState_Y()})),
  strings: (await eda.pcb_PrimitiveString.getAll()).map(item => ({id:item.getState_PrimitiveId(),text:item.getState_Text(),x:item.getState_X(),y:item.getState_Y(),layer:item.getState_Layer()})),
  pours: (await eda.pcb_PrimitivePour.getAll()).map(item => ({id:item.getState_PrimitiveId(),name:item.getState_PourName(),net:item.getState_Net(),layer:item.getState_Layer()}))
};
