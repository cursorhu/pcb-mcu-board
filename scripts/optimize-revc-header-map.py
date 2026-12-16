import json
import math
import sys
from pathlib import Path

sys.path.insert(0,str(Path('output/tools/python-deps').resolve()))
from shapely.geometry import LineString


parts={part['des']:part for part in json.loads(Path('reports/revc-board-model.json').read_text())['value']['comps']}
sources={pin['net']:pin for pin in parts['U1']['pins'] if pin['net'].startswith('GPIO_')}
targets=[dict(header=reference,pin=pin) for reference in ['J11','J12'] for pin in parts[reference]['pins'] if pin['net'].startswith('GPIO_')]
sources=dict(sorted(sources.items()))
names=list(sources)
costs=[[math.dist((source['x']*.0254,source['y']*.0254),(target['pin']['x']*.0254,target['pin']['y']*.0254))**2 for target in targets] for source in sources.values()]
count=len(names)
potentials_row=[0.0]*(count+1)
potentials_column=[0.0]*(count+1)
matched=[0]*(count+1)
previous=[0]*(count+1)
for row in range(1,count+1):
    matched[0]=row
    column=0
    distance=[math.inf]*(count+1)
    used=[False]*(count+1)
    while True:
        used[column]=True
        active=matched[column]
        delta=math.inf
        following=0
        for candidate in range(1,count+1):
            if used[candidate]:
                continue
            cost=costs[active-1][candidate-1]-potentials_row[active]-potentials_column[candidate]
            if cost<distance[candidate]:
                distance[candidate]=cost
                previous[candidate]=column
            if distance[candidate]<delta:
                delta=distance[candidate]
                following=candidate
        for candidate in range(count+1):
            if used[candidate]:
                potentials_row[matched[candidate]]+=delta
                potentials_column[candidate]-=delta
            else:
                distance[candidate]-=delta
        column=following
        if matched[column]==0:
            break
    while column:
        following=previous[column]
        matched[column]=matched[following]
        column=following
mapping=[dict(header=target['header'],pin=target['pin']['n'],net=names[matched[index+1]-1]) for index,target in enumerate(targets)]


def metrics(candidate):
    geometries=[]
    for assignment,target in zip(candidate,targets):
        source=sources[assignment['net']]
        geometries.append(LineString([(source['x']*.0254,source['y']*.0254),(target['pin']['x']*.0254,target['pin']['y']*.0254)]))
    return dict(totalAirwireMm=round(sum(geometry.length for geometry in geometries),3),
                longestAirwireMm=round(max(geometry.length for geometry in geometries),3),
                straightAirwireCrossings=sum(first.crosses(second) for index,first in enumerate(geometries) for second in geometries[:index]))


before=[dict(header=target['header'],pin=target['pin']['n'],net=target['pin']['net']) for target in targets]
report=dict(objective='Minimum sum of squared MCU-to-header distances with all GPIO slots and fixed power/debug pins preserved',
            scope='Unrouted geometric assignment; actual routability, labels, schematic parity and bank readability require verification',
            before=metrics(before),after=metrics(mapping),gpioCount=count,mapping=mapping)
Path('design/revc-header-optimized.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({key:report[key] for key in ['before','after','gpioCount']},indent=2))
