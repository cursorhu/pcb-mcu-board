# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.76
- global route (estimate): 2418.1 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2907.8 mm, **248 vias** (187 signal, 61 plane fan-out, 0 stitching), unrouted **30**, dangling 3, detour p50/p90 1.44/2.36, copper util peak 2.22
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 153.6 mm (critical 16.7), split crossings 0 (critical 0), slot crossings 91, layer changes without return path **3**/10, stubs 0 (0 mm), via stubs 5, diff layer mismatch 9.9 mm

## Issues (unrouted 30, crossing 4, pin_escape 6, congestion 4, si_reference 37, detour 12, si_return_path 2, decap_loop 6, dangling_copper 3, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-32.3, -16.0, 67.7, 84.0]
- nets: NRST
- detail: from=U1.14, to=SW1.1, gap_mm=21.23
- blame: U1 0.5: U1.14 not connected; SW1 0.5: SW1.1 not connected

### UR2 unrouted · severity 1.0
- region [-455.1, -168.2, -355.1, -68.2]
- nets: JTDI
- detail: from=J1.8, to=U1.78, gap_mm=13.03
- blame: J1 0.5: J1.8 not connected; U1 0.5: U1.78 not connected

### UR3 unrouted · severity 1.0
- region [-572.1, -128.8, -472.1, -28.8]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=R14.1, gap_mm=22.48
- blame: JP1 0.5: JP1.1 not connected; R14 0.5: R14.1 not connected

### UR4 unrouted · severity 1.0
- region [-584.9, -157.2, -484.9, -57.2]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=U2.11, gap_mm=20.89
- blame: JP1 0.5: JP1.1 not connected; U2 0.5: U2.11 not connected

### UR5 unrouted · severity 1.0
- region [-326.6, 25.3, -226.6, 125.3]
- nets: BOOT0
- detail: from=U1.95, to=SW2.3, gap_mm=14.89
- blame: U1 0.5: U1.95 not connected; SW2 0.5: SW2.3 not connected

### UR6 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR7 unrouted · severity 1.0
- region [-257.0, -77.6, -157.0, 22.4]
- nets: SPI_SCK
- detail: from=R28.2, to=J13.1, gap_mm=36.08
- blame: R28 0.5: R28.2 not connected; J13 0.5: J13.1 not connected

### UR8 unrouted · severity 1.0
- region [324.0, -109.0, 424.0, -9.0]
- nets: SPI_MOSI_MCU
- detail: from=R29.1, to=U1.29, gap_mm=10.59
- blame: R29 0.5: R29.1 not connected; U1 0.5: U1.29 not connected

### UR9 unrouted · severity 1.0
- region [-168.4, -127.6, -68.4, -27.6]
- nets: SPI_MISO
- detail: from=R30.2, to=J13.3, gap_mm=40.53
- blame: R30 0.5: R30.2 not connected; J13 0.5: J13.3 not connected

### UR10 unrouted · severity 1.0
- region [-34.8, -358.9, 65.2, -258.9]
- nets: SPI_CS0
- detail: from=R31.2, to=J13.4, gap_mm=43.72
- blame: R31 0.5: R31.2 not connected; J13 0.5: J13.4 not connected

### UR11 unrouted · severity 1.0
- region [-502.7, -256.7, -402.7, -156.7]
- nets: UART_CTS_MCU
- detail: from=R36.1, to=U1.85, gap_mm=12.1
- blame: R36 0.5: R36.1 not connected; U1 0.5: U1.85 not connected

### UR12 unrouted · severity 1.0
- region [-502.8, -266.5, -402.8, -166.5]
- nets: I2C_SCL
- detail: from=R37.2, to=U1.93, gap_mm=7.76
- blame: R37 0.5: R37.2 not connected; U1 0.5: U1.93 not connected

… 100 more issues in report.json

## Proposed rules (24; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-734.3, -537.4, 465.7, 562.6] ≥984 mil (10 nets); R3 [365.7, -437.4, 715.7, -87.4] ≥180 mil (10 nets); R4 [515.7, 262.6, 865.7, 512.6] ≥180 mil (10 nets)
- keepout: R5 J3:E band [-699.8, 228.8, -549.8, 503.6]; R6 U1:W band [-478.8, -324.8, -328.8, 167.3]; R7 U1:N band [-246.0, 250.1, 246.0, 400.1]; R8 U1:E band [328.8, -324.8, 478.8, 167.3]; R9 J11:S band [-650.0, 437.8, 650.0, 587.8]; R10 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R11 C13→U5.1≤120, R12 C19→U5.6≤120, R13 C18→U5.1≤120, R14 C16→U2.6≤120, R15 C17→U4.8≤120, R16 C22→U6.6≤120, R17 C20→U6.2≤120, R18 C23→U6.6≤120, R19 C25→U7.6≤120, R20 C24→U7.1≤120, R21 C29→U9.7≤120, R22 C28→U9.7≤120
- diff_pair: R23 CAN_H/CAN_L, R24 USB_DP/USB_DM
