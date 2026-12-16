const {projectId, pages} = __CLI__.args;
const requireResult = (value, operation) => {
  if (!value) throw new Error(operation);
  return value;
};
if ((await eda.dmt_Project.getCurrentProjectInfo())?.uuid !== projectId) throw new Error('Unexpected project');
const applied = [];
for (const page of pages) {
  const tab = requireResult(await eda.dmt_EditorControl.openDocument(page.uuid), 'Open schematic');
  requireResult(await eda.dmt_EditorControl.activateDocument(tab), 'Activate schematic');
  requireResult(await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000), 'Load schematic');
  if ((await eda.dmt_Schematic.getCurrentSchematicPageInfo())?.uuid !== page.uuid) throw new Error('Unexpected sheet');
  const parts = await eda.sch_PrimitiveComponent.getAll('part');
  for (const part of parts) {
    if (!Object.keys(page.pins).some(pin => pin.startsWith(`${part.getState_Designator()}.`))) throw new Error('Unexpected part');
  }
  const wires = await eda.sch_PrimitiveWire.getAll();
  if (wires.length) requireResult(await eda.sch_PrimitiveWire.delete(wires), 'Clear obsolete wires');
  for (const type of ['netport', 'netflag']) {
    const markers = await eda.sch_PrimitiveComponent.getAll(type);
    if (markers.length) requireResult(await eda.sch_PrimitiveComponent.delete(markers), `Clear ${type}`);
  }
  for (const original of parts) {
    const ref = original.getState_Designator();
    const pose = page.moves[ref];
    const part = pose ? requireResult(await eda.sch_PrimitiveComponent.modify(original.getState_PrimitiveId(), {
      x: pose[0], y: pose[1], rotation: pose[2],
    }), `Move ${ref}`) : original;
    for (const pin of await part.getAllPins()) {
      const id = `${ref}.${pin.getState_PinNumber()}`;
      const expected = page.pins[id];
      const actual = [pin.getState_X(), pin.getState_Y(), pin.getState_Rotation()];
      if (!expected || !actual.every((value, index) => value === expected[index])) {
        throw new Error(`${id}: planned ${expected}, got ${actual}`);
      }
    }
  }
  for (const [net, points] of page.paths) {
    requireResult(await eda.sch_PrimitiveWire.create(points.flat()), `Draw ${net} ${JSON.stringify(points)}`);
  }
  for (const [net, x, y, style, rotation] of page.markers) {
    if (style === 'ground' || style === 'power') {
      requireResult(await eda.sch_PrimitiveComponent.createNetFlag(style === 'ground' ? 'Ground' : 'Power', net, x, y, rotation), `Place ${net} flag`);
    } else {
      await eda.sch_PrimitiveAttribute.createNetLabel(x, y, net);
    }
  }
  await eda.sch_Document.waitForAllDocsConsistent();
  requireResult(await eda.dmt_EditorControl.activateDocument(tab), 'Restore active schematic');
  requireResult(await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000), 'Reload schematic');
  if ((await eda.dmt_Schematic.getCurrentSchematicPageInfo())?.uuid !== page.uuid) throw new Error('Unexpected sheet after draw');
  const labels = new Map((await eda.sch_PrimitiveAttribute.getAll())
    .filter(attr => attr.getState_Key() === 'Name')
    .map(attr => [[attr.getState_Value(), attr.getState_X(), attr.getState_Y()].join(':'), attr.getState_PrimitiveId()]));
  for (const [net, x, y, style] of page.markers) {
    if (style === 'ground' || style === 'power') continue;
    const key = [net,x,y].join(':');
    requireResult(labels.has(key), `Missing label ${key}`);
    requireResult(await eda.sch_PrimitiveAttribute.modify(labels.get(key), {
      fontSize: 7, alignMode: style === 'left' ? 9 : 3, keyVisible: false, valueVisible: style !== 'hidden',
    }), `Style ${key}`);
  }
  for (const id of page.boxes) requireResult(await eda.sch_PrimitiveRectangle.delete(id), 'Remove obsolete frame');
  for (const id of page.headings) requireResult(await eda.sch_PrimitiveText.delete(id), 'Remove obsolete heading');
  for (const [x,y,width,height,title] of page.frames) {
    if (width) requireResult(await eda.sch_PrimitiveRectangle.create(x,y,width,height,0,0,'#66869D','none',1), `Frame ${title}`);
    requireResult(await eda.sch_PrimitiveText.create(x+(width ? 12 : 0),y-9,title,0,'#173C56','Arial',11,true,false,false,1), `Title ${title}`);
  }
  await eda.sch_Document.waitForAllDocsConsistent();
  await eda.sch_Document.save();
  applied.push({uuid:page.uuid, paths:page.paths.length, labels:page.markers.length});
}
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000});
requireResult(persist.ok, 'Schematic persistence failed');
return {applied,persist};
