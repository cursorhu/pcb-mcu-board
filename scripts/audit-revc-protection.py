import argparse
import hashlib
import json
from pathlib import Path


parser = argparse.ArgumentParser(description='Audit RevC power protection against the native PCB pin map')
parser.add_argument('model', type=Path)
parser.add_argument('report', type=Path)
parser.add_argument('--board', type=Path, default=Path('output/easyeda-pro/mcu-peripheral-test-board/pcb/MCU Peripheral Board RevA.epcb2'))
args = parser.parse_args()
config_path = Path('design/revc-power-protection.json')
config = json.loads(config_path.read_text())
native = json.loads(args.model.read_text())
if not native.get('ok'):
    raise SystemExit('Native board model unavailable')
pins = {f'{part["des"]}.{pin["n"]}': pin['net'] for part in native['value']['comps'] for pin in part['pins']}
ports = config['ports']
if config['requirements']['additionalActiveInputProtectionRequired']:
    raise SystemExit('Active protection needs a separate topology audit')
checks = {
    'usbVbusToBridgeAndLoadSwitch': all(pins.get(pin) == 'VBUS_USB' for pin in ['J3.A4B9', 'J3.B4A9', 'U2.7', 'U5.1']),
    'usbIndependentCcPullDowns': all(pins.get(pin) == net for pin, net in {
        'J3.A5': 'USB_CC1', 'R9.1': 'USB_CC1', 'R9.2': 'GND', 'J3.B5': 'USB_CC2', 'R10.1': 'USB_CC2', 'R10.2': 'GND',
    }.items()),
    'usbMainCurrentLimitPresent': pins.get('U5.5') == pins.get('R17.1') == 'SYS_ILIM',
    'dutIndependentCurrentLimitPresent': pins.get('U7.5') == pins.get('R20.1') == 'DUT_ILIM',
    'linReverseBlockingDiodeTopology': pins.get('D3.2') == pins.get(ports['LIN']['inputPin']) == 'LIN_12V_IN'
        and pins.get('D3.1') == pins.get(ports['LIN']['protectedOutputPin']) == 'LIN_VSUP',
    'linSupplyTransientClampOnProtectedSide': pins.get('D4.1') == pins[ports['LIN']['protectedOutputPin']] and pins.get('D4.2') == 'GND',
    'externallyFacingBusEsdPartsPresent': all(pins.get(pin) == 'GND' for pin in ['U3.2', 'D2.3', 'D5.2']),
}
result = dict(revision=config['revision'], checks=checks, qualification=config['qualification'],
              protectionQualificationPassed=all(checks.values()), scope='PCB pin-map topology only; not verified by bench testing',
              sourceHashes={str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in (args.model, config_path, args.board)})
args.report.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
raise SystemExit(not result['protectionQualificationPassed'])
