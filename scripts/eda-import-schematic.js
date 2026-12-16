const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
if (!await eda.pcb_Document.importChanges('9b1ef864e3e9bf8c',true)) throw new Error('Schematic import failed');
await eda.pcb_Document.save();
return {imported:true,components:(await eda.pcb_PrimitiveComponent.getAll()).map(item=>({ref:item.designator,id:item.primitiveId,x:item.x,y:item.y,rotation:item.rotation,layer:item.layer}))};
