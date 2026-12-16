const tab = await eda.dmt_EditorControl.openDocument(__CLI__.args.uuid);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('Sheet unavailable');
const part = (await eda.sch_PrimitiveComponent.getAll('part')).find(item=>item.getState_Designator()==='U2');
return {part,pins:await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(part.getState_PrimitiveId()),wires:await eda.sch_PrimitiveWire.getAll()};
