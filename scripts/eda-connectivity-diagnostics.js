const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const pins = [];
for (const component of await eda.pcb_PrimitiveComponent.getAll()) {
  for (const pin of await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(component.primitiveId)) {
    pins.push({id: pin.getState_PrimitiveId(), reference: component.designator,
      pin: pin.getState_PadNumber(), net: pin.getState_Net(), layer: pin.getState_Layer()});
  }
}
const before = await eda.pcb_Document.getCalculatingRatlineStatus();
if (__CLI__.args?.refresh) await eda.pcb_Document.startCalculatingRatline();
const ratlines = [];
let cursor;
do {
  const page = await eda.pcb_Document.getRatlines({limit: 200, ...(cursor ? {cursor} : {})});
  ratlines.push(...page.items);
  cursor = page.hasMore ? page.nextCursor : undefined;
} while (cursor);
return {vias: await eda.pcb_PrimitiveVia.getAll(), pins, ratlineState: before, ratlines};
