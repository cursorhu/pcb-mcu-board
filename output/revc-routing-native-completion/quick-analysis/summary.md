# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 1852.5 mm, **155 vias** (97 signal, 58 plane fan-out, 0 stitching), unrouted **49**, dangling 0, detour p50/p90 1.24/2.16, copper util peak 2.99
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 1.6 mm (critical 0.0), split crossings 0 (critical 0), slot crossings 2, layer changes without return path **0**/3, stubs 0 (0 mm), via stubs 0, diff layer mismatch 9.2 mm

## Issues (unrouted 49, crossing 4, pin_escape 6, congestion 9, detour 12, decap_loop 6, plane_net_traces 1, si_diffpair 2, si_reference 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [240.4, 43.5, 340.4, 143.4]
- nets: +3V3
- detail: from=R1.1, to=U1.49, gap_mm=2.37
- blame: R1 0.5: R1.1 not connected; U1 0.5: U1.49 not connected

### UR2 unrouted · severity 1.0
- region [-32.3, -16.0, 67.7, 84.0]
- nets: NRST
- detail: from=U1.14, to=SW1.1, gap_mm=21.23
- blame: U1 0.5: U1.14 not connected; SW1 0.5: SW1.1 not connected

### UR3 unrouted · severity 1.0
- region [-444.7, -94.2, -344.7, 5.8]
- nets: +5V_SYS
- detail: from=U6.3, to=C19.1, gap_mm=14.06
- blame: U6 0.5: U6.3 not connected; C19 0.5: C19.1 not connected

### UR4 unrouted · severity 1.0
- region [-455.1, -168.2, -355.1, -68.2]
- nets: JTDI
- detail: from=J1.8, to=U1.78, gap_mm=13.03
- blame: J1 0.5: J1.8 not connected; U1 0.5: U1.78 not connected

### UR5 unrouted · severity 1.0
- region [-480.1, -286.3, -380.1, -186.3]
- nets: SWO_JTDO
- detail: from=J1.6, to=U1.90, gap_mm=8.74
- blame: J1 0.5: J1.6 not connected; U1 0.5: U1.90 not connected

### UR6 unrouted · severity 1.0
- region [-505.1, -158.3, -405.1, -58.3]
- nets: SWCLK_TCK
- detail: from=J1.4, to=U1.77, gap_mm=14.64
- blame: J1 0.5: J1.4 not connected; U1 0.5: U1.77 not connected

### UR7 unrouted · severity 1.0
- region [-530.1, -148.5, -430.1, -48.5]
- nets: SWDIO_TMS
- detail: from=J1.2, to=U1.76, gap_mm=15.75
- blame: J1 0.5: J1.2 not connected; U1 0.5: U1.76 not connected

### UR8 unrouted · severity 1.0
- region [-572.1, -128.8, -472.1, -28.8]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=R14.1, gap_mm=22.48
- blame: JP1 0.5: JP1.1 not connected; R14 0.5: R14.1 not connected

### UR9 unrouted · severity 1.0
- region [-584.9, -157.2, -484.9, -57.2]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=U2.11, gap_mm=20.89
- blame: JP1 0.5: JP1.1 not connected; U2 0.5: U2.11 not connected

### UR10 unrouted · severity 1.0
- region [-326.6, 25.3, -226.6, 125.3]
- nets: BOOT0
- detail: from=U1.95, to=SW2.3, gap_mm=14.89
- blame: U1 0.5: U1.95 not connected; SW2 0.5: SW2.3 not connected

### UR11 unrouted · severity 1.0
- region [299.4, 260.1, 399.4, 360.1]
- nets: STATUS_LED
- detail: from=R7.1, to=U1.62, gap_mm=17.28
- blame: R7 0.5: R7.1 not connected; U1 0.5: U1.62 not connected

### UR12 unrouted · severity 1.0
- region [-417.1, 347.7, -317.1, 447.7]
- nets: USB_RST_N
- detail: from=R13.2, to=U2.9, gap_mm=6.86
- blame: R13 0.5: R13.2 not connected; U2 0.5: U2.9 not connected

… 81 more issues in report.json

## Proposed rules (30; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-484.3, -537.4, -184.3, -237.4] ≥156 mil (10 nets); R3 [-434.3, -87.4, -184.3, 312.6] ≥108 mil (9 nets); R4 [-834.3, -387.4, -684.3, -287.4] ≥60 mil (5 nets); R5 [-734.3, -187.4, -534.3, 62.6] ≥120 mil (10 nets); R6 [-234.3, 262.6, 65.7, 412.6] ≥96 mil (8 nets); R7 [115.7, -37.4, 465.7, 312.6] ≥348 mil (10 nets); R8 [165.7, -337.4, 515.7, -87.4] ≥228 mil (10 nets); R9 [-784.3, 162.6, -334.3, 462.6] ≥216 mil (10 nets); R10 [-234.3, -637.4, 15.7, -337.4] ≥168 mil (10 nets)
- keepout: R11 J3:E band [-699.8, 228.8, -549.8, 503.6]; R12 U1:W band [-478.8, -324.8, -328.8, 167.3]; R13 U1:N band [-246.0, 250.1, 246.0, 400.1]; R14 U1:E band [328.8, -324.8, 478.8, 167.3]; R15 J11:S band [-650.0, 437.8, 650.0, 587.8]; R16 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R17 C13→U5.1≤120, R18 C19→U5.6≤120, R19 C18→U5.1≤120, R20 C16→U2.6≤120, R21 C17→U4.8≤120, R22 C22→U6.6≤120, R23 C20→U6.2≤120, R24 C23→U6.6≤120, R25 C25→U7.6≤120, R26 C24→U7.1≤120, R27 C29→U9.7≤120, R28 C28→U9.7≤120
- diff_pair: R29 CAN_H/CAN_L, R30 USB_DP/USB_DM
