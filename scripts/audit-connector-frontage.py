import hashlib
import json
from pathlib import Path


model_path = Path('output/pcb-work/work/board.json')
requirements = json.loads(Path('design/compact-requirements.json').read_text())
components = json.loads(model_path.read_text())['comps']
connectors = []
for component in components:
    reference = component['des']
    if not reference.startswith('J') or reference.startswith('JP'):
        continue
    bounds = component['bbox']
    width = (bounds['maxX'] - bounds['minX']) * .0254
    height = (bounds['maxY'] - bounds['minY']) * .0254
    connectors.append(dict(reference=reference, footprint=component['fp'],
                           boundingBoxMm=[round(width, 4), round(height, 4)],
                           longAxisMm=round(max(width, height), 4)))

perimeter = 2 * (requirements['maximumBoardWidth'] + requirements['maximumBoardHeight'])
total = sum(max(component['bbox']['maxX'] - component['bbox']['minX'],
                component['bbox']['maxY'] - component['bbox']['minY']) * .0254
            for component in components
            if component['des'].startswith('J') and not component['des'].startswith('JP'))
result = dict(
    source=str(model_path), sourceSha256=hashlib.sha256(model_path.read_bytes()).hexdigest(),
    connectors=connectors, connectorCount=len(connectors),
    totalLongAxisMm=round(total, 4), boardPerimeterMm=perimeter,
    excludes=['connector separation', 'corner allocation', 'cable envelopes', 'mounting holes'],
    scope='One nonoverlapping perimeter row, long axes parallel to board edges, using current footprint bounding boxes',
    singlePerimeterRowBudgetPassed=total <= perimeter,
    compactPlacementVerified=False, compactRoutingVerified=False,
    nextEvaluation=['2.54mm shared GPIO and peripheral headers', 'connector allocation across both board faces'],
)
Path('reports/compact-connector-frontage.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(connectorCount=len(connectors), totalLongAxisMm=round(total, 4),
                      perimeterMm=perimeter, singlePerimeterRowBudgetPassed=total <= perimeter)))
