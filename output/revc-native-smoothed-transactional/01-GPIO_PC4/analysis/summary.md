# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.76
- global route (estimate): 2418.1 mm, **75 signal vias** (+76 plane fan-out), overflow **0.45** on 1 edges / 0 via cells, pin-access overflow 0.07, failed 0, util peak 1.32
- routing: 2800.7 mm, **220 vias** (159 signal, 61 plane fan-out, 0 stitching), unrouted **21**, dangling 2, detour p50/p90 1.37/2.24, copper util peak 2.22
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 126.5 mm (critical 32.1), split crossings 0 (critical 0), slot crossings 82, layer changes without return path **4**/9, stubs 0 (0 mm), via stubs 6, diff layer mismatch 9.9 mm

## Issues (unrouted 21, si_reference 34, congestion 7, crossing 4, pin_escape 6, detour 12, si_return_path 3, decap_loop 6, dangling_copper 2, plane_net_traces 1, si_diffpair 2, si_via_stub 3, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-480.1, -286.3, -380.1, -186.3]
- nets: SWO_JTDO
- detail: from=J1.6, to=U1.90, gap_mm=8.74
- blame: J1 0.5: J1.6 not connected; U1 0.5: U1.90 not connected

### UR2 unrouted · severity 1.0
- region [-572.1, -128.8, -472.1, -28.8]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=R14.1, gap_mm=22.48
- blame: JP1 0.5: JP1.1 not connected; R14 0.5: R14.1 not connected

### UR3 unrouted · severity 1.0
- region [-584.9, -157.2, -484.9, -57.2]
- nets: USB_ACTIVE
- detail: from=JP1.1, to=U2.11, gap_mm=20.89
- blame: JP1 0.5: JP1.1 not connected; U2 0.5: U2.11 not connected

### UR4 unrouted · severity 1.0
- region [147.4, -480.5, 247.4, -380.5]
- nets: JNTRST
- detail: from=U1.91, to=J12.29, gap_mm=29.54
- blame: U1 0.5: U1.91 not connected; J12 0.5: J12.29 not connected

### UR5 unrouted · severity 1.0
- region [-456.4, 181.3, -356.4, 281.3]
- nets: USB_VBUS_SENSE
- detail: from=R11.2, to=U2.8, gap_mm=3.19
- blame: R11 0.5: R11.2 not connected; U2 0.5: U2.8 not connected

### UR6 unrouted · severity 1.0
- region [202.0, -336.5, 302.0, -236.5]
- nets: DUT_FAULT_N
- detail: from=U7.4, to=R22.1, gap_mm=5.59
- blame: U7 0.5: U7.4 not connected; R22 0.5: R22.1 not connected

### UR7 unrouted · severity 1.0
- region [181.2, 53.4, 281.2, 153.4]
- nets: LIN_EN
- detail: from=R25.1, to=U1.57, gap_mm=8.49
- blame: R25 0.5: R25.1 not connected; U1 0.5: U1.57 not connected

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
- region [496.2, -473.2, 596.2, -373.2]
- nets: SPI_CS0_MCU
- detail: from=R31.1, to=U1.26, gap_mm=13.43
- blame: R31 0.5: R31.1 not connected; U1 0.5: U1.26 not connected

### UR12 unrouted · severity 1.0
- region [-502.8, -266.5, -402.8, -166.5]
- nets: I2C_SCL
- detail: from=R37.2, to=U1.93, gap_mm=7.76
- blame: R37 0.5: R37.2 not connected; U1 0.5: U1.93 not connected

… 91 more issues in report.json

## Proposed rules (27; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-934.3, -487.4, 465.7, 212.6] ≥816 mil (10 nets); R3 [-734.3, -87.4, 15.7, 512.6] ≥420 mil (10 nets); R4 [315.7, -637.4, 715.7, -87.4] ≥252 mil (10 nets); R5 [515.7, 262.6, 865.7, 512.6] ≥168 mil (10 nets); R6 [-384.3, 462.6, -84.3, 662.6] ≥144 mil (10 nets); R7 [-234.3, -637.4, 15.7, -337.4] ≥168 mil (10 nets)
- keepout: R8 J3:E band [-699.8, 228.8, -549.8, 503.6]; R9 U1:W band [-478.8, -324.8, -328.8, 167.3]; R10 U1:N band [-246.0, 250.1, 246.0, 400.1]; R11 U1:E band [328.8, -324.8, 478.8, 167.3]; R12 J11:S band [-650.0, 437.8, 650.0, 587.8]; R13 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R14 C13→U5.1≤120, R15 C19→U5.6≤120, R16 C18→U5.1≤120, R17 C16→U2.6≤120, R18 C17→U4.8≤120, R19 C22→U6.6≤120, R20 C20→U6.2≤120, R21 C23→U6.6≤120, R22 C25→U7.6≤120, R23 C24→U7.1≤120, R24 C29→U9.7≤120, R25 C28→U9.7≤120
- diff_pair: R26 CAN_H/CAN_L, R27 USB_DP/USB_DM
