const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab, 30000)) throw new Error('PCB unavailable');
const seedLines = await eda.pcb_PrimitiveLine.getAll();
for (const net of args.requiredSeedNets ?? args.skipNets ?? []) {
  if (!seedLines.some(line=>line.net===net && [1,2].includes(line.layer))) throw new Error(`Protected net has no seed copper: ${net}`);
}
const seedDrc = await eda.pcb_Drc.checkDetailed();
if (seedDrc.failedItems || seedDrc.violations.some(violation=>violation.errorType!=='No Connection')) throw new Error('Seed DRC clearance/physical gate failed');
const stackup = await eda.pcb_Layer.getStackup();
const physicalOrder = stackup.layers.filter(layer=>layer.kind==='copper').sort((first,second)=>first.zIndex-second.zIndex).map(layer=>layer.layerId);
if (JSON.stringify(physicalOrder)!=='[1,15,16,2]') throw new Error('Unexpected physical copper order');
const padMetadata = new Map();
for (const component of await eda.pcb_PrimitiveComponent.getAll()) {
  for (const pin of await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(component.primitiveId)) {
    const shape = pin.getState_Pad();
    const metadata = {comp:component.designator};
    if (shape[0]==='POLYGON') {
      const source = shape[1];
      if (!source.every(item=>typeof item==='number' || item==='L')) throw new Error('Polygon requires qualified path parser');
      const coordinates = source.filter(item=>typeof item==='number');
      if (coordinates.length%2) throw new Error('Invalid polygon coordinates');
      metadata.poly = [];
      for (let index=0;index<coordinates.length;index+=2) metadata.poly.push(coordinates.slice(index,index+2));
      const xs = metadata.poly.map(point=>point[0]);
      const ys = metadata.poly.map(point=>point[1]);
      const x = pin.getState_X();
      const y = pin.getState_Y();
      if (x<Math.min(...xs) || x>Math.max(...xs) || y<Math.min(...ys) || y>Math.max(...ys)) throw new Error('Polygon coordinates require world-space calibration');
      metadata.w = Math.max(...xs)-Math.min(...xs);
      metadata.h = Math.max(...ys)-Math.min(...ys);
    }
    padMetadata.set(pin.getState_PrimitiveId(),metadata);
  }
}
const originalPostMessage = globalThis.Worker.prototype.postMessage;
let job;
let layerOrderCorrection;
globalThis.Worker.prototype.postMessage = function(payload,...options) {
  if (payload?.type==='run' && payload.jobId===job?.jobId && payload.board?.layers) {
    const before = payload.board.layers.map(layer=>layer.id);
    if (before.length!==physicalOrder.length || before.some(layer=>!physicalOrder.includes(layer))) throw new Error('Worker copper inventory mismatch');
    const layers = [...payload.board.layers].sort((first,second)=>physicalOrder.indexOf(first.id)-physicalOrder.indexOf(second.id));
    const polygonCorrections = [];
    const pads = payload.board.pads.map(pad=>{
      const metadata = padMetadata.get(pad.id);
      if (!metadata) return pad;
      if (!metadata.poly) return {...pad,comp:metadata.comp};
      polygonCorrections.push({id:pad.id,comp:metadata.comp,num:pad.num,before:pad.poly,after:metadata.poly});
      return {...pad,comp:metadata.comp,poly:metadata.poly,w:metadata.w,h:metadata.h,rot:0,r:0};
    });
    layerOrderCorrection = {before,after:layers.map(layer=>layer.id),polygonCorrections,componentPadCount:padMetadata.size};
    payload = {...payload,board:{...payload.board,layers,pads}};
  }
  return originalPostMessage.call(this,payload,...options);
};
try {
  const {requiredSeedNets, ...engineConfig} = args;
  job = await eda.pcb_Document.startAutoRouting({optimization:2,existingPrimitiveMode:'keep',engineConfig});
  if (!job?.jobId) throw new Error('Router returned no job handle');
  const deadline = Date.now()+480000;
  while (Date.now()<deadline) {
    const status = await eda.pcb_Document.getAutoJobStatus(job.jobId);
    if (['completed','failed','canceled','cancelled'].includes(status.state)) {
      await eda.pcb_Document.save();
      return {jobId:job.jobId,status,layerOrderCorrection,log:await eda.pcb_Document.getAutoJobLog(job.jobId)};
    }
    await new Promise(resolve=>setTimeout(resolve,1000));
  }
  await eda.pcb_Document.cancelAutoJob(job.jobId);
  throw new Error('Router exceeded 480 seconds');
} finally {
  globalThis.Worker.prototype.postMessage = originalPostMessage;
}
