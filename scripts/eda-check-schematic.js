const tab = await eda.dmt_EditorControl.openDocument('88852289654435b6');
await eda.dmt_EditorControl.activateDocument(tab);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('MCU sheet unavailable');
await eda.sch_Document.waitForAllDocsConsistent();
return {passed:await eda.sch_Drc.check(true,false,false),violations:await eda.sch_Drc.check(true,false,true)};
