const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const components = await eda.pcb_PrimitiveComponent.getAll();
const geometries = new Map();
const comps=[];
for (const component of components) {
  const footprint=component.getState_Footprint();
  const key=footprint.uuid;
  if (!geometries.has(key)) geometries.set(key,await eda.lib_Footprint.getGeometry(key,'project'));
  const geometry=geometries.get(key);
  const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(component.primitiveId);
  comps.push({id:component.primitiveId,des:component.designator,fp:key,layer:component.layer,x:component.x,y:component.y,rot:component.rotation,geometry,
    pins:pins.map(pin=>({n:pin.getState_PadNumber(),net:pin.getState_Net(),x:pin.getState_X(),y:pin.getState_Y(),pad:pin.getState_Pad(),rotation:pin.getState_Rotation(),layer:pin.getState_Layer()}))});
}
return {comps};
