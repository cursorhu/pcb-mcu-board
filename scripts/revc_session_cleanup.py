import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

tool_root = Path(os.environ.get('EDA_TOOL_ROOT','/home/iauser/Documents/kane/pcb-fpga-motherboard/.tools'))
sys.path.insert(0,str(tool_root/'free-router'))
from free_router.critical import _pcb, _splice, _tree, read_copper


def write_session(source, copper):
    network = _pcb(_tree(source)).kids('routes')[0].kids('network_out')[0]
    by_net = defaultdict(list)
    for item in copper['wires']:
        points = ' '.join(f'{round(horizontal*1000)} {round(vertical*1000)}' for horizontal,vertical in item['pts'])
        locked = ' (type protect)' if item.get('type') in {'protect','fix'} else ''
        by_net[item['net']].append(f'(wire (path {item["layer"]} {round(item["width"]*1000)} {points}){locked})')
    for item in copper['vias']:
        locked = ' (type protect)' if item.get('type') in {'protect','fix'} else ''
        by_net[item['net']].append(f'(via via0 {round(item["x"]*1000)} {round(item["y"]*1000)}{locked})')
    values = [f'(net {json.dumps(net)}\n'+ '\n'.join(items)+'\n)' for net,items in by_net.items()]
    return _splice(source, [(network.s,network.e,'(network_out\n'+'\n'.join(values)+'\n)')])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('session', type=Path)
    parser.add_argument('geometry', type=Path)
    parser.add_argument('vias', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--template', type=Path, default=Path('output/revc-58x46/native.ses'))
    args = parser.parse_args()
    copper = read_copper(args.session.read_text())
    removed = {'wire': set(), 'via': set()}
    essential = {'USB_DP','USB_DM','HSE_SRC','HSE_CLK','BUCK_SW','VDDA_3V3','VREF_3V3'}

    def remove(kind, number):
        item = copper[kind+'s'][number]
        if item['net'] in essential:
            raise SystemExit(f'Critical path requires explicit repair: {item["net"]}')
        removed[kind].add(number)

    def burden(candidate):
        kind,number = candidate
        item = copper[kind+'s'][number]
        return (item['net'] in essential, item['net'] in {'+3V3','+5V_SYS','GND'}, item.get('type') in {'protect','fix'}, kind=='via')

    for finding in json.loads(args.vias.read_text())['issues']:
        remove('via',finding['via'])
    for finding in json.loads(args.geometry.read_text())['issues']:
        check = finding['check']
        if check=='foreign_copper_clearance':
            pair = [(finding[f'{position}Kind'],finding[position]) for position in ['first','second'] if finding[f'{position}Kind']!='pad']
            if not any(number in removed[kind] for kind,number in pair):
                remove(*min(pair,key=burden))
        elif check=='via_drill_spacing':
            pair = [('via',finding[position]) for position in ['first','second']]
            if not any(number in removed[kind] for kind,number in pair):
                remove(*min(pair,key=burden))
        elif check in {'copper_to_board_edge','copper_to_mechanical_hole'}:
            remove(finding['kind'],finding['identity'])
        elif check=='track_width':
            number = finding['wire']
            copper['wires'][number]['width'] = finding['requiredMm']/.0254
        else:
            raise SystemExit(f'Unsupported issue: {finding}')
    dropped = {copper[kind+'s'][number]['net'] for kind,indices in removed.items() for number in indices}
    for kind,indices in removed.items():
        copper[kind+'s'] = [item for number,item in enumerate(copper[kind+'s']) if number not in indices]
    args.destination.write_text(write_session(args.template.read_text(),copper))
    print(json.dumps(dict(removals={kind:len(items) for kind,items in removed.items()},droppedNets=sorted(dropped))))


if __name__=='__main__':
    main()
