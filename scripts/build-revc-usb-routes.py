import importlib.util
import json
from pathlib import Path


specification=importlib.util.spec_from_file_location('critical','scripts/build-revc-critical-routes.py')
critical=importlib.util.module_from_spec(specification)
specification.loader.exec_module(critical)
Path('design/revc-usb-routes.json').write_text(json.dumps(dict(
    unit='mm_for_waypoints_mil_for_width',
    routes=[],vias=[],
    source='USB geometry is included in revc-critical-routes.json',
    status='native_geometry_and_return_paths_pending_audit',
    coreWidthMil=5.5,coreGapMil=6,endpointLengthMismatchMaxMm=.254,
),indent=2)+'\n')
