const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const file = await eda.pcb_ManufactureData.getDsnFile();
if (!file?.size) throw new Error('Empty DSN export');
return {text:await file.text()};
