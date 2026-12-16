const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const components = await eda.pcb_PrimitiveComponent.getAll();
const parts = [];
for (const component of components) {
  const pins = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(component.primitiveId);
  parts.push({ref:component.designator,id:component.primitiveId,x:component.x,y:component.y,rotation:component.rotation,layer:component.layer,footprint:component.footprint,pins:pins.map(pin=>({id:pin.getState_PrimitiveId(),number:pin.getState_PadNumber(),net:pin.getState_Net(),x:pin.getState_X(),y:pin.getState_Y(),rotation:pin.getState_Rotation(),pad:pin.getState_Pad(),hole:pin.getState_Hole(),layer:pin.getState_Layer(),metallization:pin.getState_Metallization(),maskExpansion:pin.getState_SolderMaskAndPasteMaskExpansion()}))});
}
return {parts,layers:await eda.pcb_Layer.getAllLayers(),stackup:await eda.pcb_Layer.getStackup()};
