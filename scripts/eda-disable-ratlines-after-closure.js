const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!tab || !await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (!projectId) throw new Error('PCB project unavailable');

const ratlineStatus = () => eda.pcb_Document.getCalculatingRatlineStatus();
if (await ratlineStatus() !== 'active' && !await eda.pcb_Document.startCalculatingRatline()) {
  throw new Error('Cannot enable ratline calculation for verification');
}
if (await ratlineStatus() !== 'active') throw new Error('Ratline calculation is not active');

const rebuilt = await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
if (!rebuilt.length) throw new Error('No copper pours rebuilt');
for (const pour of await eda.pcb_PrimitivePour.getAll()) {
  const region = await pour.getCopperRegion();
  if (!region?.getState_PourFills()?.length) throw new Error(`Empty copper pour: ${pour.getState_PourName()}`);
}
const drc = await eda.pcb_Drc.checkDetailed({includeGroups: true});
const rats = await eda.pcb_Document.getRatlines({limit: 1});
if (await ratlineStatus() !== 'active' || !Array.isArray(rats.items) || rats.items.length !== 0 ||
    rats.hasMore !== false || (rats.total !== undefined && rats.total !== 0) ||
    drc.state !== 'passed' || drc.totalCount !== 0 || drc.failedItems !== 0 || drc.violations?.length !== 0) {
  throw new Error(`PCB not closed; ratlines remain enabled (page=${rats.items?.length}, DRC=${drc.totalCount}, failed=${drc.failedItems})`);
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId, timeoutMs: 60000});
if (!persist.ok) throw new Error('PCB persistence failed');
if (!await eda.pcb_Document.stopCalculatingRatline() || await ratlineStatus() !== 'inactive') {
  throw new Error('Cannot verify ratline calculation is inactive');
}
return {ratlineState: 'inactive', verifiedRatlines: 0, nativeDrcViolations: 0, nativeDrcFailedItems: 0, persist};
