const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const components = await eda.pcb_PrimitiveComponent.getAll();
const byReference = new Map(components.map(component => [component.designator, component]));
const moved = [];
for (const [reference, position] of Object.entries(args.place)) {
  const component = byReference.get(reference);
  if (!component) throw new Error(`Missing component ${reference}`);
  await eda.pcb_PrimitiveComponent.modify(component.primitiveId, {x:position.x, y:position.y, rotation:position.rot});
  const actual = await eda.pcb_PrimitiveComponent.get(component.primitiveId);
  if (Math.abs(actual.x-position.x)>0.01 || Math.abs(actual.y-position.y)>0.01 || actual.rotation!==position.rot) throw new Error(`Placement mismatch ${reference}`);
  moved.push(reference);
}
await eda.pcb_Document.save();
return {moved, count:moved.length};
