# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, J1, J10, J11, J2, J3, J4, J5, J6, J7, J8, J9, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 104 parts, 126 routed nets, air-wire crossings **1165**, MST 4328.2 mm, RUDY peak 1.69 / overflow 2.66
- global route (estimate): 5118.1 mm, **83 signal vias** (+74 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- routing: 2016.9 mm, **191 vias** (119 signal, 69 plane fan-out, 3 stitching), unrouted **57**, dangling 0, detour p50/p90 1.12/1.44, copper util peak 1.79
- decaps: 13/28 beyond limit, median 2.88 mm, max 8.16 mm · crystal max 8.65 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 0.0 mm (critical 0.0), split crossings 0 (critical 0), slot crossings 0, layer changes without return path **3**/9, stubs 0 (0 mm), via stubs 0, diff layer mismatch 4.4 mm

## Issues (unrouted 57, crossing 5, congestion 9, crystal 1, decap_loop 7, si_return_path 2, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-1560.3, -1409.5, -1460.3, -1309.5]
- nets: +3V3
- detail: from=SW2.1, to=J11.2, gap_mm=33.6
- blame: SW2 0.5: SW2.1 not connected; J11 0.5: J11.2 not connected

### UR2 unrouted · severity 1.0
- region [-927.4, -1409.5, -827.4, -1309.5]
- nets: +3V3
- detail: from=SW2.2, to=J12.2, gap_mm=24.89
- blame: SW2 0.5: SW2.2 not connected; J12 0.5: J12.2 not connected

### UR3 unrouted · severity 1.0
- region [14.7, -1342.5, 114.7, -1242.5]
- nets: +3V3
- detail: from=R4.1, to=J13.2, gap_mm=28.22
- blame: R4 0.5: R4.1 not connected; J13 0.5: J13.2 not connected

### UR4 unrouted · severity 1.0
- region [-255.9, -1130.9, -155.9, -1030.9]
- nets: GPIO_PE1
- detail: from=U1.98, to=J12.20, gap_mm=39.94
- blame: U1 0.5: U1.98 not connected; J12 0.5: J12.20 not connected

### UR5 unrouted · severity 1.0
- region [-255.9, -1171.0, -155.9, -1071.0]
- nets: GPIO_PE0
- detail: from=U1.97, to=J12.19, gap_mm=42.91
- blame: U1 0.5: U1.97 not connected; J12 0.5: J12.19 not connected

### UR6 unrouted · severity 1.0
- region [-305.9, -1111.2, -205.9, -1011.2]
- nets: GPIO_PB9
- detail: from=U1.96, to=J12.18, gap_mm=40.43
- blame: U1 0.5: U1.96 not connected; J12 0.5: J12.18 not connected

### UR7 unrouted · severity 1.0
- region [-305.9, -1092.3, -205.9, -992.3]
- nets: GPIO_PD7
- detail: from=U1.89, to=J12.17, gap_mm=46.41
- blame: U1 0.5: U1.89 not connected; J12 0.5: J12.17 not connected

### UR8 unrouted · severity 1.0
- region [-355.9, -993.1, -255.9, -893.1]
- nets: GPIO_PD2
- detail: from=U1.84, to=J12.16, gap_mm=46.08
- blame: U1 0.5: U1.84 not connected; J12 0.5: J12.16 not connected

### UR9 unrouted · severity 1.0
- region [-355.9, -1013.5, -255.9, -913.5]
- nets: GPIO_PC12
- detail: from=U1.81, to=J12.15, gap_mm=50.11
- blame: U1 0.5: U1.81 not connected; J12 0.5: J12.15 not connected

### UR10 unrouted · severity 1.0
- region [-405.9, -953.7, -305.9, -853.7]
- nets: GPIO_PC11
- detail: from=U1.80, to=J12.14, gap_mm=47.93
- blame: U1 0.5: U1.80 not connected; J12 0.5: J12.14 not connected

### UR11 unrouted · severity 1.0
- region [-405.9, -993.9, -305.9, -893.9]
- nets: GPIO_PC10
- detail: from=U1.79, to=J12.13, gap_mm=50.97
- blame: U1 0.5: U1.79 not connected; J12 0.5: J12.13 not connected

### UR12 unrouted · severity 1.0
- region [213.1, -879.9, 313.1, -779.9]
- nets: GPIO_PA12
- detail: from=U1.73, to=J13.16, gap_mm=58.46
- blame: U1 0.5: U1.73 not connected; J13 0.5: J13.16 not connected

### UR13 unrouted · severity 1.0
- region [222.9, -929.9, 322.9, -829.9]
- nets: GPIO_PA11
- detail: from=U1.72, to=J13.15, gap_mm=60.49
- blame: U1 0.5: U1.72 not connected; J13 0.5: J13.15 not connected

### UR14 unrouted · severity 1.0
- region [362.2, -879.9, 462.2, -779.9]
- nets: GPIO_PC9
- detail: from=U1.68, to=J13.20, gap_mm=59.71
- blame: U1 0.5: U1.68 not connected; J13 0.5: J13.20 not connected

### UR15 unrouted · severity 1.0
- region [372.1, -929.9, 472.1, -829.9]
- nets: GPIO_PC8
- detail: from=U1.67, to=J13.19, gap_mm=61.68
- blame: U1 0.5: U1.67 not connected; J13 0.5: J13.19 not connected

… 70 more issues in report.json

## Proposed rules (45; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-668.5, -524.8, -418.5, -174.8] ≥108 mil (9 nets); R2 [231.5, -424.8, 381.5, -224.8] ≥84 mil (7 nets); R3 [-368.5, 275.2, -118.5, 375.2] ≥72 mil (6 nets); R4 [-668.5, -1174.8, -168.5, -374.8] ≥288 mil (10 nets); R5 [-568.5, -324.8, -318.5, -24.8] ≥300 mil (10 nets); R6 [-1418.5, 525.2, -1168.5, 725.2] ≥96 mil (8 nets); R7 [-468.5, 25.2, -318.5, 175.2] ≥132 mil (10 nets)
- near (36): R8 C11→U1.6≤120, R9 C9→U1.36≤120, R10 C7→U1.37≤120, R11 C13→U3.5≤120, R12 C15→U2.6≤120, R13 C14→U2.7≤120, R14 C22→U6.6≤120, R15 C23→U6.6≤120, R16 C20→U6.2≤120, R17 C25→U7.6≤120, R18 C27→U8.5≤120, R19 C29→U9.7≤120, R20 C28→U9.7≤120, R21 Y1→U1.6≤250, R22 C1→Y1.*≤150, R23 C1→Y1.*≤150, R24 C11→Y1.*≤150, R25 C11→Y1.*≤150, R26 C17→Y1.*≤150, R27 C17→Y1.*≤150 …
- diff_pair: R44 CAN_H/CAN_L, R45 USB_DP/USB_DM
