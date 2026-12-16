const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const changes = [];
for (const specification of __CLI__.args.lines ?? []) {
  const line = await eda.pcb_PrimitiveLine.get(specification.id);
  if (!line || line.net!==specification.net) throw new Error(`Line identity changed: ${specification.id}`);
  for (const [key,value] of Object.entries(specification.before)) {
    if (Math.abs(line[key]-value)>.01) throw new Error(`Line state changed: ${specification.id}/${key}`);
  }
  changes.push({id:specification.id,net:line.net,before:specification.before,after:specification.properties});
}
for (const specification of __CLI__.args.vias ?? []) {
  const via = await eda.pcb_PrimitiveVia.get(specification.id);
  if (!via || via.net!==specification.net) throw new Error(`Via identity changed: ${specification.id}`);
  for (const [key,value] of Object.entries(specification.before)) {
    if (Math.abs(via[key]-value)>.01) throw new Error(`Via state changed: ${specification.id}/${key}`);
  }
  changes.push({id:specification.id,net:via.net,before:specification.before,after:specification.properties});
}
for (const specification of __CLI__.args.lines ?? []) {
  await eda.pcb_PrimitiveLine.modify(specification.id,specification.properties);
}
for (const specification of __CLI__.args.vias ?? []) {
  await eda.pcb_PrimitiveVia.modify(specification.id,specification.properties);
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId:'ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe',timeoutMs:60000});
if (!persist.ok) throw new Error('Copper fix persistence failed');
return {changes,persist};
