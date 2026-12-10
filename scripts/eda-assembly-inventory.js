const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const components = await eda.pcb_PrimitiveComponent.getAll();
return {
  dfm:await eda.pcb_Dfm.getDfmAvailability(),
  strings:await eda.pcb_PrimitiveString.getAll(),
  attributes:await eda.pcb_PrimitiveAttribute.getAll(),
  standalonePads:await eda.pcb_PrimitivePad.getAll(),
  components:components.map(component=>({ref:component.designator,id:component.primitiveId,x:component.x,y:component.y,rotation:component.rotation})),
  netLength:await eda.pcb_Drc.getAllDifferentialPairs()
};
