const specification = __CLI__.args;
const ensure = (condition, message) => {
  if (!condition) throw new Error(message);
  return condition;
};
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
ensure(projectId === specification.projectId, 'Unexpected project');
const activate = async uuid => {
  const tab = ensure(await eda.dmt_EditorControl.openDocument(uuid), `Cannot open ${uuid}`);
  await eda.dmt_EditorControl.activateDocument(tab);
  ensure(await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000), `Document unavailable: ${uuid}`);
  return tab;
};
const getNetlist = async () => {
  await eda.sch_Document.waitForAllDocsConsistent();
  const file = await eda.sch_ManufactureData.getNetlistFile('revc-cost-layout', 'EasyEDA');
  return Object.values(JSON.parse(await file.text()).components);
};
const attributeSnapshot = async primitiveId => (await eda.sch_PrimitiveAttribute.getAll(primitiveId))
  .map(attribute => ({
    key: attribute.getState_Key(),
    value: attribute.getState_Value(),
    x: attribute.getState_X(),
    y: attribute.getState_Y(),
    rotation: attribute.getState_Rotation(),
    fontSize: attribute.getState_FontSize(),
    alignMode: attribute.getState_AlignMode(),
    keyVisible: attribute.getState_KeyVisible(),
    valueVisible: attribute.getState_ValueVisible()
  }));
const pinMap = async primitiveId => new Map((await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(primitiveId))
  .map(pin => [pin.getState_PinNumber(), pin]));
let activeReference = 'startup';
let activePhase = 'project-check';
const routeBetween = (first, second, custom) => {
  if (custom) return custom;
  if (first.x === second.x || first.y === second.y) return [first.x, first.y, second.x, second.y];
  return [first.x, first.y, second.x, first.y, second.x, second.y];
};
const processPage = async page => {
  const tab = await activate(page.uuid);
  const currentNetlist = await getNetlist();
  const wires = await eda.sch_PrimitiveWire.getAll();
  const results = [];
  for (const substitution of page.substitutions) {
    activeReference = substitution.reference;
    activePhase = 'read-baseline';
    const oldNet = ensure(currentNetlist.find(part => part.props.Designator === substitution.reference),
      `${substitution.reference} missing from netlist`);
    ensure(oldNet.props['Unique ID'] === substitution.uniqueId, `${substitution.reference} Unique ID changed`);
    const oldMatches = substitution.expectedBefore.some(item => oldNet.props['Supplier Part'] === item.lcsc &&
      oldNet.props['Manufacturer Part'] === item.mpn);
    ensure(oldMatches, `Unexpected current part at ${substitution.reference}`);
    const oldPart = ensure((await eda.sch_PrimitiveComponent.getAll('part'))
      .find(part => part.getState_Designator() === substitution.reference), `${substitution.reference} missing from sheet`);
    const beforePins = await pinMap(oldPart.getState_PrimitiveId());
    const beforeAttributes = await attributeSnapshot(oldPart.getState_PrimitiveId());
    const candidate = ensure((await eda.lib_Device.getByLcscIds([substitution.after.lcsc]))
      .find(device => device.otherProperty?.['Supplier Part'] === substitution.after.lcsc),
    `Cannot load ${substitution.after.lcsc}`);
    ensure(candidate.otherProperty?.['Manufacturer Part'] === substitution.after.mpn &&
      candidate.footprintUuid === substitution.after.footprintUuid, `Wrong library item for ${substitution.reference}`);
    const removedWires = [];
    activePhase = 'trim-wires';
    for (const wire of wires) {
      const line = wire.getState_Line();
      const touchedPins = [...beforePins.entries()].filter(([number]) =>
        (substitution.removePins || []).includes(number)).map(([, pin]) => pin);
      const touchesRemovedPin = touchedPins.some(pin => line.some((value, index) =>
        index % 2 === 0 && value === pin.getState_X() && line[index + 1] === pin.getState_Y()));
      if (touchesRemovedPin) {
        removedWires.push(wire.getState_PrimitiveId());
      }
    }
    if (removedWires.length) ensure(await eda.sch_PrimitiveWire.delete(removedWires),
      `Cannot remove obsolete ${substitution.reference} wires`);
    for (const trim of substitution.trimWires || []) {
      const unusedPins = trim.removePins.map(number => ensure(beforePins.get(number),
        `Missing trim pin ${substitution.reference}.${number}`));
      const unusedCoordinates = unusedPins.map(pin => ({x:pin.getState_X(),y:pin.getState_Y()}));
      const sharedPin = ensure(beforePins.get(trim.keepPin), `Missing shared pin ${substitution.reference}.${trim.keepPin}`);
      const targetWire = wires.find(wire => {
        const line = wire.getState_Line();
        const hasShared = line.some((value,index) => index % 2 === 0 && value === sharedPin.getState_X() &&
          line[index+1] === sharedPin.getState_Y());
        return hasShared && unusedCoordinates.some(point => line.some((value,index) => index % 2 === 0 &&
          value === point.x && line[index+1] === point.y));
      });
      ensure(targetWire, `Cannot locate shared wire for ${substitution.reference}`);
      const flat = targetWire.getState_Line();
      const points = [];
      for (let index=0; index<flat.length; index+=2) points.push({x:flat[index],y:flat[index+1]});
      const edges = [];
      for (let index=1; index<points.length; index++) {
        const first = points[index-1];
        const second = points[index];
        const zero = first.x === second.x && first.y === second.y;
        const atUnused = point => unusedCoordinates.some(candidate => candidate.x === point.x && candidate.y === point.y);
        const atBranch = point => (trim.removeBranches || []).some(candidate => candidate.x === point.x && candidate.y === point.y);
        if (!zero && !atUnused(first) && !atUnused(second) && !atBranch(first) && !atBranch(second)) {
          edges.push([first.x,first.y,second.x,second.y]);
        }
      }
      ensure(edges.length && await eda.sch_PrimitiveWire.modify(targetWire.getState_PrimitiveId(), {line:edges}),
        `Cannot trim unused ${substitution.reference} ground branches`);
    }
    const draft = ensure(await eda.sch_PrimitiveComponent.create(candidate,
      substitution.placement?.x ?? oldPart.getState_X(), substitution.placement?.y ?? oldPart.getState_Y(),
      undefined, oldPart.getState_Rotation(), oldPart.getState_Mirror(), true, true),
    `Cannot place ${substitution.after.mpn}`);
    activePhase = 'replace-component';
    ensure(await eda.sch_PrimitiveComponent.delete(oldPart.getState_PrimitiveId()),
      `Cannot remove old ${substitution.reference}`);
    const newId = draft.getState_PrimitiveId();
    ensure(await eda.sch_PrimitiveComponent.modify(newId, {
      designator: substitution.reference,
      uniqueId: substitution.uniqueId
    }), `Cannot retain ${substitution.reference} identity`);
    await eda.sch_Document.waitForAllDocsConsistent();
    activePhase = 'read-new-pins';
    const newAttributes = await eda.sch_PrimitiveAttribute.getAll(newId);
    for (const oldAttribute of beforeAttributes) {
      const replacementAttribute = newAttributes.find(attribute => attribute.getState_Key() === oldAttribute.key);
      if (replacementAttribute && oldAttribute.key === 'Designator') {
        ensure(await eda.sch_PrimitiveAttribute.modify(replacementAttribute.getState_PrimitiveId(), {
          x: oldAttribute.x,
          y: oldAttribute.y,
          rotation: oldAttribute.rotation,
          fontSize: oldAttribute.fontSize,
          alignMode: oldAttribute.alignMode,
          keyVisible: oldAttribute.keyVisible,
          valueVisible: oldAttribute.valueVisible
        }), `Cannot restore ${substitution.reference} reference text`);
      }
    }
    const pinGeometry = await eda.sch_SourcePin.getGeometry({
      projectId,
      schematicName: 'MCU Peripheral Board',
      pageName: page.name,
      primitiveId: newId
    });
    ensure(pinGeometry?.ok && Array.isArray(pinGeometry.value),
      `Cannot read replacement pin geometry for ${substitution.reference}`);
    const afterPins = new Map(pinGeometry.value.map(pin => [pin.pinNumber, pin]));
    activePhase = 'reroute-pins';
    for (const connection of substitution.connections) {
      if (!oldNet.pinInfoMap[connection.old]?.net) continue;
      const oldPin = ensure(beforePins.get(connection.old), `Missing ${substitution.reference}.${connection.old}`);
      const newPin = ensure(afterPins.get(connection.next), `Missing ${substitution.reference}.${connection.next}`);
      const first = {x: oldPin.getState_X(), y: oldPin.getState_Y()};
      const second = {x: newPin.x, y: newPin.y};
      if (first.x !== second.x || first.y !== second.y) {
        ensure(await eda.sch_PrimitiveWire.create(routeBetween(first, second, connection.route)),
          `Cannot reroute ${substitution.reference}.${connection.next}`);
      }
    }
    if (substitution.extraGround) {
      const first = ensure(afterPins.get(substitution.extraGround[0]), 'Missing secondary GND pin');
      const second = ensure(afterPins.get(substitution.extraGround[1]), 'Missing exposed GND pin');
      ensure(await eda.sch_PrimitiveWire.create(routeBetween(
        {x: first.x, y: first.y},
        {x: second.x, y: second.y}, substitution.extraGroundRoute)),
      'Cannot join CP2102N ground pins');
    }
    for (const number of substitution.noConnect || []) {
      activePhase = `no-connect-${number}`;
      const pin = ensure(afterPins.get(number), `Missing no-connect pin ${substitution.reference}.${number}`);
      const result = await eda.sch_SourcePin.setNoConnect({
        projectId,
        schematicName: 'MCU Peripheral Board',
        pageName: page.name,
        primitiveId: newId,
        pinId: pin.pinId,
        noConnect: true
      });
      ensure(result?.ok, `Cannot mark ${substitution.reference}.${number} NC`);
    }
    await eda.sch_Document.waitForAllDocsConsistent();
    results.push({reference:substitution.reference,from:oldNet.props['Manufacturer Part'],to:substitution.after.mpn,
      removedWires,uniqueId:substitution.uniqueId});
    activePhase = 'done';
  }
  return {tab,results};
};
const pageResults = [];
try {
  for (const page of specification.pages) pageResults.push(await processPage(page));
} catch (error) {
  throw new Error(`${activeReference} ${activePhase}: ${error.message}`);
}
const strictErc = await eda.sch_Drc.check(true, false, true);
ensure(Array.isArray(strictErc) && !strictErc.length && await eda.sch_Drc.check(true, false, false),
  `Schematic ERC failed: ${JSON.stringify(strictErc.slice(0,20))}`);
await eda.sch_Document.save();
const persistence = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs:60000});
ensure(persistence.ok, 'Schematic changes did not persist');
const pcbTab = await activate(specification.pcbUuid);
ensure(await eda.pcb_Document.importChanges(specification.schematicUuid, true), 'Cannot sync schematic changes to PCB');
await eda.sch_Document.waitForAllDocsConsistent();
const components = await eda.pcb_PrimitiveComponent.getAll();
const update = async (reference, properties) => {
  const part = ensure(components.find(component => component.designator === reference), `PCB component ${reference} missing`);
  ensure(await eda.pcb_PrimitiveComponent.modify(part.primitiveId, properties), `Cannot update ${reference}`);
};
await update('SW1', {rotation:0});
await update('J7', {rotation:270});
const copperRebuild = await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
const pcbDrc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
await eda.pcb_Document.startCalculatingRatline();
const rats = await eda.pcb_Document.getRatlines({limit:500});
return {pageResults, strictErc:strictErc.length, persistence, copperRebuild,
  drc:{state:pcbDrc.state,totalCount:pcbDrc.totalCount,failedItems:pcbDrc.failedItems,
    violations:pcbDrc.violations.slice(0,30)}, ratlines:rats.items, ratsHasMore:rats.hasMore, pcbTab};
