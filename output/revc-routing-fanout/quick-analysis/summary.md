# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2794.1 mm, **230 vias** (172 signal, 58 plane fan-out, 0 stitching), unrouted **12**, dangling 0, detour p50/p90 1.29/2.35, copper util peak 2.05
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 140.0 mm (critical 9.6), split crossings 0 (critical 0), slot crossings 126, layer changes without return path **6**/12, stubs 0 (0 mm), via stubs 9, diff layer mismatch 9.8 mm

## Issues (unrouted 12, congestion 5, crossing 4, pin_escape 6, si_reference 48, detour 12, si_return_path 2, decap_loop 6, si_via_stub 3, plane_net_traces 1, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-503.9, 199.0, -403.9, 299.0]
- nets: VBUS_USB
- detail: from=U2.7, to=R11.1, gap_mm=3.6
- blame: U2 0.5: U2.7 not connected; R11 0.5: R11.1 not connected

### UR2 unrouted · severity 1.0
- region [-480.1, -286.3, -380.1, -186.3]
- nets: SWO_JTDO
- detail: from=J1.6, to=U1.90, gap_mm=8.74
- blame: J1 0.5: J1.6 not connected; U1 0.5: U1.90 not connected

### UR3 unrouted · severity 1.0
- region [-530.1, -148.5, -430.1, -48.5]
- nets: SWDIO_TMS
- detail: from=J1.2, to=U1.76, gap_mm=15.75
- blame: J1 0.5: J1.2 not connected; U1 0.5: U1.76 not connected

### UR4 unrouted · severity 1.0
- region [-443.7, 97.6, -343.7, 197.6]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=R12.1, gap_mm=2.43
- blame: R11 0.5: R11.2 not connected; R12 0.5: R12.1 not connected

### UR5 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR6 unrouted · severity 1.0
- region [324.0, -109.0, 424.0, -9.0]
- nets: SPI_MOSI_MCU
- detail: from=R29.1, to=U1.29, gap_mm=10.59
- blame: R29 0.5: R29.1 not connected; U1 0.5: U1.29 not connected

### UR7 unrouted · severity 1.0
- region [-492.9, -173.1, -392.9, -73.1]
- nets: UART_TX_MCU
- detail: from=R33.1, to=U1.87, gap_mm=7.72
- blame: R33 0.5: R33.1 not connected; U1 0.5: U1.87 not connected

### UR8 unrouted · severity 1.0
- region [81.0, 158.7, 181.0, 258.7]
- nets: CAN_RX
- detail: from=U1.82, to=U8.4, gap_mm=23.76
- blame: U1 0.5: U1.82 not connected; U8 0.5: U8.4 not connected

### UR9 unrouted · severity 1.0
- region [-552.5, 351.0, -452.6, 451.0]
- nets: GPIO_PC11
- detail: from=U1.80, to=J11.29, gap_mm=19.2
- blame: U1 0.5: U1.80 not connected; J11 0.5: J11.29 not connected

### UR10 unrouted · severity 1.0
- region [-252.8, 156.2, -152.8, 256.2]
- nets: MCU_CON_RX
- detail: from=U1.71, to=U4.6, gap_mm=2.52
- blame: U1 0.5: U1.71 not connected; U4 0.5: U4.6 not connected

### UR11 unrouted · severity 1.0
- region [302.6, 271.5, 402.6, 371.5]
- nets: GPIO_PE12
- detail: from=U1.43, to=J11.8, gap_mm=15.52
- blame: U1 0.5: U1.43 not connected; J11 0.5: J11.8 not connected

### UR12 unrouted · severity 1.0
- region [-439.8, 276.2, -339.8, 376.2]
- nets: CP_RX
- detail: from=U2.25, to=U4.3, gap_mm=7.12
- blame: U2 0.5: U2.25 not connected; U4 0.5: U4.3 not connected

… 91 more issues in report.json

## Proposed rules (26; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-384.3, -237.4, 315.7, 512.6] ≥540 mil (10 nets); R3 [-784.3, 112.6, -384.3, 612.6] ≥216 mil (10 nets); R4 [215.7, -287.4, 565.7, 112.6] ≥228 mil (10 nets); R5 [-284.3, -537.4, 265.7, -287.4] ≥372 mil (10 nets); R6 [-584.3, -337.4, -234.3, 212.6] ≥444 mil (10 nets)
- keepout: R7 J3:E band [-699.8, 228.8, -549.8, 503.6]; R8 U1:W band [-478.8, -324.8, -328.8, 167.3]; R9 U1:N band [-246.0, 250.1, 246.0, 400.1]; R10 U1:E band [328.8, -324.8, 478.8, 167.3]; R11 J11:S band [-650.0, 437.8, 650.0, 587.8]; R12 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R13 C13→U5.1≤120, R14 C19→U5.6≤120, R15 C18→U5.1≤120, R16 C16→U2.6≤120, R17 C17→U4.8≤120, R18 C22→U6.6≤120, R19 C20→U6.2≤120, R20 C23→U6.6≤120, R21 C25→U7.6≤120, R22 C24→U7.1≤120, R23 C29→U9.7≤120, R24 C28→U9.7≤120
- diff_pair: R25 CAN_H/CAN_L, R26 USB_DP/USB_DM
