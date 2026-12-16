# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.76
- global route (estimate): 2418.1 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2793.9 mm, **222 vias** (161 signal, 61 plane fan-out, 0 stitching), unrouted **21**, dangling 1, detour p50/p90 1.42/2.13, copper util peak 2.22
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 126.8 mm (critical 32.1), split crossings 0 (critical 0), slot crossings 80, layer changes without return path **4**/9, stubs 0 (0 mm), via stubs 6, diff layer mismatch 9.9 mm

## Issues (unrouted 21, si_reference 34, congestion 6, crossing 4, pin_escape 6, detour 12, si_return_path 3, decap_loop 6, dangling_copper 1, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-227.2, -439.8, -127.2, -339.8]
- nets: NRST
- detail: from=C12.1, to=U1.14, gap_mm=10.0
- blame: C12 0.5: C12.1 not connected; U1 0.5: U1.14 not connected

### UR2 unrouted · severity 1.0
- region [-480.1, -286.3, -380.1, -186.3]
- nets: SWO_JTDO
- detail: from=J1.6, to=U1.90, gap_mm=8.74
- blame: J1 0.5: J1.6 not connected; U1 0.5: U1.90 not connected

### UR3 unrouted · severity 1.0
- region [-630.3, -325.6, -530.3, -225.6]
- nets: SYS_EN
- detail: from=R16.1, to=JP1.2, gap_mm=11.0
- blame: R16 0.5: R16.1 not connected; JP1 0.5: JP1.2 not connected

### UR4 unrouted · severity 1.0
- region [-572.1, -128.8, -472.1, -28.8]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=R14.1, gap_mm=22.48
- blame: JP1 0.5: JP1.1 not connected; R14 0.5: R14.1 not connected

### UR5 unrouted · severity 1.0
- region [-584.9, -157.2, -484.9, -57.2]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=U2.11, gap_mm=20.89
- blame: JP1 0.5: JP1.1 not connected; U2 0.5: U2.11 not connected

### UR6 unrouted · severity 1.0
- region [-389.6, -246.9, -289.6, -146.9]
- nets: JNTRST
- detail: from=R6.1, to=U1.91, gap_mm=3.48
- blame: R6 0.5: R6.1 not connected; U1 0.5: U1.91 not connected

### UR7 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR8 unrouted · severity 1.0
- region [324.0, -109.0, 424.0, -9.0]
- nets: SPI_MOSI_MCU
- detail: from=R29.1, to=U1.29, gap_mm=10.59
- blame: R29 0.5: R29.1 not connected; U1 0.5: U1.29 not connected

### UR9 unrouted · severity 1.0
- region [-433.9, -315.8, -333.9, -215.8]
- nets: UART_RX_MCU
- detail: from=R34.1, to=U1.88, gap_mm=10.31
- blame: R34 0.5: R34.1 not connected; U1 0.5: U1.88 not connected

### UR10 unrouted · severity 1.0
- region [-419.1, -212.4, -319.1, -112.4]
- nets: UART_RTS_MCU
- detail: from=R35.1, to=U1.86, gap_mm=7.04
- blame: R35 0.5: R35.1 not connected; U1 0.5: U1.86 not connected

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

… 89 more issues in report.json

## Proposed rules (26; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-484.3, -537.4, 465.7, 162.6] ≥756 mil (10 nets); R3 [-734.3, -87.4, 15.7, 512.6] ≥420 mil (10 nets); R4 [-934.3, -137.4, -534.3, 212.6] ≥180 mil (10 nets); R5 [365.7, -437.4, 715.7, -87.4] ≥180 mil (10 nets); R6 [515.7, 262.6, 865.7, 512.6] ≥168 mil (10 nets)
- keepout: R7 J3:E band [-699.8, 228.8, -549.8, 503.6]; R8 U1:W band [-478.8, -324.8, -328.8, 167.3]; R9 U1:N band [-246.0, 250.1, 246.0, 400.1]; R10 U1:E band [328.8, -324.8, 478.8, 167.3]; R11 J11:S band [-650.0, 437.8, 650.0, 587.8]; R12 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R13 C13→U5.1≤120, R14 C19→U5.6≤120, R15 C18→U5.1≤120, R16 C16→U2.6≤120, R17 C17→U4.8≤120, R18 C22→U6.6≤120, R19 C20→U6.2≤120, R20 C23→U6.6≤120, R21 C25→U7.6≤120, R22 C24→U7.1≤120, R23 C29→U9.7≤120, R24 C28→U9.7≤120
- diff_pair: R25 CAN_H/CAN_L, R26 USB_DP/USB_DM
