import argparse
import json
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

from revc_floorplan_geometry import LAYER, MIL, pad_shape
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

tool_root = Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(tool_root/'free-router'))
from free_router.critical import read_copper


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('session', type=Path)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    directory = args.directory
    model_path, seed_path = directory/'model.json', directory/'seed-state.json'
    parts = json.loads(model_path.read_text())['value']['comps']
    state = json.loads(seed_path.read_text())['value']
    state.update(lines=[],vias=[])
    geometry = json.loads(Path('design/board-geometry.json').read_text())
    horizontal,vertical = geometry['width']/2/MIL,geometry['height']/2/MIL
    layer_ids = {name:number for number,name in LAYER.items()}
    copper = read_copper(args.session.read_text())
    if not copper['wires'] or not copper['vias']:
        raise SystemExit('Empty session copper')
    objects = defaultdict(list)
    all_layers = set(LAYER)
    for part in parts:
        for pin in part['pins']:
            if not pin['net']:
                continue
            name = part['des']+'.'+pin['n']
            shape = pad_shape(pin)
            objects[pin['net']].append((name, shape, {pin['layer']} if pin['layer']!=12 else all_layers, 'pad'))
    for wire in copper['wires']:
        layer = layer_ids[wire['layer']]
        points = [(first-horizontal,second-vertical) for first,second in wire['pts']]
        for first,second in zip(points,points[1:]):
            if math.dist(first,second) < .001:
                continue
            state['lines'].append(dict(net=wire['net'],width=wire['width'],layer=layer,x1=first[0],y1=first[1],x2=second[0],y2=second[1]))
            shape = LineString([(first[0]*MIL,first[1]*MIL),(second[0]*MIL,second[1]*MIL)]).buffer(wire['width']*MIL/2)
            objects[wire['net']].append((len(state['lines'])-1,shape,{layer},'line'))
    for via in copper['vias']:
        if via['padstack']!='via0':
            raise SystemExit(f'Unqualified via {via}')
        center = via['x']-horizontal,via['y']-vertical
        state['vias'].append(dict(net=via['net'],x=center[0],y=center[1],diameter=24,drill=12))
        objects[via['net']].append((len(state['vias'])-1,Point(center[0]*MIL,center[1]*MIL).buffer(.3048),all_layers,'via'))
    missing = {}
    for net, items in objects.items():
        index = STRtree([entry[1] for entry in items])
        parents = list(range(len(items)))

        def root(index):
            while parents[index] != index:
                parents[index] = parents[parents[index]]
                index = parents[index]
            return index

        plane_joins = []
        for number, (_,shape,layers,kind) in enumerate(items):
            if net=='GND' and 15 in layers:
                plane_joins.append(number)
            for other in index.query(shape.buffer(.0025)):
                if other>number and layers & items[other][2] and shape.distance(items[other][1]) <= .0025:
                    parents[root(other)] = root(number)
        for number in plane_joins[1:]:
            parents[root(number)] = root(plane_joins[0])
        groups = defaultdict(list)
        for number,(name,_,_,kind) in enumerate(items):
            if kind=='pad':
                groups[root(number)].append(name)
        if len(groups)>1:
            missing[net] = sorted(groups.values(),key=lambda group: (-len(group),group))
    state['drc'] = dict(violations=[],failedItems=0)
    (directory/'routed-model-state.json').write_text(json.dumps(dict(plannedOnly=True,value=state)))
    (directory/'open-nets.json').write_text(json.dumps(dict(issues=[dict(kind='unrouted',nets=[net]) for net in missing],groups=missing),indent=2)+'\n')
    print(json.dumps(dict(lines=len(state['lines']),vias=len(state['vias']),unrouted=sum(len(groups)-1 for groups in missing.values()),openNets=missing),indent=2))


if __name__ == '__main__':
    main()
