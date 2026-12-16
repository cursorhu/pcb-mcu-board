import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('--require-release', action='store_true')
args = parser.parse_args()


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


pcb_report = load('reports/pcb-programmatic-audit.json')
board_specification=load('design/board-design.json')
active_revision=board_specification['revision']
g431_design=any(part['ref']=='U1' and part.get('lcsc')=='C529359'
               for page in board_specification['pages'] for part in page['components'])
manufacturing = load('reports/manufacturing-programmatic-audit.json')
erc = load('reports/schematic-erc-raw.json')
footprints = load('reports/footprint-qualification-inventory.json')
compatibility = load('reports/pcb-source-compat-validation.json')
strict = load('reports/pcb-source-validation.json')
export = load('reports/manufacturing-export.json')
export_details = [json.loads(item['text']) for item in export.get('content', []) if item.get('type') == 'text']
if export.get('transport') == 'native_cli' and export.get('ok'):
    export_details = [export]
project = Path('output/easyeda-pro/mcu-peripheral-test-board')
board = project / 'pcb/MCU Peripheral Board RevA.epcb2'
input_mismatches = [path for path, digest in pcb_report['inputs'].items() if sha(path) != digest]
checkpoint = load('reports/native-checkpoint.json')
input_mismatches.extend(path for path, digest in checkpoint['files'].items() if sha(path) != digest)
if sha(board) != manufacturing['nativeBoardSha256']:
    input_mismatches.append(str(board))
if sha('output/review/native-netlist.json') != manufacturing['netlistSha256']:
    input_mismatches.append('output/review/native-netlist.json')
for filename, details in manufacturing['files'].items():
    path = Path('output/manufacturing-review') / filename
    if sha(path) != details['sha256']:
        input_mismatches.append(str(path))
checks = {
    'manufacturing_revision_matches_current_design': manufacturing.get('revision')==active_revision,
    'current_native_pad_centers_in_board': load('reports/board-edge-pad-audit.json')['passed'] and load('reports/board-edge-pad-audit.json').get('sourceSha256') == sha('reports/pcb-pad-audit.json'),
    'saved_native_erc': erc['ok'] and erc['value']['passed'] and not erc['value']['violations'],
    'exact_netlist_audit': load('reports/netlist-audit.json')['passed'],
    'saved_native_drc_and_pcb_geometry': pcb_report['programmaticChecksPassed'],
    'embedded_footprint_parity': load('reports/embedded-footprint-audit.json')['passed'],
    'three_core_perimeter_land_patterns': len(footprints['coreLandPatternChecks']) == 3 and all(item['passed'] for item in footprints['coreLandPatternChecks']),
    'gerber_stencil_regression': load('reports/u2-manufacturing-guard.json')['passed'],
    'manufacturing_parity': manufacturing['programmaticChecksPassed'],
    'native_manufacturing_export_completed': not export.get('isError', False) and len(export_details) == 1 and not export_details[0].get('errors') and len(export_details[0].get('files', [])) == 4,
    'electrical_limit_calculations': load('reports/electrical-limits.json')['calculated_checks_passed'],
    'archived_evidence_hashes': load('docs/evidence/manifest.json')['recordedHashesPassed'],
    'native_source_compatibility': compatibility['ok'] and compatibility['value']['ok'],
    'native_and_manufacturing_hash_bindings': not input_mismatches
}
if active_revision=='RevC':
    current_paths={
        'layout':'reports/revc-layout-audit.json',
        'routing':'reports/revc-routing-audit.json',
        'usb':'reports/revc-usb-audit.json',
        'quality':'reports/revc-routing-quality.json'
    }
    if g431_design:
        current_paths.update({
            'layout':'reports/g431-current-layout-audit.json',
            'routing':'reports/g431-current-routing-audit.json',
            'usb':'reports/g431-current-usb-audit.json',
            'quality':'reports/g431-current-routing-quality.json',
            'geometry':'reports/g431-current-geometry-audit.json',
            'drills':'reports/g431-current-via-audit.json',
            'qualification':'reports/g431-current-native-qualification.json',
            'perimeter':'reports/g431-current-perimeter-audit.json',
            'rotation':'reports/g431-rotation-comparison.json'
        })
    current_reports={name:load(path) for name,path in current_paths.items()}
    current_mismatches=[]
    for name,report in current_reports.items():
        for path,digest in report.get('sourceHashes',{}).items():
            if not Path(path).exists() or sha(path)!=digest:
                current_mismatches.append(dict(report=name,path=path))
    process=load('design/fabrication-rules.json')
    checks.update({
        'revc_current_layout':current_reports['layout']['passed'],
        'revc_current_native_routing':current_reports['routing']['programmaticChecksPassed'],
        'revc_current_usb_geometry':current_reports['usb']['passed'],
        'revc_routing_quality_geometry':current_reports['quality']['geometricBlockersAbsent'],
        'revc_report_hash_bindings':not current_mismatches,
        'revc_standard_fabrication_only':all(process.get(key) is False for key in ['viaInPadAllowed','resinFillingAllowed','copperCappingAllowed','blindBuriedViasAllowed','microviasAllowed']),
        'revc_ordinary_via_pad_clearance':all(current_reports['routing']['checks'].get(name,{}).get('passed',False) for name in ['no_via_holes_near_smd_pads','via_copper_clear_of_smd_pads','standard_through_via_dimensions']),
        'revc_usb_coupling_and_impedance':current_reports['usb']['couplingVerified'] and current_reports['usb']['manufacturerImpedanceConfirmed']
    })
    if g431_design:
        protection_path = Path('reports/revc-power-protection-audit.json')
        protection = load(protection_path) if protection_path.is_file() else {}
        required_protection_sources = {'design/revc-power-protection.json', str(board)}
        source_hashes = protection.get('sourceHashes', {})
        checks['revc_power_and_esd_protection'] = (
            protection.get('protectionQualificationPassed') is True and
            required_protection_sources <= source_hashes.keys() and
            all(Path(path).is_file() and sha(path) == digest for path, digest in source_hashes.items()))
        checks['g431_current_perimeter_alignment']=current_reports['perimeter']['passed']
        checks['g431_current_copper_and_drill_geometry']=all(current_reports[name]['passed'] for name in ('geometry', 'drills'))
        qualification = current_reports['qualification']
        checks['g431_current_native_connectivity_closed']=qualification['passed'] and not qualification['afterRatlines']
candidate_files = [*sorted(project.rglob('*.eprj3')), *sorted(project.rglob('*.esch2')), *sorted(project.rglob('*.epcb2')),
                   Path('output/review/native-netlist.json')]
candidate = {'revision':active_revision,'nativeFiles': {str(path): sha(path) for path in candidate_files},
             'manufacturingFiles': {name: details['sha256'] for name, details in sorted(manufacturing['files'].items())} if manufacturing.get('revision')==active_revision else {}}
candidate_digest = hashlib.sha256(json.dumps(candidate, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
Path('output/review/candidate-manifest.json').write_text(json.dumps({'candidateSha256': candidate_digest, **candidate}, indent=2) + '\n')
signoff = load('docs/reviews/release-signoff.json')
required = ['human_visual_review', 'manufacturer_stackup_impedance', 'complete_footprint_assembly_review',
            'stencil_process', 'native_source_format_compatibility', 'factory_cam_dfm',
            'purchasing_assembly_configuration', 'electrical_design_review']
if active_revision=='RevC':
    required.append('routing_quality_review')
gates = {}
for name in required:
    gate = signoff.get('gates', {}).get(name, {})
    evidence = gate.get('evidence', [])
    complete = (gate.get('status') == 'complete' and bool(gate.get('reviewer')) and bool(gate.get('date'))
                and bool(evidence) and all(isinstance(path, str) and Path(path).is_file() for path in evidence)
                and signoff.get('candidateSha256') == candidate_digest)
    gates[name] = {'complete': complete, 'record': gate}
released = all(checks.values()) and all(gate['complete'] for gate in gates.values()) and signoff.get('status') == 'complete'
report_paths = [Path('reports') / name for name in ['pcb-programmatic-audit.json', 'manufacturing-programmatic-audit.json',
                'schematic-erc-raw.json', 'netlist-audit.json', 'embedded-footprint-audit.json',
                'footprint-qualification-inventory.json', 'u2-manufacturing-guard.json', 'electrical-limits.json',
                'pcb-source-validation.json', 'pcb-source-compat-validation.json', 'native-checkpoint.json']]
result = {'date': datetime.now().astimezone().date().isoformat(), 'revision':active_revision, 'programmaticChecksPassed': all(checks.values()), 'fabricationReleased': released,
          'fabricationRelease': 'released' if released else 'pending', 'candidateSha256': candidate_digest,
          'programmaticChecks': checks, 'inputMismatches': input_mismatches, 'mandatoryGates': gates,
          'strictSourceValidation': strict['value']['summary'],
          'reportHashes': {str(path): sha(path) for path in report_paths},
          'verificationScope': 'Saved native checks and current offline audits; human/manufacturer evidence remains mandatory'}
Path('reports/release-status.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({key: result[key] for key in ['programmaticChecksPassed', 'fabricationReleased', 'candidateSha256', 'inputMismatches']}, indent=2))
print('Open mandatory gates: ' + ', '.join(name for name, gate in gates.items() if not gate['complete']))
raise SystemExit(not all(checks.values()) or (args.require_release and not released))
