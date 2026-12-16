const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const pours = [];
for (const pour of await eda.pcb_PrimitivePour.getAll()) {
  const region = await pour.getCopperRegion();
  pours.push({id: pour.getState_PrimitiveId(), name: pour.getState_PourName(),
    net: pour.getState_Net(), layer: pour.getState_Layer(), fills: region?.getState_PourFills() ?? []});
}
return {unit: 'mil', pours};
