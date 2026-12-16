# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- global route (estimate): 2420.6 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2766.7 mm, **211 vias** (150 signal, 61 plane fan-out, 0 stitching), unrouted **27**, dangling 2, detour p50/p90 1.42/2.29, copper util peak 2.13
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 139.8 mm (critical 35.0), split crossings 0 (critical 0), slot crossings 76, layer changes without return path **4**/9, stubs 0 (0 mm), via stubs 6, diff layer mismatch 9.6 mm

## Issues (unrouted 27, si_reference 35, congestion 7, crossing 4, pin_escape 6, detour 12, si_return_path 3, decap_loop 6, dangling_copper 2, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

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
- region [-523.5, 71.5, -423.6, 171.6]
- nets: MCU_CON_TX
- detail: from=U4.5, to=R15.1, gap_mm=12.33
- blame: U4 0.5: U4.5 not connected; R15 0.5: R15.1 not connected

### UR9 unrouted · severity 1.0
- region [-622.9, -54.0, -522.9, 46.0]
- nets: SYS_ILIM
- detail: from=R17.1, to=U5.5, gap_mm=6.26
- blame: R17 0.5: R17.1 not connected; U5 0.5: U5.5 not connected

### UR10 unrouted · severity 1.0
- region [-371.9, 70.1, -271.9, 170.1]
- nets: SYS_FAULT_N
- detail: from=U5.4, to=U1.61, gap_mm=19.13
- blame: U5 0.5: U5.4 not connected; U1 0.5: U1.61 not connected

### UR11 unrouted · severity 1.0
- region [324.0, -109.0, 424.0, -9.0]
- nets: SPI_MOSI_MCU
- detail: from=R29.1, to=U1.29, gap_mm=10.59
- blame: R29 0.5: R29.1 not connected; U1 0.5: U1.29 not connected

### UR12 unrouted · severity 1.0
- region [-798.4, -257.0, -698.4, -157.0]
- nets: UART_TX
- detail: from=R33.2, to=J13.7, gap_mm=9.42
- blame: R33 0.5: R33.2 not connected; J13 0.5: J13.7 not connected

… 98 more issues in report.json

## Proposed rules (28; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [15.7, -537.4, 465.7, 162.6] ≥444 mil (10 nets); R3 [-734.3, 12.6, -84.3, 512.6] ≥360 mil (10 nets); R4 [365.7, -437.4, 715.7, -87.4] ≥180 mil (10 nets); R5 [-934.3, -137.4, -684.3, 212.6] ≥156 mil (10 nets); R6 [-484.3, -487.4, -34.3, -237.4] ≥240 mil (10 nets); R7 [-584.3, -337.4, -234.3, 212.6] ≥444 mil (10 nets); R8 [-234.3, -637.4, 15.7, -337.4] ≥168 mil (10 nets)
- keepout: R9 J3:E band [-699.8, 228.8, -549.8, 503.6]; R10 U1:W band [-478.8, -324.8, -328.8, 167.3]; R11 U1:N band [-246.0, 250.1, 246.0, 400.1]; R12 U1:E band [328.8, -324.8, 478.8, 167.3]; R13 J11:S band [-650.0, 437.8, 650.0, 587.8]; R14 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R15 C13→U5.1≤120, R16 C19→U5.6≤120, R17 C18→U5.1≤120, R18 C16→U2.6≤120, R19 C17→U4.8≤120, R20 C22→U6.6≤120, R21 C20→U6.2≤120, R22 C23→U6.6≤120, R23 C25→U7.6≤120, R24 C24→U7.1≤120, R25 C29→U9.7≤120, R26 C28→U9.7≤120
- diff_pair: R27 CAN_H/CAN_L, R28 USB_DP/USB_DM
