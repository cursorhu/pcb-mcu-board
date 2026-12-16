import argparse
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

from revc_floorplan_geometry import MIL, component_drill_envelopes, pad_shape
from revc_session_cleanup import read_copper, write_session
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('session', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('pad', nargs='+')
    args = parser.parse_args()
    parts = json.loads((args.directory/'model.json').read_text())['value']['comps']
    board = json.loads(Path('design/board-geometry.json').read_text())
    half_x, half_y = board['width']/2,board['height']/2
    outline = box(-half_x,-half_y,half_x,half_y)
    holes = [Point(*center).buffer(board['mountingKeepoutDiameter']/2) for center in board['mountingHoles']]
    drills = [item['shape'] for item in component_drill_envelopes(parts)]
    source = args.session.read_text()
    copper = read_copper(source)
    radii = .3048
    layers = {'TopLayer':1,'BottomLayer':2,'Inner1':15,'Inner2':16}
    pin_map = {part['des']+'.'+pin['n']:pin for part in parts for pin in part['pins']}
    pads = [(pin['net'],pin['layer'],pad_shape(pin)) for pin in pin_map.values()]

    def to_mil(point):
        return (point[0]+half_x)/MIL,(point[1]+half_y)/MIL

    for reference in args.pad:
        pin = pin_map[reference]
        layer = next(name for name,number in layers.items() if number==pin['layer'])
        if pin['net']!='GND':
            raise SystemExit(f'{reference} is not a ground SMD pin')
        center = pin['x']*MIL,pin['y']*MIL
        via_avoid,track_avoid = [],[]
        for net,number,shape in pads:
            if net!='GND':
                via_avoid.append(shape.buffer(radii+.156))
                if number in {pin['layer'],12}:
                    track_avoid.append(shape.buffer(.156))
            elif number in {1,2}:
                via_avoid.append(shape.buffer(radii+.055))
        for wire in copper['wires']:
            if wire['net']=='GND':
                continue
            shape=LineString([(horizontal*MIL-half_x,vertical*MIL-half_y) for horizontal,vertical in wire['pts']]).buffer(wire['width']*MIL/2)
            via_avoid.append(shape.buffer(radii+.156))
            if wire['layer']==layer:
                track_avoid.append(shape.buffer(.156))
        for via in copper['vias']:
            point=Point(via['x']*MIL-half_x,via['y']*MIL-half_y)
            via_avoid.append(point.buffer(.612 if via['net']=='GND' else .766))
            if via['net']!='GND':
                track_avoid.append(point.buffer(radii+.156))
        via_avoid.extend(shape.buffer(.456) for shape in drills)
        via_avoid.extend(shape.buffer(radii) for shape in holes)
        track_avoid.extend(holes)
        via_index,track_index = STRtree(via_avoid), STRtree(track_avoid)
        options = sorted(itertools.product(range(-34,35), repeat=2),key=lambda point: point[0]**2+point[1]**2)
        for horizontal,vertical in options:
            target = center[0]+horizontal*.05,center[1]+vertical*.05
            location = Point(*target)
            if via_index.query(location,predicate='intersects').size or not outline.buffer(-.615).covers(location):
                continue
            diagonal = min(abs(horizontal),abs(vertical))*.05
            signs=math.copysign(1,horizontal),math.copysign(1,vertical)
            elbows=[(center[0]+signs[0]*diagonal,center[1]+signs[1]*diagonal),
                    (target[0]-signs[0]*diagonal,target[1]-signs[1]*diagonal)]
            for elbow in elbows:
                points=list(dict.fromkeys((center,elbow,target)))
                shape=LineString(points).buffer(.0762)
                if track_index.query(shape,predicate='intersects').size or not outline.buffer(-.3).covers(shape):
                    continue
                copper['wires'].append(dict(net='GND',layer=layer,width=6,pts=[to_mil(point) for point in points],type='protect'))
                via_x,via_y=to_mil(target)
                copper['vias'].append(dict(net='GND',padstack='via0',x=via_x,y=via_y,type='protect'))
                print(json.dumps(dict(pad=reference,viaMm=target)))
                break
            else:
                continue
            break
        else:
            raise SystemExit(f'No manufacturable local ground drop for {reference}')
    args.destination.write_text(write_session(source,copper))


if __name__=='__main__':
    main()
