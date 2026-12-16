import argparse
import json
from collections import defaultdict
from pathlib import Path

from revc_floorplan_geometry import LAYER, MIL, component_drill_envelopes, pad_shape
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('--lock-seed', action='store_true')
    parser.add_argument('--route-nets', type=Path)
    args = parser.parse_args()
    directory = args.directory
    model = json.loads((directory/'model.json').read_text())['value']['comps']
    seed = json.loads((directory/'seed-state.json').read_text())['value']
    board = json.loads(Path('design/board-geometry.json').read_text())
    allow = set(json.loads(Path('design/revc-inner2-routing-allowlist.json').read_text())['approvedNets'])
    circuit = json.loads(Path('design/revc-module-floorplan.json').read_text())
    critical = set(circuit['criticalNets']) - {'CAN_H','CAN_L','LIN_BUS','VBUS_USB','+5V_SYS'}
    width, height, bevel = board['width'], board['height'], board['chamfer']
    origin = (width/2,height/2)
    width_rules = seed['rules']['config']['Physics']['Track']
    widths = {item['name']: max(5.5, *(layer['minValue']/MIL for layer in width_rules[item['Track']]['form']['data'].values()))
              for item in seed['netRules'] if item['type']=='net' and item.get('Track') not in [None,'default']}
    layers = ['TopLayer','Inner1','Inner2','BottomLayer']
    padstacks, images, placement, guards = [], [], [], []
    nets = defaultdict(list)
    net_to_pad = defaultdict(list)
    quote = json.dumps

    def points(sequence, offset=(0,0)):
        return ' '.join(f'{(horizontal+offset[0])/MIL:.4f} {(vertical+offset[1])/MIL:.4f}' for horizontal,vertical in sequence)

    for part in model:
        reference = part['des']
        location = part['x']*MIL,part['y']*MIL
        placement.append(f'(component {reference} (place {reference} {points([location],origin)} front 0))')
        pins = []
        for number,pin in enumerate(part['pins']):
            identifier = f'{reference}_{number}'
            nets[pin['net']].append(f'{reference}-{number}')
            center = pin['x']*MIL,pin['y']*MIL
            pads = layers if pin['layer']==12 else [LAYER[pin['layer']]]
            shape = pad_shape(pin)
            copper = []
            for layer in pads:
                copper.append(f'(shape (polygon {layer} 0 {points(shape.exterior.coords,(-center[0],-center[1]))}))')
            padstacks.append(f'(padstack {identifier} {" ".join(copper)} (attach off))')
            pins.append(f'(pin {identifier} {number} {points([center],(-location[0],-location[1]))})')
            if pin['net']:
                net_to_pad[pin['net']].append((shape,set(pads)))
            if pin['layer'] in [1,2]:
                guard = shape.buffer(-.095,join_style=2)
                if not guard.is_empty:
                    guards.append(f'(via_keepout VIA_{identifier} (polygon signal 0 {points(guard.exterior.coords,origin)}))')
        images.append(f'(image {reference} {" ".join(pins)})')
    padstacks.append('(padstack via0 ' + ' '.join(f'(shape (circle {layer} 24))' for layer in layers) + ' (attach off))')
    boundaries = [(bevel,0),(width-bevel,0),(width,bevel),(width,height-bevel),(width-bevel,height),(bevel,height),(0,height-bevel),(0,bevel),(bevel,0)]
    structure = [*(f'(layer {layer} (type {"power" if layer == "Inner1" else "signal"}))' for layer in layers),
                 f'(boundary (path pcb 0 {points(boundaries)}))',
                 '(via via0)', '(rule (width 5.5) (clearance 6.01) (clearance 6.01 (type smd_smd)))']
    plane = [(x + (.42 if x<width/2 else -.42),y + (.42 if y<height/2 else -.42)) for x,y in boundaries]
    structure.append(f'(plane GND (polygon Inner1 0 {points(plane)}))')
    for number,(horizontal,vertical) in enumerate(board['mountingHoles']):
        structure.append(f'(keepout MOUNT_{number} (circle signal {board["mountingKeepoutDiameter"]/MIL:.3f} {points([(horizontal,vertical)],origin)}))')
    for number,drill in enumerate(component_drill_envelopes(model)):
        center = drill['shape'].centroid
        radius = center.distance(drill['shape'].boundary)
        structure.append(f'(via_keepout DRILL_{number} (circle signal {2*radius/MIL:.3f} {points([center.coords[0]],origin)}))')
    for name,limits in [('S',(0,0,width,.152)),('N',(0,height-.152,width,height)),('W',(0,0,.152,height)),('E',(width-.152,0,width,height))]:
        structure.append(f'(keepout EDGE_{name} (rect signal {points([limits[:2],limits[2:]])}))')
    structure.extend(guards)
    netlist = [f'(net {quote(name)} (pins {" ".join(pins)}))' for name,pins in nets.items() if name]
    classes = []
    route_nets = set(json.loads(args.route_nets.read_text())) if args.route_nets else None
    for net in sorted(nets.keys()-{''}):
        allowed = 'TopLayer Inner2 BottomLayer' if net in allow else 'TopLayer BottomLayer'
        minimum = widths.get(net, 6)
        if net in {'+3V3','+5V_SYS','+5V_DUT','VBUS_USB','LIN_12V_IN','LIN_VSUP'}:
            minimum = max(8,minimum)
        class_name = net if route_nets is None or net in route_nets else f'KEEP_{net}'
        classes.append(f'(class {quote(class_name)} {quote(net)} (circuit (use_via via0) (use_layer {allowed})) (rule (width {minimum:.4f}) (clearance 6.01)))')
    copper = defaultdict(list)
    for line in seed['lines']:
        layer = LAYER[line['layer']]
        if layer == 'Inner1':
            continue
        centerline = LineString([(line[first]*MIL,line[second]*MIL) for first,second in [('x1','y1'),('x2','y2')]])
        copper[line['net']].append((line,centerline.buffer(line['width']*MIL/2),{layer},centerline))
    for via in seed['vias']:
        center = Point(via['x']*MIL,via['y']*MIL)
        copper[via['net']].append((via,center.buffer(.3048),set(layers),center))
    wiring = []
    for net, group in copper.items():
        shapes = [entry[1] for entry in group]
        index = STRtree(shapes)
        adjacency = {number:set() for number in range(len(group))}
        anchored = set()
        for number,(item,shape,active,center) in enumerate(group):
            if any(active & other and shape.distance(pad) < .002 for pad,other in net_to_pad[net]) or (net=='GND' and center.geom_type=='Point'):
                anchored.add(number)
            for other in index.query(shape.buffer(.002)):
                if number!=other and active & group[other][2] and shape.distance(shapes[other]) < .002:
                    adjacency[number].add(int(other))
        retained = set(anchored)
        need = list(anchored)
        while need:
            number = need.pop()
            neighbor = adjacency[number]-retained
            retained.update(neighbor)
            need.extend(neighbor)
        for number in sorted(retained):
            item,shape,active,center = group[number]
            lock = 'protect' if args.lock_seed or net in critical else 'normal'
            if center.geom_type=='Point':
                wiring.append(f'(via via0 {points([center.coords[0]],origin)} (net {quote(net)}) (type {lock}))')
            else:
                wiring.append(f'(wire (path {next(iter(active))} {item["width"]:.4f} {points(center.coords,origin)}) (net {quote(net)}) (type {lock}))')
    blocks = [f'({name}\n'+ '\n'.join(items)+'\n)' for name,items in [('structure',structure),('placement',placement),('library',images+padstacks),('network',netlist+classes),('wiring',wiring)]]
    output = '(pcb "MCU Peripheral Board RevA" (parser (string_quote ") (space_in_quoted_tokens on) (host_cad "EasyEDA Pro")) (resolution mil 1000) (unit mil)\n' + '\n'.join(blocks)+'\n)\n'
    (directory/'route.dsn').write_text(output)
    print(json.dumps(dict(components=len(model), pads=len(padstacks)-1, nets=len(netlist), copper=len(wiring))))


if __name__ == '__main__':
    main()
