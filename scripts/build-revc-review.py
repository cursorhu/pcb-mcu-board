import argparse
import hashlib
import json
from pathlib import Path


parser=argparse.ArgumentParser()
parser.add_argument('--state',default='reports/revc-critical-state.json')
arguments=parser.parse_args()
state_path=Path(arguments.state)
model_path=Path('reports/revc-board-model.json')
geometry_path=Path('design/board-geometry.json')
data=dict(state=json.loads(state_path.read_text())['value'],model=json.loads(model_path.read_text())['value']['comps'],
          geometry=json.loads(geometry_path.read_text()),
          hashes={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in [state_path,model_path,geometry_path]})
template='''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><title>RevC 布局与走线审查</title>
<style>body{font:15px system-ui;margin:24px;color:#172033;background:#f1f5f9}button,select{padding:7px;margin:4px}svg{width:100%;height:78vh;background:#ecfdf5;border:1px solid #94a3b8}pre{white-space:pre-wrap;font-size:12px}label{margin:8px}.status{background:#ffedd5;padding:12px}text{font-family:monospace}</style>
<h1>RevC 50×40mm 布局与走线审查</h1><p class="status">人工视觉复核待完成；制造放行待完成。本视图展示原生焊盘、走线和过孔，铺铜填充请在EasyEDA与Gerber预览中核对。</p>
<select id="face"><option value="1">顶面</option><option value="15">Inner1 接地层</option><option value="16">Inner2</option><option value="2">底面（板坐标）</option></select>
<label><input id="names" type="checkbox" checked>位号</label><label><input id="routes" type="checkbox" checked>走线</label>
<label><input id="vias" type="checkbox" checked>过孔</label><label><input id="mirror" type="checkbox">镜像底面</label>
<button id="reset">复位视图</button><span>滚轮缩放；拖动平移；悬停查看引脚和网络。</span>
<svg id="board" viewBox="-26 -21 52 42"></svg><p id="counts"></p><details><summary>输入文件散列</summary><pre id="hashes"></pre></details>
<script id="data" type="application/json">__DATA__</script>
<script>
const data=JSON.parse(document.getElementById('data').textContent),svg=document.getElementById('board'),mm=.0254;
const controls=Object.fromEntries(['face','names','routes','vias','mirror'].map(name=>[name,document.getElementById(name)]));
function item(name,attributes,title){const element=document.createElementNS('http://www.w3.org/2000/svg',name);for(const [key,value] of Object.entries(attributes))element.setAttribute(key,value);if(title){const tip=document.createElementNS(element.namespaceURI,'title');tip.textContent=title;element.append(tip);}return element;}
function draw(){svg.replaceChildren();const layer=Number(controls.face.value),group=item('g',{transform:layer===2&&controls.mirror.checked?'scale(-1,1)':''});svg.append(group);group.append(item('rect',{x:-25,y:-20,width:50,height:40,rx:.5,fill:'#ecfdf5',stroke:'#334155','stroke-width':.08}));
if(controls.routes.checked)for(const track of data.state.lines){if(track.layer!==layer)continue;group.append(item('line',{x1:track.x1*mm,y1:-track.y1*mm,x2:track.x2*mm,y2:-track.y2*mm,stroke:track.net.includes('USB')?'#8b5cf6':track.net.includes('CAN')||track.net.includes('LIN')?'#f97316':track.net==='GND'?'#059669':track.net.includes('3V3')||track.net.includes('5V')?'#dc2626':layer===1?'#b45309':'#2563eb','stroke-width':track.width*mm,'stroke-linecap':'round'},track.net));}
for(const component of data.model){for(const pin of component.pins){if(pin.layer!==layer&&pin.layer!==12)continue;const label=component.des+'.'+pin.n+' '+pin.net;let pad;if(pin.pad[0]==='POLYGON'){const coordinates=pin.pad[1].filter(value=>typeof value==='number');let points=[];for(let index=0;index<coordinates.length;index+=2)points.push((coordinates[index]*mm)+','+(-coordinates[index+1]*mm));pad=item('polygon',{points:points.join(' '),fill:'#d4a420'},label);}else{pad=item('rect',{x:-pin.pad[1]*mm/2,y:-pin.pad[2]*mm/2,width:pin.pad[1]*mm,height:pin.pad[2]*mm,rx:pin.pad[0]==='RECT'?0:Math.min(pin.pad[1],pin.pad[2])*mm/2,fill:'#d4a420',transform:`translate(${pin.x*mm},${-pin.y*mm}) rotate(${-pin.rotation})`},label);}group.append(pad);}
if(component.layer===layer&&controls.names.checked){const label=item('text',{x:component.x*mm,y:-component.y*mm,'font-size':.6,'text-anchor':'middle',fill:'#0f172a'},component.des);label.textContent=component.des;group.append(label);}}
if(controls.vias.checked)for(const via of data.state.vias){group.append(item('circle',{cx:via.x*mm,cy:-via.y*mm,r:via.diameter*mm/2,fill:'#8da286'},via.net));group.append(item('circle',{cx:via.x*mm,cy:-via.y*mm,r:via.drill*mm/2,fill:'#ecfdf5'}));}
for(const [horizontal,vertical] of [[-22,17],[22,17],[-22,-17],[22,-17]])group.append(item('circle',{cx:horizontal,cy:-vertical,r:1.1,fill:'#f1f5f9',stroke:'#64748b','stroke-width':.08}));}
Object.values(controls).forEach(control=>control.addEventListener('change',draw));let view=[-26,-21,52,42];function update(){svg.setAttribute('viewBox',view.join(' '));}document.getElementById('reset').onclick=()=>{view=[-26,-21,52,42];update();};svg.addEventListener('wheel',event=>{event.preventDefault();const factor=event.deltaY>0?1.12:1/1.12;const bounds=svg.getBoundingClientRect(),horizontal=(event.clientX-bounds.left)/bounds.width,vertical=(event.clientY-bounds.top)/bounds.height;view=[view[0]+view[2]*horizontal*(1-factor),view[1]+view[3]*vertical*(1-factor),view[2]*factor,view[3]*factor];update();},{passive:false});let drag;svg.onpointerdown=event=>{drag=[event.clientX,event.clientY,...view];svg.setPointerCapture(event.pointerId);};svg.onpointerup=()=>drag=null;svg.onpointermove=event=>{if(!drag)return;const bounds=svg.getBoundingClientRect();view[0]=drag[2]-(event.clientX-drag[0])*view[2]/bounds.width;view[1]=drag[3]-(event.clientY-drag[1])*view[3]/bounds.height;update();};
document.getElementById('hashes').textContent=JSON.stringify(data.hashes,null,2);document.getElementById('counts').textContent=`${data.model.length}器件，${data.state.lines.length}段走线，${data.state.vias.length}过孔；原生DRC记录${data.state.drc.violations.length}项。`;draw();
</script></html>'''
destination=Path('output/review/revc-routing-review.html')
template=template.replace('RevC 50×40mm',f'RevC {data["geometry"]["width"]}×{data["geometry"]["height"]}mm')
template=template.replace('x:-25,y:-20,width:50,height:40',
                          'x:-data.geometry.width/2,y:-data.geometry.height/2,width:data.geometry.width,height:data.geometry.height')
template=template.replace('[[-22,17],[22,17],[-22,-17],[22,-17]]','data.geometry.mountingHoles')
template=template.replace('r:1.1,fill:', 'r:data.geometry.mountingHoleDiameter/2,fill:')
destination.write_text(template.replace('__DATA__',json.dumps(data,separators=(',',':')).replace('<','\\u003c')))
print(json.dumps(dict(path=str(destination),bytes=destination.stat().st_size)))
