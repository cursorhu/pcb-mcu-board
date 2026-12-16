import argparse
import json
from pathlib import Path

from revc_floorplan_geometry import MIL
from revc_session_cleanup import read_copper, write_session


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('session', type=Path)
    parser.add_argument('model', type=Path)
    parser.add_argument('plan', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    components = json.loads(args.model.read_text())['value']['comps']
    pins = {part['des']+'.'+pin['n']:pin for part in components for pin in part['pins']}
    geometry = json.loads(Path('design/board-geometry.json').read_text())
    source = args.session.read_text()
    copper = read_copper(source)
    plan = json.loads(args.plan.read_text())
    for kind in ['wires','vias']:
        moves = plan['moves'].get(kind, {})
        for index,net in moves.items():
            if copper[kind][int(index)]['net'] != net:
                raise ValueError(f'Stale seed {kind}: {index}, {net}')
        copper[kind] = [item for index,item in enumerate(copper[kind]) if str(index) not in moves]
    for entry in plan['drops']:
        pin = pins[entry['pin']]
        if pin['layer'] not in {1,2} or pin['net']!=entry['net']:
            raise ValueError(f'Unexpected pin: {entry}')
        offset = geometry['width']/2/MIL,geometry['height']/2/MIL
        center = pin['x']+offset[0], pin['y']+offset[1]
        points = [center]+[(horizontal/MIL+offset[0],vertical/MIL+offset[1]) for horizontal,vertical in entry['pointsMm']]
        copper['wires'].append(dict(net=pin['net'],layer='TopLayer' if pin['layer']==1 else 'BottomLayer',
                                   width=entry.get('widthMil',5.5),pts=points,type='protect'))
        if not entry.get('trackOnly'):
            horizontal,vertical = points[-1]
            copper['vias'].append(dict(net=pin['net'],padstack='via0',x=horizontal,y=vertical,type='protect'))
    args.destination.write_text(write_session(source,copper))


if __name__=='__main__':
    main()
