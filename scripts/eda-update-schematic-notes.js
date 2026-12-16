const changed = [];
const prepared = [];
for (const sheet of __CLI__.args.pages) {
  const tab = await eda.dmt_EditorControl.openDocument(sheet.page);
  if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('Schematic page unavailable');
  const texts = await eda.sch_PrimitiveText.getAll();
  const operations = [];
  for (const [previous, replacement] of Object.entries(sheet.replacements)) {
    const text = texts.find(item => item.getState_Content() === previous);
    if (!text && texts.some(item => item.getState_Content() === replacement)) continue;
    if (!text) throw new Error(`Required note missing on ${sheet.page}: ${previous}`);
    operations.push({id: text.getState_PrimitiveId(), previous, replacement});
  }
  prepared.push({page: sheet.page, operations});
}
for (const sheet of prepared) {
  const tab = await eda.dmt_EditorControl.openDocument(sheet.page);
  if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('Schematic page unavailable');
  for (const {id, previous, replacement} of sheet.operations) {
    const actual = await eda.sch_PrimitiveText.modify(id, {content: replacement});
    if (!actual) throw new Error('Schematic note modification failed');
    changed.push({page: sheet.page, previous, replacement});
  }
  await eda.sch_Document.save();
}
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId: 'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe', timeoutMs: 60000});
if (!persist.ok) throw new Error('Schematic note persistence failed');
return {changed, persist};
