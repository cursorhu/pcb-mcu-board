const args = __CLI__.args;
const tab = await eda.dmt_EditorControl.openDocument('d8438260eac7ffc6');
if (!await eda.dmt_EditorControl.waitForDocumentReady(tab,30000)) throw new Error('PCB unavailable');
const projectId = (await eda.dmt_Project.getCurrentProjectInfo())?.uuid;
if (!projectId) throw new Error('PCB project unavailable');
const components = await eda.pcb_PrimitiveComponent.getAll();
const pins = new Map();
for (const component of components) {
  for (const pin of await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(component.primitiveId)) {
    pins.set(`${component.designator}.${pin.getState_PadNumber()}`,pin);
  }
}
const requestedVias = new Map((args.vias ?? []).map(via=>[via.name,via]));
const resolved = args.routes.map(route=>({
  ...route,
  points:route.path.map(point=>{
    if (Array.isArray(point)) return point.map(coordinate=>coordinate/0.0254);
    const via = requestedVias.get(point);
    if (via) {
      if (via.net!==route.net) throw new Error(`Via/net mismatch: ${point}`);
      return [via.xMm/0.0254,via.yMm/0.0254];
    }
    const pin = pins.get(point);
    if (!pin || pin.getState_Net()!==route.net) throw new Error(`Pin/net mismatch: ${point} / ${route.net}`);
    return [pin.getState_X(),pin.getState_Y()];
  })
})).map(route=>{
  const points = [];
  for (const point of route.points) {
    const previous = points.at(-1);
    if (previous && Math.hypot(point[0]-previous[0],point[1]-previous[1])<0.1) points[points.length-1]=point;
    else points.push(point);
  }
  return {...route,points};
});
const existing = await eda.pcb_PrimitiveLine.getAll();
const made = [];
const madeVias = [];
try {
  const existingVias = await eda.pcb_PrimitiveVia.getAll();
  for (const specification of requestedVias.values()) {
    const x = specification.xMm/0.0254;
    const y = specification.yMm/0.0254;
    const existingVia = existingVias.find(via=>via.net===specification.net && Math.hypot(via.x-x,via.y-y)<0.01);
    if (existingVia) {
      if (Math.abs(existingVia.diameter-specification.diameterMil)>0.01 || Math.abs(existingVia.holeDiameter-specification.drillMil)>0.01) throw new Error(`Existing via dimension mismatch: ${specification.name}`);
      continue;
    }
    const via = await eda.pcb_PrimitiveVia.create(specification.net,x,y,specification.drillMil,specification.diameterMil,undefined,undefined,undefined,true);
    if (!via) throw new Error(`Via creation failed: ${specification.name}`);
    madeVias.push({name:specification.name,id:via.getState_PrimitiveId(),net:specification.net,x,y,diameterMil:specification.diameterMil,drillMil:specification.drillMil});
  }
  for (const route of resolved) {
    for (let index=1;index<route.points.length;index++) {
      const start = route.points[index-1];
      const end = route.points[index];
      if (Math.hypot(end[0]-start[0],end[1]-start[1])<0.01) continue;
      const duplicate = existing.some(line=>line.net===route.net && line.layer===route.layer &&
        Math.hypot(line.startX-start[0],line.startY-start[1])<0.01 &&
        Math.hypot(line.endX-end[0],line.endY-end[1])<0.01 && Math.abs(line.lineWidth-route.widthMil)<0.01);
      if (duplicate) continue;
      const line = await eda.pcb_PrimitiveLine.create(route.net,route.layer,...start,...end,route.widthMil,true);
      if (!line) throw new Error(`Route creation failed: ${route.name}`);
      made.push({name:route.name,id:line.getState_PrimitiveId(),net:route.net,layer:route.layer,start,end,widthMil:route.widthMil});
    }
  }
} catch (error) {
  if (made.length) await eda.pcb_PrimitiveLine.delete(made.map(line=>line.id));
  if (madeVias.length) await eda.pcb_PrimitiveVia.delete(madeVias.map(via=>via.id));
  throw error;
}
await eda.pcb_Document.save();
const persist = await eda.sch_SourceDocument.waitForPersistReady({projectId,timeoutMs:60000});
if (!persist.ok) throw new Error(`Persistence failed: ${JSON.stringify(persist)}`);
const actualLines = await eda.pcb_PrimitiveLine.getAll();
const actualVias = await eda.pcb_PrimitiveVia.getAll();
function covered(line) {
  const delta = [line.end[0]-line.start[0],line.end[1]-line.start[1]];
  const length = Math.hypot(...delta);
  if (length<0.15) return true;
  const axis = delta.map(coordinate=>coordinate/length);
  const intervals = [];
  for (const via of actualVias) {
    if (via.net!==line.net) continue;
    const relative=[via.x-line.start[0],via.y-line.start[1]];
    const projected=relative[0]*axis[0]+relative[1]*axis[1];
    const distance=Math.abs(relative[0]*axis[1]-relative[1]*axis[0]);
    const radius=(via.diameter-line.widthMil)/2+.15;
    if (radius<distance) continue;
    const half=Math.sqrt(radius*radius-distance*distance);
    intervals.push([projected-half,projected+half]);
  }
  for (const pin of pins.values()) {
    if (pin.getState_Net()!==line.net || ![line.layer,12].includes(pin.getState_Layer())) continue;
    const pad=pin.getState_Pad();
    if (pad[0]!=='RECT') continue;
    const angle=pin.getState_Rotation()*Math.PI/180;
    const relative=[line.start[0]-pin.getState_X(),line.start[1]-pin.getState_Y()];
    const localStart=[relative[0]*Math.cos(angle)+relative[1]*Math.sin(angle),-relative[0]*Math.sin(angle)+relative[1]*Math.cos(angle)];
    const localAxis=[axis[0]*Math.cos(angle)+axis[1]*Math.sin(angle),-axis[0]*Math.sin(angle)+axis[1]*Math.cos(angle)];
    let entry=0;
    let exit=length;
    for (let dimension=0;dimension<2;dimension++) {
      const limit=(pad[dimension+1]-line.widthMil)/2+.15;
      if (limit<0) {exit=-1;break;}
      if (Math.abs(localAxis[dimension])<1e-9) {
        if (Math.abs(localStart[dimension])>limit) exit=-1;
      } else {
        const first=(-limit-localStart[dimension])/localAxis[dimension];
        const second=(limit-localStart[dimension])/localAxis[dimension];
        entry=Math.max(entry,Math.min(first,second));
        exit=Math.min(exit,Math.max(first,second));
      }
    }
    if (exit>=entry) intervals.push([entry,exit]);
  }
  for (const actual of actualLines) {
    if (actual.net!==line.net || actual.layer!==line.layer || actual.lineWidth+0.01<line.widthMil) continue;
    const endpoints = [[actual.startX,actual.startY],[actual.endX,actual.endY]];
    if (endpoints.some(point=>Math.abs((point[0]-line.start[0])*axis[1]-(point[1]-line.start[1])*axis[0])>0.15)) continue;
    const projected = endpoints.map(point=>(point[0]-line.start[0])*axis[0]+(point[1]-line.start[1])*axis[1]).sort((first,second)=>first-second);
    intervals.push(projected);
  }
  intervals.sort((first,second)=>first[0]-second[0]);
  let frontier = 0;
  for (const interval of intervals) {
    if (interval[0]>frontier+0.15) break;
    frontier = Math.max(frontier,interval[1]);
  }
  return frontier>=length-0.15;
}
for (const line of made) {
  if (!covered(line)) throw new Error(`Created copper missing on readback: ${line.name} / ${line.id} / ${JSON.stringify(line)}`);
}
for (const via of madeVias) {
  if (!actualVias.some(actual=>actual.primitiveId===via.id)) throw new Error(`Created via missing on readback: ${via.name}`);
}
return {made,madeVias,persist,lineCount:actualLines.length,viaCount:actualVias.length};
