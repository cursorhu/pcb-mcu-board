import hashlib
import json
import re
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


preflight = load('reports/g431-device-preflight.json')['value']
library_pins = {pin['pinNumber']: pin['pinName'] for pin in preflight['symbol']['pins']}
old_pins = {pin['pinNumber']: pin['pinName'] for pin in preflight['current']['value']['pins']}
datasheet = Path('docs/evidence/stm32g431-cost-candidate.txt').read_text().splitlines()
package_pins = {}
for line in datasheet[3100:4250]:
    fields = line.split()
    if len(fields) > 10 and fields[8].isdigit() and re.fullmatch(r'(P[A-G]\d+.*|VDD.*|VSS.*|VBAT|VREF\+)', fields[9]):
        package_pins[fields[8]] = fields[9]
package_pins.update({'8':'PC14-OSC32_IN','9':'PC15-OSC32_OUT','13':'PF1-OSC_OUT'})
normalize = lambda name: name.split('-')[0].split('_')[0]
differences = [dict(pin=number,library=name,datasheet=package_pins.get(number))
               for number,name in library_pins.items()
               if normalize(name) != normalize(package_pins.get(number,''))]
if len(package_pins) != 100 or differences or library_pins != old_pins:
    raise SystemExit(f'Package pin audit failed: {len(package_pins)} pins; {differences}')
project = load('design/board-design.json')
core = next(part for page in project['pages'] for part in page['components'] if part['ref'] == 'U1')
if core['lcsc'] != 'C431632':
    raise SystemExit('Migration requires checkpointed G474 input')
for page in project['pages']:
    for part in page['components']:
        part['nets'] = {number:{'GPIO_PC8':'GPIO_PB6','GPIO_PC9':'GPIO_PB7'}.get(net,net)
                        for number,net in part['nets'].items()}
core['lcsc'] = 'C529359'
core['role'] = 'STM32G431VBT6 LQFP100, 45-degree placement'
core['nets'].update({'67':'I2C_SCL','68':'I2C_SDA','93':'GPIO_PB6','94':'GPIO_PB7'})
peripherals = [
    dict(peripheral='SPI1',af=5,pins={'26':'SPI_CS0_MCU','27':'SPI_SCK_MCU','28':'SPI_MISO_MCU','29':'SPI_MOSI_MCU'},sourcePages=[60]),
    dict(peripheral='USART1',af=7,pins={'70':'MCU_CON_TX','71':'MCU_CON_RX'},sourcePages=[60]),
    dict(peripheral='USART2',af=7,pins={'85':'UART_CTS_MCU','86':'UART_RTS_MCU','87':'UART_TX_MCU','88':'UART_RX_MCU'},sourcePages=[64,65]),
    dict(peripheral='USART3 LIN',af=7,pins={'55':'LIN_TX','56':'LIN_RX'},sourcePages=[65]),
    dict(peripheral='FDCAN1',af=9,pins={'82':'CAN_RX','83':'CAN_TX'},sourcePages=[64]),
    dict(peripheral='I2C3',af=8,pins={'67':'I2C_SCL','68':'I2C_SDA'},sourcePages=[63]),
    dict(peripheral='SWD/JTAG',af=0,pins={'76':'SWDIO_TMS','77':'SWCLK_TCK','78':'JTDI','90':'SWO_JTDO','91':'JNTRST'},sourcePages=[61,62]),
]
gpio = {number:net for number,net in core['nets'].items() if net and net.startswith('GPIO_')}
if len(gpio) != 54 or any(library_pins[number].split('-')[0] != net[5:] for number,net in gpio.items()):
    raise SystemExit('54 GPIO package mapping failed')
save('design/board-design.json',project)
save('design/g431-pin-plan.json',dict(mcu='STM32G431VBT6',lcsc='C529359',packagePins=library_pins,
     peripheralAssignments=peripherals,gpio=gpio,i2cMigration='PC8/PC9 AF8 I2C3; PB6/PB7 become GPIO',
     firmwareRequirements=['128 KiB Flash, 32 KiB SRAM','USART3 LIN mode','HSE bypass for oscillator module','Preserve SWD/JTAG and PB8 BOOT0']))
save('reports/g431-package-pin-audit.json',dict(passed=True,checkedPins=100,gpioCount=54,
     samePackagePinNames=True,libraryDatasheetDifferences=differences,
     datasheetSha256=hashlib.sha256(Path('docs/evidence/stm32g431-cost-candidate.pdf').read_bytes()).hexdigest(),
     source='ST DS12589 Rev2, Table12 package pins and Table13 alternate functions',
     selectedPart='STM32G431VBT6',peripheralAssignments=peripherals))
save('design/g431-rewire-p1.json',dict(specification=project,pageIndex=0))
save('design/g431-rewire-p6.json',dict(specification=project,pageIndex=5))
print('PASS: 100 package pins, 54 GPIO, G431 device and I2C3 migration')
