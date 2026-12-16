import json
import sys
from pathlib import Path

seed, model, destination, tuning = sys.argv[1:]
state=json.loads(Path(seed).read_text())
components={part['des']:part for part in json.loads(Path(model).read_text())['value']['comps']}
mil=.0254


def pin(reference,number):
    pad=next(pad for pad in components[reference]['pins'] if pad['n']==str(number))
    return pad['x']*mil,pad['y']*mil


def route(net,width,layer,points):
    for (x0,y0),(x1,y1) in zip(points,points[1:]):
        if (x0,y0)==(x1,y1):
            continue
        state['value']['lines'].append(dict(id=f'{net}-{len(state["value"]["lines"])}',net=net,width=width,layer=layer,
                                          x1=x0/mil,y1=y0/mil,x2=x1/mil,y2=y1/mil))


negative_start=(-13.70030026,8.9505409)
negative_finish=pin('U2',5)
negative_peak=9.759
negative_corner=(-13.19,negative_start[1])
negative_elbow=(negative_corner[0]+negative_peak-negative_start[1],negative_peak)
route('USB_DM',5.5,1,[negative_start,negative_corner,negative_elbow,(-12.025,negative_peak),
                     (-12.025+negative_peak-negative_finish[1],negative_finish[1]),negative_finish])
positive_start=(-13.70030026,10.8504609)
positive_finish=pin('U2',4)
peak=float(tuning)
route('USB_DP',5.5,1,[positive_start,(-13.49,positive_start[1]),(-13.49,peak),(-13.055,peak),
                     (-12.17,peak-.885),(-12.17,positive_finish[1]),positive_finish])
for number in (1,3):
    start=pin('U2',number)
    route('GND',8,1,[start,(-9.2,start[1])])
start=(-12.34902026,11.7496209)
finish=pin('U2',1)
route('GND',6,1,[start,(start[0]+start[1]-finish[1],finish[1]),finish])
for line in state['value']['lines']:
    if line['id'].startswith('U2.7-'):
        line['width']=8
Path(destination).write_text(json.dumps(state))
