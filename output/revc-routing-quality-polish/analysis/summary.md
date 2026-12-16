# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2331.0 mm, **190 vias** (134 signal, 56 plane fan-out, 0 stitching), unrouted **32**, dangling 0, detour p50/p90 1.24/2.09, copper util peak 1.49
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 86.3 mm (critical 5.9), split crossings 0 (critical 0), slot crossings 75, layer changes without return path **1**/4, stubs 0 (0 mm), via stubs 5, diff layer mismatch 9.8 mm

## Issues (unrouted 32, crossing 4, pin_escape 6, congestion 7, detour 12, si_reference 35, decap_loop 6, si_return_path 1, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-188.8, -35.2, -88.8, 64.8]
- nets: GND
- detail: from=U6.1, to=U6.9, gap_mm=1.21
- blame: U6 0.5: U6.1 not connected; U6 0.5: U6.9 not connected

### UR2 unrouted · severity 1.0
- region [-606.0, -118.9, -506.0, -18.9]
- nets: GND
- detail: from=C19.2, to=R16.2, gap_mm=1.82
- blame: C19 0.5: C19.2 not connected; R16 0.5: R16.2 not connected

### UR3 unrouted · severity 1.0
- region [338.9, 39.6, 438.9, 139.6]
- nets: +3V3
- detail: from=C4.1, to=R26.2, gap_mm=2.18
- blame: C4 0.5: C4.1 not connected; R26 0.5: R26.2 not connected

### UR4 unrouted · severity 1.0
- region [-32.3, -16.0, 67.7, 84.0]
- nets: NRST
- detail: from=U1.14, to=SW1.1, gap_mm=21.23
- blame: U1 0.5: U1.14 not connected; SW1 0.5: SW1.1 not connected

### UR5 unrouted · severity 1.0
- region [-649.4, 148.8, -549.4, 248.8]
- nets: USB_3V3
- detail: from=C15.1, to=C16.1, gap_mm=3.3
- blame: C15 0.5: C15.1 not connected; C16 0.5: C16.1 not connected

### UR6 unrouted · severity 1.0
- region [-474.3, 375.2, -374.3, 475.2]
- nets: USB_3V3
- detail: from=U2.6, to=R13.1, gap_mm=5.6
- blame: U2 0.5: U2.6 not connected; R13 0.5: R13.1 not connected

### UR7 unrouted · severity 1.0
- region [17.0, -191.8, 117.0, -91.8]
- nets: +5V_SYS
- detail: from=U7.1, to=C20.1, gap_mm=6.36
- blame: U7 0.5: U7.1 not connected; C20 0.5: C20.1 not connected

### UR8 unrouted · severity 1.0
- region [255.8, 7.1, 355.8, 107.1]
- nets: +5V_SYS
- detail: from=U7.1, to=U8.3, gap_mm=19.52
- blame: U7 0.5: U7.1 not connected; U8 0.5: U8.3 not connected

### UR9 unrouted · severity 1.0
- region [-480.1, -286.3, -380.1, -186.3]
- nets: SWO_JTDO
- detail: from=J1.6, to=U1.90, gap_mm=8.74
- blame: J1 0.5: J1.6 not connected; U1 0.5: U1.90 not connected

### UR10 unrouted · severity 1.0
- region [-530.1, -148.5, -430.1, -48.5]
- nets: SWDIO_TMS
- detail: from=J1.2, to=U1.76, gap_mm=15.75
- blame: J1 0.5: J1.2 not connected; U1 0.5: U1.76 not connected

### UR11 unrouted · severity 1.0
- region [147.4, -480.5, 247.4, -380.5]
- nets: JNTRST
- detail: from=U1.91, to=J12.29, gap_mm=29.54
- blame: U1 0.5: U1.91 not connected; J12 0.5: J12.29 not connected

### UR12 unrouted · severity 1.0
- region [-242.9, 169.0, -142.9, 269.0]
- nets: MCU_CON_TX
- detail: from=U4.5, to=U1.70, gap_mm=2.83
- blame: U4 0.5: U4.5 not connected; U1 0.5: U1.70 not connected

… 99 more issues in report.json

## Proposed rules (28; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [215.7, -387.4, 565.7, 62.6] ≥216 mil (10 nets); R3 [-384.3, 12.6, 15.7, 512.6] ≥240 mil (10 nets); R4 [-734.3, 112.6, -384.3, 462.6] ≥144 mil (10 nets); R5 [115.7, 12.6, 465.7, 462.6] ≥264 mil (10 nets); R6 [15.7, -437.4, 265.7, -137.4] ≥216 mil (10 nets); R7 [-584.3, -337.4, -234.3, 212.6] ≥444 mil (10 nets); R8 [-234.3, -637.4, 15.7, -337.4] ≥168 mil (10 nets)
- keepout: R9 J3:E band [-699.8, 228.8, -549.8, 503.6]; R10 U1:W band [-478.8, -324.8, -328.8, 167.3]; R11 U1:N band [-246.0, 250.1, 246.0, 400.1]; R12 U1:E band [328.8, -324.8, 478.8, 167.3]; R13 J11:S band [-650.0, 437.8, 650.0, 587.8]; R14 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R15 C13→U5.1≤120, R16 C19→U5.6≤120, R17 C18→U5.1≤120, R18 C16→U2.6≤120, R19 C17→U4.8≤120, R20 C22→U6.6≤120, R21 C20→U6.2≤120, R22 C23→U6.6≤120, R23 C25→U7.6≤120, R24 C24→U7.1≤120, R25 C29→U9.7≤120, R26 C28→U9.7≤120
- diff_pair: R27 CAN_H/CAN_L, R28 USB_DP/USB_DM
