import json
from pathlib import Path


pages = []


def page(uuid, title, notes):
    result = {"uuid": uuid, "title": title, "notes": notes, "components": []}
    pages.append(result)
    return result


def component(sheet, reference, supplier, x, y, nets, role, rotation=0):
    sheet["components"].append({
        "ref": reference, "lcsc": supplier, "x": x, "y": y,
        "rotation": rotation, "nets": {str(pin): net for pin, net in nets.items()}, "role": role,
    })


def passive(sheet, reference, supplier, x, y, first, second, role, rotation=90):
    component(sheet, reference, supplier, x, y, {1: first, 2: second}, role, rotation)


core = page("88852289654435b6", "MCU / CLOCK / DEBUG", [
    "STM32G474VET6 | 3.3V logic | 8MHz HSE bypass",
    "USART1 console; USART2 external; USART3 LIN; SPI1; I2C1; FDCAN1",
    "Cortex-10: SWD or JTAG; PB4/nTRST exposed separately",
])
mcu = {
    6: "+3V3", 12: "HSE_CLK", 14: "NRST", 23: "GND", 24: "+3V3",
    26: "SPI_CS0_MCU", 27: "SPI_SCK_MCU", 28: "SPI_MISO_MCU", 29: "SPI_MOSI_MCU",
    35: "GND", 36: "VREF_3V3", 37: "VDDA_3V3", 48: "GND", 49: "+3V3",
    55: "LIN_TX", 56: "LIN_RX", 57: "LIN_EN", 58: "CAN_STB", 59: "DUT_EN",
    60: "DUT_FAULT_N", 61: "SYS_FAULT_N", 62: "STATUS_LED", 63: "GND", 64: "+3V3",
    65: "GPIO_PC6", 66: "GPIO_PC7", 67: "GPIO_PC8", 68: "GPIO_PC9", 69: "USER_BTN",
    70: "MCU_CON_TX", 71: "MCU_CON_RX", 74: "GND", 75: "+3V3",
    76: "SWDIO_TMS", 77: "SWCLK_TCK", 78: "JTDI", 82: "CAN_RX", 83: "CAN_TX",
    85: "UART_CTS_MCU", 86: "UART_RTS_MCU", 87: "UART_TX_MCU", 88: "UART_RX_MCU",
    90: "SWO_JTDO", 91: "JNTRST", 92: "SPI_CS1_MCU", 93: "I2C_SCL", 94: "I2C_SDA",
    95: "BOOT0", 99: "GND", 100: "+3V3",
}
component(core, "U1", "C431632", 550, -480, mcu, "MCU LQFP100")
for index, x in enumerate([175, 285, 395, 505, 615], 1):
    passive(core, f"C{index}", "C14663", x, -860, "+3V3", "GND", "VDD local 100nF")
passive(core, "C6", "C19666", 725, -860, "+3V3", "GND", "VDD bulk 4.7uF")
passive(core, "R1", "C22859", 1030, -260, "+3V3", "VDDA_3V3", "Analog supply RC 10R", 0)
passive(core, "C7", "C15849", 1125, -330, "VDDA_3V3", "GND", "VDDA 1uF")
passive(core, "C8", "C1589", 1250, -330, "VDDA_3V3", "GND", "VDDA 10nF")
passive(core, "R2", "C21189", 1030, -450, "VDDA_3V3", "VREF_3V3", "VREF link 0R", 0)
passive(core, "C9", "C15849", 1125, -520, "VREF_3V3", "GND", "VREF 1uF")
passive(core, "C10", "C14663", 1250, -520, "VREF_3V3", "GND", "VREF 100nF")
component(core, "Y1", "C6277872", 1120, -700, {1: "+3V3", 2: "GND", 3: "HSE_SRC", 4: "+3V3"}, "8MHz oscillator")
passive(core, "R3", "C23140", 1370, -695, "HSE_SRC", "HSE_CLK", "Clock source 33R", 0)
passive(core, "C11", "C1589", 1120, -850, "+3V3", "GND", "Clock local 10nF")
passive(core, "R4", "C25804", 170, -190, "+3V3", "NRST", "Reset pullup 10k")
passive(core, "C12", "C14663", 170, -310, "NRST", "GND", "Reset 100nF")
component(core, "SW1", "C318884", 170, -450, {1: "NRST", 2: "NRST", 3: "GND", 4: "GND"}, "RESET")
passive(core, "R5", "C25804", 170, -600, "BOOT0", "GND", "BOOT0 pulldown 10k")
component(core, "SW2", "C318884", 170, -710, {1: "+3V3", 2: "+3V3", 3: "BOOT0", 4: "BOOT0"}, "BOOT")
component(core, "J1", "C5155080", 1420, -210, {1: "+3V3", 2: "SWDIO_TMS", 3: "GND", 4: "SWCLK_TCK", 5: "GND", 6: "SWO_JTDO", 7: None, 8: "JTDI", 9: "GND", 10: "NRST"}, "Cortex debug SWD/JTAG")
component(core, "J2", "C124375", 1420, -420, {1: "JNTRST", 2: "GND"}, "Optional nTRST")
passive(core, "R6", "C25804", 930, -930, "JNTRST", "+3V3", "JTAG reset pullup")
passive(core, "R7", "C4190", 1090, -1010, "STATUS_LED", "LED_A", "LED 2.2k", 0)
component(core, "D1", "C2286", 1270, -1010, {1: "LED_A", 2: "GND"}, "Status LED")
passive(core, "R8", "C25804", 1420, -640, "+3V3", "USER_BTN", "User button pullup")
component(core, "SW3", "C318884", 1420, -800, {1: "USER_BTN", 2: "USER_BTN", 3: "GND", 4: "GND"}, "USER")

usb = page("0c4b45e51b94865e", "USB TYPE-C / CONSOLE", [
    "USB 2.0 device | CC1/CC2 independent 5.1k Rd | no USB-PD",
    "CP2102N: program MaxPower=500mA before fitting JP1 RUN jumper",
    "USB UART buffer powered by MCU rail; Ioff prevents unpowered-domain injection",
])
component(usb, "J3", "C165948", 220, -300, {
    "A1B12": "GND", "A4B9": "VBUS_USB", "B8": None, "A5": "USB_CC1", "B7": "USB_DM",
    "A6": "USB_DP", "A7": "USB_DM", "B6": "USB_DP", "A8": None, "B5": "USB_CC2",
    "B4A9": "VBUS_USB", "B1A12": "GND", 1: "GND", 2: "GND", 3: "GND", 4: "GND",
}, "USB Type-C receptacle")
passive(usb, "R9", "C23186", 160, -530, "USB_CC1", "GND", "CC1 Rd 5.1k")
passive(usb, "R10", "C23186", 310, -530, "USB_CC2", "GND", "CC2 Rd 5.1k")
component(usb, "U2", "C1550553", 820, -340, {
    1: None, 2: None, 3: "GND", 4: "USB_DP", 5: "USB_DM", 6: "USB_3V3", 7: "VBUS_USB",
    8: "USB_VBUS_SENSE", 9: "USB_RST_N", 10: None, 11: "USB_ACTIVE", 12: None,
    13: None, 14: None, 15: None, 16: None, 17: None, 18: None, 19: None, 20: None,
    21: None, 22: None, 23: None, 24: None, 25: "CP_RX", 26: "CP_TX", 27: None, 28: None, 29: "GND",
}, "USB UART bridge")
component(usb, "U3", "C7519", 450, -310, {1: "USB_DM", 2: "GND", 3: "USB_DP", 4: "USB_DP", 5: "VBUS_USB", 6: "USB_DM"}, "USB ESD flow-through")
passive(usb, "R11", "C25961", 480, -580, "VBUS_USB", "USB_VBUS_SENSE", "VBUS divider upper 22.1k")
passive(usb, "R12", "C23061", 480, -720, "USB_VBUS_SENSE", "GND", "VBUS divider lower 47.5k")
passive(usb, "R13", "C21190", 1020, -610, "USB_3V3", "USB_RST_N", "Bridge reset 1k")
passive(usb, "R14", "C25804", 660, -740, "USB_ACTIVE", "GND", "Suspend/reset gate pulldown")
for reference, supplier, x, rail, role in [
    ("C13", "C19666", 170, "VBUS_USB", "USB input 4.7uF"),
    ("C14", "C14663", 300, "VBUS_USB", "USB input 100nF"),
    ("C15", "C19666", 810, "USB_3V3", "Bridge regulator 4.7uF"),
    ("C16", "C14663", 940, "USB_3V3", "Bridge regulator 100nF"),
]:
    passive(usb, reference, supplier, x, -910, rail, "GND", role)
component(usb, "U4", "C206035", 1300, -340, {1: "GND", 2: "CP_TX", 3: "CP_RX", 4: "GND", 5: "MCU_CON_TX", 6: "MCU_CON_RX", 7: "GND", 8: "+3V3"}, "UART power-domain buffer")
passive(usb, "C17", "C14663", 1300, -610, "+3V3", "GND", "Buffer local 100nF")
passive(usb, "R15", "C25803", 1440, -800, "MCU_CON_TX", "GND", "Unpowered TX pulldown")

power = page("1c137eda970d2d24", "USB POWER / DUT POWER", [
    "JP1 open during CP2102N programming; close after descriptor verification",
    "Main limiter 68k: calculate tolerance range; DUT limiter 220k; EN default off",
    "TPS62162 fixed 3.3V | FB to GND | VOS Kelvin sense | keep SW loop compact",
])
component(power, "JP1", "C124375", 200, -210, {1: "USB_ACTIVE", 2: "SYS_EN"}, "USB RUN jumper")
passive(power, "R16", "C25804", 200, -360, "SYS_EN", "GND", "Main enable pulldown")
component(power, "U5", "C55266", 530, -260, {1: "VBUS_USB", 2: "GND", 3: "SYS_EN", 4: "SYS_FAULT_N", 5: "SYS_ILIM", 6: "+5V_SYS"}, "Main USB current limiter")
passive(power, "R17", "C23231", 480, -460, "SYS_ILIM", "GND", "Main limit 68k")
passive(power, "R18", "C25804", 680, -460, "SYS_FAULT_N", "+3V3", "Main fault pullup")
passive(power, "C18", "C14663", 360, -630, "VBUS_USB", "GND", "Main input bypass")
passive(power, "C19", "C15850", 560, -630, "+5V_SYS", "GND", "Main output 10uF")
component(power, "U6", "C40256", 1050, -280, {1: "GND", 2: "+5V_SYS", 3: "+5V_SYS", 4: "GND", 5: "GND", 6: "+3V3", 7: "BUCK_SW", 8: "BUCK_PG", 9: "GND"}, "3.3V buck regulator")
passive(power, "L1", "C913207", 1340, -240, "BUCK_SW", "+3V3", "2.2uH shielded inductor", 0)
passive(power, "R19", "C25803", 1350, -440, "BUCK_PG", "+3V3", "PG pullup")
passive(power, "C20", "C15850", 910, -600, "+5V_SYS", "GND", "Buck input 10uF")
passive(power, "C21", "C14663", 1060, -600, "+5V_SYS", "GND", "Buck input 100nF")
passive(power, "C22", "C45783", 1230, -600, "+3V3", "GND", "Buck output 22uF")
passive(power, "C23", "C45783", 1390, -600, "+3V3", "GND", "Buck output 22uF")
component(power, "U7", "C55266", 540, -870, {1: "+5V_SYS", 2: "GND", 3: "DUT_EN", 4: "DUT_FAULT_N", 5: "DUT_ILIM", 6: "+5V_DUT"}, "DUT power current limiter")
passive(power, "R20", "C22961", 250, -940, "DUT_ILIM", "GND", "DUT limit 220k")
passive(power, "R21", "C25803", 250, -790, "DUT_EN", "GND", "DUT enable pulldown")
passive(power, "R22", "C25804", 790, -790, "DUT_FAULT_N", "+3V3", "DUT fault pullup")
passive(power, "C24", "C14663", 790, -980, "+5V_SYS", "GND", "DUT input bypass")
passive(power, "C25", "C15850", 1000, -980, "+5V_DUT", "GND", "DUT output 10uF")
component(power, "J4", "C2908600", 1280, -870, {1: "+5V_DUT", 2: "GND"}, "Switched DUT 5V")

bus = page("69a845838e77b41d", "CAN / LIN PHYSICAL INTERFACES", [
    "CAN: STB default HIGH; JP2 enables 120R end termination",
    "LIN: external 9-16V supply; JP3 enables master diode + 1k pullup",
    "LIN and CAN grounds common to USB ground; insulated bench supply recommended",
])
component(bus, "U8", "C124014", 340, -280, {1: "CAN_TX", 2: "GND", 3: "+5V_SYS", 4: "CAN_RX", 5: "+3V3", 6: "CAN_L", 7: "CAN_H", 8: "CAN_STB"}, "CAN FD transceiver")
passive(bus, "R23", "C25804", 150, -510, "CAN_STB", "+3V3", "CAN standby pullup")
passive(bus, "C26", "C14663", 340, -510, "+5V_SYS", "GND", "CAN VCC bypass")
passive(bus, "C27", "C14663", 510, -510, "+3V3", "GND", "CAN VIO bypass")
component(bus, "D2", "C151237", 670, -260, {1: "CAN_H", 2: "CAN_L", 3: "GND"}, "CAN TVS array")
component(bus, "J5", "C2904944", 900, -260, {1: "CAN_H", 2: "CAN_L", 3: "GND", 4: None}, "CAN cable")
passive(bus, "R24", "C22787", 680, -510, "CAN_H", "CAN_TERM", "CAN 120R termination", 0)
component(bus, "JP2", "C124375", 900, -510, {1: "CAN_TERM", 2: "CAN_L"}, "CAN terminator jumper")
component(bus, "J6", "C2908600", 1300, -220, {1: "LIN_12V_IN", 2: "GND"}, "LIN 9-16V input")
component(bus, "D3", "C2480", 1300, -410, {1: "LIN_VSUP", 2: "LIN_12V_IN"}, "LIN reverse polarity diode")
component(bus, "D4", "C330065", 1450, -570, {1: "LIN_VSUP", 2: "GND"}, "LIN supply TVS 18V")
component(bus, "U9", "C3235076", 360, -820, {1: "LIN_RX", 2: "LIN_EN", 3: None, 4: "LIN_TX", 5: "GND", 6: "LIN_BUS", 7: "LIN_VSUP", 8: None}, "LIN transceiver")
passive(bus, "R25", "C25804", 160, -670, "LIN_EN", "GND", "LIN enable pulldown")
passive(bus, "R26", "C25804", 160, -1010, "LIN_TX", "+3V3", "LIN TX recessive pullup")
passive(bus, "C28", "C14663", 570, -1010, "LIN_VSUP", "GND", "LIN supply 100nF")
passive(bus, "C29", "C13585", 760, -1010, "LIN_VSUP", "GND", "LIN supply 10uF 50V")
component(bus, "D5", "C20345390", 700, -820, {1: "LIN_BUS", 2: "GND"}, "LIN TVS ESD1LIN24DYFRQ1")
component(bus, "J7", "C2908601", 970, -820, {1: "LIN_BUS", 2: "GND", 3: "LIN_VSUP"}, "LIN cable")
component(bus, "D6", "C3024449", 1080, -650, {1: "LIN_PULLUP", 2: "LIN_VSUP"}, "LIN master diode")
passive(bus, "R27", "C175051", 1290, -750, "LIN_PULLUP", "LIN_MASTER_JP", "Master pullup 1k 750mW", 0)
component(bus, "JP3", "C124375", 1300, -940, {1: "LIN_MASTER_JP", 2: "LIN_BUS"}, "LIN master jumper")
passive(bus, "R39", "C23162", 550, -700, "+3V3", "LIN_RX", "LIN open-drain RX pullup 4.7k")

io = page("7fb9cbcac0222e84", "3.3V PERIPHERAL PORTS", [
    "All digital ports: 3.3V logic | SPI series termination 33R | I2C pullups 2.2k",
    "DUT supply is available at J4 only; external devices share board ground",
    "SPI master pins: SCK/MOSI/CS outputs, MISO input; UART TX/RTS outputs",
])
component(io, "J8", "C2908606", 580, -310, {1: "GND", 2: "SPI_SCK", 3: "GND", 4: "SPI_MOSI", 5: "GND", 6: "SPI_MISO", 7: "SPI_CS0", 8: "SPI_CS1"}, "SPI1 3.3V")
for index, name in enumerate(["SCK", "MOSI", "MISO", "CS0", "CS1"]):
    passive(io, f"R{28+index}", "C23140", 230, -200-index*130, f"SPI_{name}_MCU", f"SPI_{name}", f"SPI {name} 33R", 0)
component(io, "J9", "C2908604", 1120, -300, {1: "GND", 2: "UART_TX", 3: "UART_RX", 4: "UART_RTS", 5: "UART_CTS", 6: "GND"}, "UART2 3.3V")
for index, name in enumerate(["TX", "RX", "RTS", "CTS"]):
    passive(io, f"R{33+index}", "C23140", 1450, -200-index*140, f"UART_{name}_MCU", f"UART_{name}", f"UART {name} 33R", 0)
component(io, "J10", "C2904944", 720, -790, {1: "GND", 2: "I2C_SCL", 3: "I2C_SDA", 4: "GND"}, "I2C1 3.3V")
passive(io, "R37", "C4190", 540, -710, "+3V3", "I2C_SCL", "I2C SCL 2.2k")
passive(io, "R38", "C4190", 540, -930, "+3V3", "I2C_SDA", "I2C SDA 2.2k")
component(io, "J11", "C2908604", 1160, -840, {1: "GND", 2: "GPIO_PC6", 3: "GPIO_PC7", 4: "GPIO_PC8", 5: "GPIO_PC9", 6: "GND"}, "Auxiliary GPIO 3.3V")

references = [part["ref"] for sheet in pages for part in sheet["components"]]
if len(references) != len(set(references)):
    raise ValueError("Duplicate references")
for sheet in pages:
    for part in sheet["components"]:
        part["y"] += 1200
        if sheet is core and part["ref"] in ["R7", "D1"]:
            part["y"] += 80
        if part["ref"] == "C25":
            part["x"], part["y"] = 850, 240
        if sheet is io:
            spi_y = {"R28": 1020, "R29": 940, "R30": 860, "R31": 780, "R32": 700}
            uart_y = {"R33": 1020, "R34": 940, "R35": 860, "R36": 780}
            if part["ref"] in spi_y:
                part["x"], part["y"] = 250 - 50 * (int(part["ref"][1:]) % 2), spi_y[part["ref"]]
            if part["ref"] in uart_y:
                part["x"], part["y"] = 850 - 50 * (int(part["ref"][1:]) % 2), uart_y[part["ref"]]
            if part["ref"] == "R37":
                part["x"], part["y"] = 500, 520
            if part["ref"] == "R38":
                part["x"], part["y"] = 600, 520
        if not part["nets"]:
            raise ValueError(part["ref"])
document = {"revision": "RevA", "projectUuid": "ad395ee9ae9d921754318377aadfd6fb2fd4b11ac6f386887febb6194c9d6bbe", "pages": pages}
Path("design/board-design.json").write_text(json.dumps(document, ensure_ascii=False, indent=2)+"\n")
print(json.dumps({"pages": len(pages), "components": len(references)}, indent=2))
