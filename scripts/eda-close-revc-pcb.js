const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (projectId !== 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe') throw new Error('Unexpected project');
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000});
if (!persist.ok || !await eda.dmt_EditorControl.closeDocument(tab)) throw new Error('PCB source is not ready for maintenance');
return {closed:true, persist};
