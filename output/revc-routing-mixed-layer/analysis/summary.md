# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.6 mm, RUDY peak 1.78 / overflow 21.78
- routing: 2654.2 mm, **215 vias** (150 signal, 65 plane fan-out, 0 stitching), unrouted **17**, dangling 0, detour p50/p90 1.31/2.09, copper util peak 2.12
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 134.3 mm (critical 19.3), split crossings 0 (critical 0), slot crossings 115, layer changes without return path **4**/13, stubs 0 (0 mm), via stubs 6, diff layer mismatch 10.2 mm

## Issues (unrouted 17, si_reference 38, congestion 2, crossing 4, pin_escape 6, detour 12, si_return_path 3, decap_loop 6, si_via_stub 1, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-775.4, 316.1, -675.4, 416.1]
- nets: VBUS_USB
- detail: from=J3.B4A9, to=J3.A4B9, gap_mm=4.8
- blame: J3 0.5: J3.B4A9 not connected; J3 0.5: J3.A4B9 not connected

### UR2 unrouted · severity 1.0
- region [-633.2, 328.0, -533.2, 428.0]
- nets: VBUS_USB
- detail: from=C14.1, to=U3.5, gap_mm=3.28
- blame: C14 0.5: C14.1 not connected; U3 0.5: U3.5 not connected

### UR3 unrouted · severity 1.0
- region [-417.1, 347.7, -317.1, 447.7]
- nets: USB_RST_N
- detail: from=R13.2, to=U2.9, gap_mm=6.86
- blame: R13 0.5: R13.2 not connected; U2 0.5: U2.9 not connected

### UR4 unrouted · severity 1.0
- region [-523.5, 71.5, -423.6, 171.6]
- nets: MCU_CON_TX
- detail: from=U4.5, to=R15.1, gap_mm=12.33
- blame: U4 0.5: U4.5 not connected; R15 0.5: R15.1 not connected

### UR5 unrouted · severity 1.0
- region [36.6, -31.3, 136.6, 68.7]
- nets: DUT_EN
- detail: from=U7.3, to=U1.59, gap_mm=10.56
- blame: U7 0.5: U7.3 not connected; U1 0.5: U1.59 not connected

### UR6 unrouted · severity 1.0
- region [200.9, 87.8, 300.9, 187.8]
- nets: LIN_TX
- detail: from=R26.1, to=U1.55, gap_mm=6.54
- blame: R26 0.5: R26.1 not connected; U1 0.5: U1.55 not connected

### UR7 unrouted · severity 1.0
- region [324.0, -109.0, 424.0, -9.0]
- nets: SPI_MOSI_MCU
- detail: from=R29.1, to=U1.29, gap_mm=10.59
- blame: R29 0.5: R29.1 not connected; U1 0.5: U1.29 not connected

### UR8 unrouted · severity 1.0
- region [-695.0, -385.8, -595.0, -285.8]
- nets: UART_RTS
- detail: from=R35.2, to=J13.9, gap_mm=14.01
- blame: R35 0.5: R35.2 not connected; J13 0.5: J13.9 not connected

### UR9 unrouted · severity 1.0
- region [-419.1, -212.4, -319.1, -112.4]
- nets: UART_RTS_MCU
- detail: from=R35.1, to=U1.86, gap_mm=7.04
- blame: R35 0.5: R35.1 not connected; U1 0.5: U1.86 not connected

### UR10 unrouted · severity 1.0
- region [-468.3, -305.9, -368.3, -205.9]
- nets: I2C_SDA
- detail: from=R38.2, to=U1.94, gap_mm=6.48
- blame: R38 0.5: R38.2 not connected; U1 0.5: U1.94 not connected

### UR11 unrouted · severity 1.0
- region [247.1, 8.2, 347.1, 108.2]
- nets: LIN_RX
- detail: from=U9.1, to=U1.56, gap_mm=11.77
- blame: U9 0.5: U9.1 not connected; U1 0.5: U1.56 not connected

### UR12 unrouted · severity 1.0
- region [-502.6, -489.6, -402.6, -389.6]
- nets: GPIO_PE0
- detail: from=U1.97, to=J12.4, gap_mm=11.96
- blame: U1 0.5: U1.97 not connected; J12 0.5: J12.4 not connected

… 81 more issues in report.json

## Proposed rules (22; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-734.3, -537.4, 465.7, 562.6] ≥864 mil (10 nets); R2 [-884.3, 62.6, -684.3, 212.6] ≥96 mil (8 nets)
- keepout: R3 J3:E band [-699.8, 228.8, -549.8, 503.6]; R4 U1:W band [-478.8, -324.8, -328.8, 167.3]; R5 U1:N band [-246.0, 250.1, 246.0, 400.1]; R6 U1:E band [328.8, -324.8, 478.8, 167.3]; R7 J11:S band [-650.0, 437.8, 650.0, 587.8]; R8 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R9 C13→U5.1≤120, R10 C19→U5.6≤120, R11 C18→U5.1≤120, R12 C16→U2.6≤120, R13 C17→U4.8≤120, R14 C22→U6.6≤120, R15 C20→U6.2≤120, R16 C23→U6.6≤120, R17 C25→U7.6≤120, R18 C24→U7.1≤120, R19 C29→U9.7≤120, R20 C28→U9.7≤120
- diff_pair: R21 CAN_H/CAN_L, R22 USB_DP/USB_DM
