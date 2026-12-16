# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.6 mm, RUDY peak 1.78 / overflow 21.78
- routing: 2088.7 mm, **156 vias** (95 signal, 59 plane fan-out, 2 stitching), unrouted **47**, dangling 0, detour p50/p90 1.21/2.21, copper util peak 2.35
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 0.0 mm (critical 0.0), split crossings 0 (critical 0), slot crossings 0, layer changes without return path **0**/3, stubs 0 (0 mm), via stubs 0, diff layer mismatch 10.1 mm

## Issues (unrouted 47, congestion 8, crossing 4, pin_escape 6, detour 12, decap_loop 6, si_diffpair 2, plane_net_traces 1, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-560.5, 328.0, -460.4, 428.0]
- nets: GND
- detail: from=U3.2, to=C14.2, gap_mm=2.41
- blame: U3 0.5: U3.2 not connected; C14 0.5: C14.2 not connected

### UR2 unrouted · severity 1.0
- region [-570.3, 340.8, -470.3, 440.8]
- nets: GND
- detail: from=U3.2, to=U2.3, gap_mm=1.83
- blame: U3 0.5: U3.2 not connected; U2 0.5: U2.3 not connected

### UR3 unrouted · severity 1.0
- region [-397.4, 303.3, -297.4, 403.3]
- nets: GND
- detail: from=R14.2, to=U2.29, gap_mm=2.35
- blame: R14 0.5: R14.2 not connected; U2 0.5: U2.29 not connected

### UR4 unrouted · severity 1.0
- region [-32.3, -16.0, 67.7, 84.0]
- nets: NRST
- detail: from=U1.14, to=SW1.1, gap_mm=21.23
- blame: U1 0.5: U1.14 not connected; SW1 0.5: SW1.1 not connected

### UR5 unrouted · severity 1.0
- region [-736.1, 375.2, -636.1, 475.2]
- nets: VBUS_USB
- detail: from=J3.A4B9, to=U3.5, gap_mm=2.69
- blame: J3 0.5: J3.A4B9 not connected; U3 0.5: U3.5 not connected

### UR6 unrouted · severity 1.0
- region [-455.1, -168.2, -355.1, -68.2]
- nets: JTDI
- detail: from=J1.8, to=U1.78, gap_mm=13.03
- blame: J1 0.5: J1.8 not connected; U1 0.5: U1.78 not connected

### UR7 unrouted · severity 1.0
- region [-480.1, -286.3, -380.1, -186.3]
- nets: SWO_JTDO
- detail: from=J1.6, to=U1.90, gap_mm=8.74
- blame: J1 0.5: J1.6 not connected; U1 0.5: U1.90 not connected

### UR8 unrouted · severity 1.0
- region [-505.1, -158.3, -405.1, -58.3]
- nets: SWCLK_TCK
- detail: from=J1.4, to=U1.77, gap_mm=14.64
- blame: J1 0.5: J1.4 not connected; U1 0.5: U1.77 not connected

### UR9 unrouted · severity 1.0
- region [-530.1, -148.5, -430.1, -48.5]
- nets: SWDIO_TMS
- detail: from=J1.2, to=U1.76, gap_mm=15.75
- blame: J1 0.5: J1.2 not connected; U1 0.5: U1.76 not connected

### UR10 unrouted · severity 1.0
- region [529.1, -168.1, 629.1, -68.1]
- nets: LIN_MASTER_JP
- detail: from=JP3.1, to=R27.2, gap_mm=8.93
- blame: JP3 0.5: JP3.1 not connected; R27 0.5: R27.2 not connected

### UR11 unrouted · severity 1.0
- region [147.4, -480.5, 247.4, -380.5]
- nets: JNTRST
- detail: from=U1.91, to=J12.29, gap_mm=29.54
- blame: U1 0.5: U1.91 not connected; J12 0.5: J12.29 not connected

### UR12 unrouted · severity 1.0
- region [299.4, 260.1, 399.4, 360.1]
- nets: STATUS_LED
- detail: from=R7.1, to=U1.62, gap_mm=17.28
- blame: R7 0.5: R7.1 not connected; U1 0.5: U1.62 not connected

… 76 more issues in report.json

## Proposed rules (29; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-684.3, 112.6, 65.7, 512.6] ≥252 mil (10 nets); R3 [-134.3, 12.6, 165.7, 212.6] ≥144 mil (10 nets); R4 [-684.3, -87.4, -484.3, 162.6] ≥96 mil (8 nets); R5 [365.7, -237.4, 465.7, -87.4] ≥60 mil (5 nets); R6 [565.7, 212.6, 815.7, 512.6] ≥84 mil (7 nets); R7 [-484.3, -337.4, -284.3, 212.6] ≥492 mil (10 nets); R8 [265.7, -137.4, 415.7, 262.6] ≥384 mil (10 nets); R9 [-634.3, -387.4, -434.3, -287.4] ≥240 mil (10 nets)
- keepout: R10 J3:E band [-699.8, 228.8, -549.8, 503.6]; R11 U1:W band [-478.8, -324.8, -328.8, 167.3]; R12 U1:N band [-246.0, 250.1, 246.0, 400.1]; R13 U1:E band [328.8, -324.8, 478.8, 167.3]; R14 J11:S band [-650.0, 437.8, 650.0, 587.8]; R15 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R16 C13→U5.1≤120, R17 C19→U5.6≤120, R18 C18→U5.1≤120, R19 C16→U2.6≤120, R20 C17→U4.8≤120, R21 C22→U6.6≤120, R22 C20→U6.2≤120, R23 C23→U6.6≤120, R24 C25→U7.6≤120, R25 C24→U7.1≤120, R26 C29→U9.7≤120, R27 C28→U9.7≤120
- diff_pair: R28 CAN_H/CAN_L, R29 USB_DP/USB_DM
