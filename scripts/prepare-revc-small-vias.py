import argparse
import hashlib
import json
from pathlib import Path


parser=argparse.ArgumentParser()
parser.add_argument('source')
parser.add_argument('destination')
arguments=parser.parse_args()
source=Path(arguments.source).read_text()
if '(padstack viaSmall' in source:
    raise SystemExit('Small via padstack already exists')
text=source.replace('(use_via via0)','(use_via viaSmall)')
text=text.replace('(via via0\n','(via via0 viaSmall\n',1)
index=text.index('(library')+len('(library')
padstack='\n    (padstack viaSmall\n'+''.join(f'      (shape(circle {layer} 20))\n' for layer in ['TopLayer','Inner1','Inner2','BottomLayer'])+'    )\n'
text=text[:index]+padstack+text[index:]
destination=Path(arguments.destination)
destination.parent.mkdir(parents=True,exist_ok=True)
destination.write_text(text)
print(json.dumps(dict(source=arguments.source,destination=arguments.destination,diameterMil=20,drillRequirementMil=12,
                     nativeSizeRules='0.5mm minimum diameter / 0.3mm minimum drill',sha256=hashlib.sha256(text.encode()).hexdigest()),indent=2))
