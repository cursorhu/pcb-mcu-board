const sheet = specification.pages.find(item => item.uuid === __CLI__.args.page);
if (!sheet) throw new Error('Unknown page');
const tab = await eda.dmt_EditorControl.openDocument(sheet.uuid);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('Page not ready');
const current = await eda.dmt_Schematic.getCurrentSchematicPageInfo();
if (current.uuid !== sheet.uuid) throw new Error('Active page mismatch');
await eda.dmt_Schematic.modifySchematicPageTitleBlock(true, {
  Size: { showTitle: false, showValue: false, value: 'A3' },
  Company: { showTitle: false, showValue: true, value: 'Peripheral Test Platform' },
  Version: { showTitle: true, showValue: true, value: 'RevA DRAFT' },
});
const all = await eda.sch_PrimitiveComponent.getAll('part');
const installed = new Map(all.map(item => [item.getState_Designator(), item]));
const cache = new Map();
const result = [];
for (const part of sheet.components) {
  let primitive = installed.get(part.ref);
  if (primitive) {
    await eda.sch_PrimitiveComponent.modify(primitive.getState_PrimitiveId(), { x: part.x, y: part.y, rotation: part.rotation });
  } else {
    if (!cache.has(part.lcsc)) {
      const found = await eda.lib_Device.getByLcscIds([part.lcsc]);
      const exact = found.find(item => item.otherProperty?.['Supplier Part'] === part.lcsc);
      if (!exact) throw new Error(`Exact library part unavailable: ${part.lcsc}`);
      cache.set(part.lcsc, exact);
    }
    primitive = await eda.sch_PrimitiveComponent.create(cache.get(part.lcsc), part.x, part.y, undefined, part.rotation, false, true, true);
    await eda.sch_PrimitiveComponent.modify(primitive.getState_PrimitiveId(), { designator: part.ref });
  }
  const id = primitive.getState_PrimitiveId();
  const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(id);
  const pinData = pins.map(pin => ({ id: pin.getState_PrimitiveId(), number: pin.getState_PinNumber(), name: pin.getState_PinName(), x: pin.getState_X(), y: pin.getState_Y(), rotation: pin.getState_Rotation() }));
  const unknown = Object.keys(part.nets).filter(number => !pinData.some(pin => pin.number === number));
  if (unknown.length) throw new Error(`${part.ref}: unknown symbol pins ${unknown.join(',')}`);
  result.push({ ref: part.ref, primitiveId: id, role: part.role, pins: pinData });
}
await eda.sch_Document.save();
return { page: sheet.uuid, pageName: current.name, components: result };
