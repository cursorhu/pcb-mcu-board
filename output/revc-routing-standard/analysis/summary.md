# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, D7, J1, J11, J12, J13, J3, J5, J7, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R40, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 100 parts, 127 routed nets, air-wire crossings **756**, MST 1839.4 mm, RUDY peak 1.78 / overflow 22.32
- routing: 2840.3 mm, **242 vias** (183 signal, 59 plane fan-out, 0 stitching), unrouted **8**, dangling 0, detour p50/p90 1.28/2.36, copper util peak 2.05
- decaps: 12/28 beyond limit, median 2.82 mm, max 7.93 mm · crystal max 3.06 mm · diff pairs 2, worst skew 0.0 mm
- signal integrity (9 critical nets): no reference 171.0 mm (critical 13.3), split crossings 0 (critical 0), slot crossings 123, layer changes without return path **4**/7, stubs 0 (0 mm), via stubs 5, diff layer mismatch 9.2 mm

## Issues (unrouted 8, congestion 6, crossing 4, pin_escape 6, detour 12, si_return_path 1, si_reference 50, decap_loop 6, plane_net_traces 1, si_via_stub 2, si_diffpair 2, diffpair 2)

### UR1 unrouted · severity 1.0
- region [-455.1, -168.2, -355.1, -68.2]
- nets: JTDI
- detail: from=J1.8, to=U1.78, gap_mm=13.03
- blame: J1 0.5: J1.8 not connected; U1 0.5: U1.78 not connected

### UR2 unrouted · severity 1.0
- region [-505.1, -158.3, -405.1, -58.3]
- nets: SWCLK_TCK
- detail: from=J1.4, to=U1.77, gap_mm=14.64
- blame: J1 0.5: J1.4 not connected; U1 0.5: U1.77 not connected

### UR3 unrouted · severity 1.0
- region [-402.6, 261.6, -302.6, 361.6]
- nets: GPIO_PD2
- detail: from=U1.84, to=J11.24, gap_mm=16.01
- blame: U1 0.5: U1.84 not connected; J11 0.5: J11.24 not connected

### UR4 unrouted · severity 1.0
- region [-502.6, 360.8, -402.6, 460.8]
- nets: GPIO_PC10
- detail: from=U1.79, to=J11.27, gap_mm=17.55
- blame: U1 0.5: U1.79 not connected; J11 0.5: J11.27 not connected

### UR5 unrouted · severity 1.0
- region [402.6, 241.9, 502.6, 341.9]
- nets: GPIO_PE9
- detail: from=U1.40, to=J11.4, gap_mm=18.42
- blame: U1 0.5: U1.40 not connected; J11 0.5: J11.4 not connected

### UR6 unrouted · severity 1.0
- region [102.6, 222.2, 202.6, 322.2]
- nets: GPIO_PE7
- detail: from=U1.38, to=J11.16, gap_mm=19.44
- blame: U1 0.5: U1.38 not connected; J11 0.5: J11.16 not connected

### UR7 unrouted · severity 1.0
- region [352.6, -450.2, 452.6, -350.2]
- nets: GPIO_PB1
- detail: from=U1.33, to=J12.26, gap_mm=12.36
- blame: U1 0.5: U1.33 not connected; J12 0.5: J12.26 not connected

### UR8 unrouted · severity 1.0
- region [302.6, -460.1, 402.6, -360.1]
- nets: GPIO_PB0
- detail: from=U1.32, to=J12.24, gap_mm=11.09
- blame: U1 0.5: U1.32 not connected; J12 0.5: J12.24 not connected

### CG1 congestion · severity 1.0
- region [-384.3, -287.4, 565.7, 512.6]
- nets: +3V3, GND, MCU_CON_RX, LIN_RX, MCU_CON_TX, NRST, SYS_FAULT_N, LIN_EN …
- detail: source=routed, peak_util=1.52, mean_util=0.89, cells=81, overflow=23.55, nets_through=56, vias_in_region=74
- blame: U1 (fixed) 0.291: body covers 46% of region; nets through region: +3V3, GND, MCU_CON_RX, LIN_RX…; U4 (fixed) 0.056: body covers 3% of region; nets through region: +3V3, GND, MCU_CON_RX, MCU_CON_TX; U9 (fixed) 0.04: body covers 4% of region; nets through region: GND, LIN_RX, LIN_EN; U8 (fixed) 0.034: body covers 7% of region; nets through region: +3V3, GND, +5V_SYS; SW2 (fixed) 0.026: body covers 4% of region; nets through region: +3V3, BOOT0

### CG2 congestion · severity 1.0
- region [-834.3, -537.4, 265.7, -87.4]
- nets: +3V3, I2C_SDA, JNTRST, NRST, +5V_SYS, UART_TX_MCU, UART_RTS, GND …
- detail: source=routed, peak_util=1.51, mean_util=0.95, cells=54, overflow=19.04, nets_through=51, vias_in_region=45
- blame: U1 (fixed) 0.288: body covers 41% of region; nets through region: +3V3, I2C_SDA, JNTRST, NRST…; J1 (fixed) 0.094: body covers 16% of region; nets through region: +3V3, NRST, GND, SWO_JTDO; J13 (fixed) 0.074: body covers 6% of region; nets through region: I2C_SDA, UART_RTS, GND, I2C_SCL; R38 (fixed) 0.032: body covers 1% of region; nets through region: +3V3, I2C_SDA; R6 (fixed) 0.03: body covers 1% of region; nets through region: +3V3, JNTRST

### CG3 congestion · severity 1.0
- region [-884.3, -137.4, -534.3, 162.6]
- nets: +3V3, +5V_SYS, GND, MCU_CON_TX, SYS_FAULT_N, UART_CTS_MCU, SWDIO_TMS, GPIO_PB9 …
- detail: source=routed, peak_util=2.05, mean_util=1.1, cells=16, overflow=7.99, nets_through=16, vias_in_region=15
- blame: J13 (fixed) 0.123: body covers 23% of region; nets through region: GND, SPI_MOSI, SPI_SCK; U5 (fixed) 0.111: body covers 20% of region; nets through region: +5V_SYS, GND, SYS_FAULT_N; U1 (fixed) 0.107: nets through region: +3V3, GND, MCU_CON_TX, SYS_FAULT_N…; C19 (fixed) 0.06: body covers 12% of region; nets through region: +5V_SYS, GND; R15 (fixed) 0.049: body covers 6% of region; nets through region: GND, MCU_CON_TX

### CG4 congestion · severity 1.0
- region [-484.3, -337.4, -284.3, 212.6]
- nets: +3V3, UART_RTS_MCU, JTDI, UART_RX_MCU, +5V_SYS, SWCLK_TCK, SWDIO_TMS, UART_CTS_MCU …
- detail: source=rudy, peak_util=1.78, mean_util=0.93, cells=20, overflow=6.54, nets_through=41
- blame: U1 (fixed) 0.262: body covers 22% of region; nets through region: +3V3, UART_RTS_MCU, JTDI, UART_RX_MCU…; J1 (fixed) 0.14: body covers 12% of region; nets through region: +3V3, JTDI, SWCLK_TCK, SWDIO_TMS…; L1 (fixed) 0.085: body covers 23% of region; nets through region: +3V3; R35 (fixed) 0.051: body covers 6% of region; nets through region: UART_RTS_MCU; U4 (fixed) 0.049: body covers 13% of region; nets through region: +3V3

… 88 more issues in report.json

## Proposed rules (27; accept with `free-router rules accept --ids ...`)
- plane_fanout: R1 GND→Inner1/Inner2
- reserve_channel: R2 [-384.3, -287.4, 565.7, 512.6] ≥672 mil (10 nets); R3 [-834.3, -537.4, 265.7, -87.4] ≥612 mil (10 nets); R4 [-784.3, 62.6, -384.3, 612.6] ≥252 mil (10 nets); R5 [-884.3, -137.4, -534.3, 162.6] ≥192 mil (10 nets); R6 [-734.3, 612.6, -534.3, 762.6] ≥48 mil (4 nets); R7 [-484.3, -337.4, -284.3, 212.6] ≥492 mil (10 nets)
- keepout: R8 J3:E band [-699.8, 228.8, -549.8, 503.6]; R9 U1:W band [-478.8, -324.8, -328.8, 167.3]; R10 U1:N band [-246.0, 250.1, 246.0, 400.1]; R11 U1:E band [328.8, -324.8, 478.8, 167.3]; R12 J11:S band [-650.0, 437.8, 650.0, 587.8]; R13 J12:N band [-650.0, -587.8, 650.0, -437.8]
- near (12): R14 C13→U5.1≤120, R15 C19→U5.6≤120, R16 C18→U5.1≤120, R17 C16→U2.6≤120, R18 C17→U4.8≤120, R19 C22→U6.6≤120, R20 C20→U6.2≤120, R21 C23→U6.6≤120, R22 C25→U7.6≤120, R23 C24→U7.1≤120, R24 C29→U9.7≤120, R25 C28→U9.7≤120
- diff_pair: R26 CAN_H/CAN_L, R27 USB_DP/USB_DM
