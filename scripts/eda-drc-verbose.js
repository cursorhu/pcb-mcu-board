const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
return await eda.pcb_Drc.check(true,false,true);
