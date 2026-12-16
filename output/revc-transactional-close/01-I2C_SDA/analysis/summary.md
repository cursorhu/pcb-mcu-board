# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2778.9 mm, **237 vias** (176 signal, 61 plane fan-out, 0 stitching), unrouted **39**, dangling 2, detour p50/p90 1.35/2.38, copper util peak 2.26
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 133.9 mm (critical 31.9), split crossings 0 (critical 0), slot crossings 78, layer changes without return path **3**/10, stubs 0 (0 mm), via stubs 10, diff layer mismatch 9.6 mm

## Issues (unrouted 39, si_reference 34, congestion 6, crossing 4, pin_escape 6, detour 12, decap_loop 6, si_return_path 3, dangling_copper 2, si_via_stub 3, plane_net_traces 1, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [373.4, -422.8, 473.4, -322.8]
- nets: LIN_PULLUP
- detail: from=D6.1, to=R27.1, gap_mm=5.45
- blame: D6 0.5: D6.1 not connected; R27 0.5: R27.1 not connected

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
- region [299.4, 260.1, 399.4, 360.1]
- nets: STATUS_LED
- detail: from=R7.1, to=U1.62, gap_mm=17.28
- blame: R7 0.5: R7.1 not connected; U1 0.5: U1.62 not connected

### UR7 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR8 unrouted · severity 1.0
- region [-468.4, 78.9, -368.4, 178.9]
- nets: MCU_CON_TX
- detail: from=R15.1, to=U1.70, gap_mm=15.09
- blame: R15 0.5: R15.1 not connected; U1 0.5: U1.70 not connected

### UR9 unrouted · severity 1.0
- region [-523.5, 71.5, -423.6, 171.6]
- nets: MCU_CON_TX
- detail: from=R15.1, to=U4.5, gap_mm=12.33
- blame: R15 0.5: R15.1 not connected; U4 0.5: U4.5 not connected

### UR10 unrouted · severity 1.0
- region [-622.9, -54.0, -522.9, 46.0]
- nets: SYS_ILIM
- detail: from=R17.1, to=U5.5, gap_mm=6.26
- blame: R17 0.5: R17.1 not connected; U5 0.5: U5.5 not connected

### UR11 unrouted · severity 1.0
- region [324.0, -232.1, 424.0, -132.1]
- nets: SPI_SCK_MCU
- detail: from=R28.1, to=U1.27, gap_mm=6.73
- blame: R28 0.5: R28.1 not connected; U1 0.5: U1.27 not connected

### UR12 unrouted · severity 1.0
- region [324.0, -109.0, 424.0, -9.0]
- nets: SPI_MOSI_MCU
- detail: from=R29.1, to=U1.29, gap_mm=10.59
- blame: R29 0.5: R29.1 not connected; U1 0.5: U1.29 not connected

… 108 more issues in report.json

## Proposed rules (27; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-734.3, -87.4, 115.7, 512.6] ≥432 mil (10 nets); R3 [15.7, -537.4, 465.7, 162.6] ≥444 mil (10 nets); R4 [-484.3, -487.4, 65.7, 12.6] ≥288 mil (10 nets); R5 [-934.3, -187.4, -484.3, 212.6] ≥204 mil (10 nets); R6 [-834.3, -387.4, -534.3, -137.4] ≥132 mil (10 nets); R7 [-234.3, -637.4, 15.7, -337.4] ≥168 mil (10 nets)
- keepout: R8 J3:E band [-699.8, 228.8, -549.8, 503.6]; R9 U1:W band [-478.8, -324.8, -328.8, 167.3]; R10 U1:N band [-246.0, 250.1, 246.0, 400.1]; R11 U1:E band [328.8, -324.8, 478.8, 167.3]; R12 J11:S band [-650.0, 437.8, 650.0, 587.8]; R13 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R14 C13→U5.1≤120, R15 C19→U5.6≤120, R16 C18→U5.1≤120, R17 C16→U2.6≤120, R18 C17→U4.8≤120, R19 C22→U6.6≤120, R20 C20→U6.2≤120, R21 C23→U6.6≤120, R22 C25→U7.6≤120, R23 C24→U7.1≤120, R24 C29→U9.7≤120, R25 C28→U9.7≤120
- diff_pair: R26 CAN_H/CAN_L, R27 USB_DP/USB_DM
