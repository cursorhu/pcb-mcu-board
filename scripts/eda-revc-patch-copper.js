const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
await eda.dmt_EditorControl.activateDocument(tab);
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const lineApi = eda.pcb_PrimitiveLine;
const viaApi = eda.pcb_PrimitiveVia;
const remaps = [[lineApi,args.removeLines ?? [],['net','layer','startX','startY','endX','endY','lineWidth']],
  [viaApi,args.removeVias ?? [],['net','x','y','diameter','holeDiameter']]];
for (const [api, rows, keys] of remaps) {
  for (const [id,...expected] of rows) {
    const primitive = await api.get(id);
    if (!primitive || keys.some((key,index) => primitive[key] !== expected[index])) throw new Error(`Stale copper: ${id}`);
  }
}
for (const [api, rows] of remaps) {
  if (rows.length && !await api.delete(rows.map(([id]) => id))) throw new Error('Cannot remove obsolete copper');
}
for (const {net,layer,x1,y1,x2,y2,width} of args.lines ?? []) {
  if (![1,2,16].includes(layer) || !await lineApi.create(net,layer,x1,y1,x2,y2,width,true)) throw new Error(`Cannot route ${net}`);
}
for (const {net,x,y,drill,diameter} of args.vias ?? []) {
  if (!await viaApi.create(net,x,y,drill,diameter,0,null,null,true)) throw new Error(`Cannot stitch ${net}`);
}
for (const {id,before,net} of args.viaNets ?? []) {
  const via = await viaApi.get(id);
  if (!via || via.net !== before || !await viaApi.modify(id,{net})) throw new Error(`Cannot restore via net: ${id}`);
}
await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
await eda.pcb_Document.startCalculatingRatline();
const drc = await eda.pcb_Drc.checkDetailed({includeGroups:true});
const ratlines = await eda.pcb_Document.getRatlines({limit:200});
await eda.pcb_Document.save();
return {drc,ratlines};
