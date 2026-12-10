# free-router analysis

units: mil, origin board centre, y up · layers Top, Inner1, Inner2, Bottom · planes {'GND': ['Inner1', 'Inner2']} · fixed C1, C10, C11, C12, C13, C14, C15, C16, C17, C18, C19, C2, C20, C21, C22, C23, C24, C25, C26, C27, C28, C29, C3, C4, C5, C6, C7, C8, C9, D1, D2, D3, D4, D5, D6, J1, J10, J11, J2, J3, J4, J5, J6, J7, J8, J9, JP1, JP2, JP3, L1, R1, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R2, R20, R21, R22, R23, R24, R25, R26, R27, R28, R29, R3, R30, R31, R32, R33, R34, R35, R36, R37, R38, R39, R4, R5, R6, R7, R8, R9, SW1, SW2, SW3, U1, U2, U3, U4, U5, U6, U7, U8, U9, Y1

## Metrics
- placement: 104 parts, 126 routed nets, air-wire crossings **702**, MST 2808.7 mm, RUDY peak 1.59 / overflow 9.44
- global route (estimate): 3627.1 mm, **38 signal vias** (+74 plane fan-out), overflow **0.0** on 0 edges / 0 via cells, pin-access overflow 0.0, failed 0, util peak 1.0
- decaps: 13/28 beyond limit, median 2.88 mm, max 8.16 mm · crystal max 8.65 mm · diff pairs 2, worst skew 0.0 mm

## Issues (crossing 5, congestion 2, crystal 1, pin_escape 5, decap_loop 7)

### XB1 crossing · severity 1.0
- region [-1188.0, -745.0, -118.1, 59.1]
- nets: GPIO_PB9, GPIO_PC10, GPIO_PC11, GPIO_PC12, GPIO_PC13, GPIO_PC14, GPIO_PC15, GPIO_PD2 …
- detail: twisted_pairs=93, bundle=['J12', 'U1']
- blame: J12 0.5: pin order vs U1: 93 twisted air-wire pairs; U1 0.5: pin order vs J12: 93 twisted air-wire pairs
  - move_rotate J12 (-838.0, -695.0) rot 0.0 → (-838.0, -695.0) rot 180.0 (0.0 mm) [crossings -74, wire +2.7 mm, rudy overflow -1.04, routed: wire +47.0 mm]

### XB2 crossing · severity 1.0
- region [-1338.0, -255.9, 226.4, 205.0]
- nets: GPIO_PB0, GPIO_PB1, GPIO_PB10, GPIO_PB11, GPIO_PB14, GPIO_PB2, GPIO_PC5, GPIO_PE10 …
- detail: twisted_pairs=24, bundle=['J11', 'U1']
- blame: J11 0.5: pin order vs U1: 24 twisted air-wire pairs; U1 0.5: pin order vs J11: 24 twisted air-wire pairs

### XB3 crossing · severity 1.0
- region [-275.6, -795.0, 1062.0, 187.0]
- nets: GPIO_PA0, GPIO_PA1, GPIO_PA11, GPIO_PA12, GPIO_PA2, GPIO_PB12, GPIO_PB13, GPIO_PC0 …
- detail: twisted_pairs=23, bundle=['J13', 'U1']
- blame: J13 0.5: pin order vs U1: 23 twisted air-wire pairs; U1 0.5: pin order vs J13: 23 twisted air-wire pairs

### CG1 congestion · severity 0.867
- region [-968.5, -674.8, 881.5, 325.2]
- nets: +3V3, GPIO_PA12, GPIO_PC6, GPIO_PE5, GPIO_PC13, CAN_STB, GPIO_PC15, LIN_RX …
- detail: source=global, peak_util=1.0, mean_util=0.97, cells=124, overflow=8.33, nets_through=74
- blame: U1 (fixed) 0.406: body covers 24% of region; nets through region: +3V3, GPIO_PA12, GPIO_PC6, GPIO_PE5…; J12 0.106: body covers 3% of region; nets through region: +3V3, GPIO_PE5, GPIO_PC13, GPIO_PC15; J13 0.086: body covers 1% of region; nets through region: +3V3, GPIO_PA12, GPIO_PC6; J11 (fixed) 0.053: body covers 6% of region; nets through region: +3V3, GPIO_PE9; U9 (fixed) 0.036: nets through region: LIN_RX, LIN_EN
  - move J13 (612.0, -745.0) rot 0.0 → (662.0, -745.0) rot 0.0 (1.3 mm) [crossings -5, wire +19.2 mm, rudy overflow +0.06, routed: vias +4, wire +24.1 mm]

### XT1 crystal · severity 0.662
- region [-203.4, -805.0, -27.4, -655.3]
- nets: +3V3, +3V3
- detail: dist_mm=8.65, limit_mm=6.35
- blame: Y1 1.0: +3V3 8.7 mm to U1.6, +3V3 7.0 mm to U1.6

### PE1 pin_escape · severity 0.517
- region [-1238.0, -928.5, -438.0, -778.5]
- detail: part=J12, side=S, pins=8, signal_escapes=8, plane_pins=0, blocked_frac=0.34, pressure=0.18
- blame: SW2 (fixed) 1.0: unrelated part inside J12 S escape band

### PE2 pin_escape · severity 0.504
- region [-1388.0, -78.5, -588.0, 71.5]
- detail: part=J11, side=S, pins=8, signal_escapes=8, plane_pins=0, blocked_frac=0.34, pressure=0.18
- blame: J1 (fixed) 1.0: unrelated part inside J11 S escape band

### XB4 crossing · severity 0.5
- region [-383.9, -19.7, 1059.3, 968.5]
- nets: CAN_RX, CAN_STB, CAN_TX
- detail: twisted_pairs=3, bundle=['U1', 'U8']
- blame: U1 0.5: pin order vs U8: 3 twisted air-wire pairs; U8 0.5: pin order vs U1: 3 twisted air-wire pairs

… 12 more issues in report.json

## Recommended bundle (2 moves, jointly legal: True, gain crossings -79, wire +21.9 mm, rudy overflow -0.98, routed: vias +4, wire +71.1 mm)
Picked greedily by issue severity, skipping conflicting, dependent, colliding or not-worth-it moves. Pass `moves` as-is to `analyze --moves` / `pcb_flow_analyze {moves}` / `pcb_flow_apply_moves`.

- XB1 J12: (-838.0, -695.0, 0.0°) → (-838.0, -695.0, 180.0°), 0.0 mm — rotate 180° (untwists air-wires)
- CG1 J13: (612.0, -745.0, 0.0°) → (662.0, -745.0, 0.0°), 1.27 mm — shift out of congested region

```json
[{"ref": "J12", "x": -838.0, "y": -695.0, "rot": 180.0}, {"ref": "J13", "x": 662.0, "y": -745.0, "rot": 0.0}]
```

## Proposed rules (44; accept with `free-router rules accept --ids ...`)
- reserve_channel: R1 [-968.5, -674.8, 881.5, 325.2] ≥888 mil (10 nets); R2 [-1418.5, 525.2, -1168.5, 725.2] ≥96 mil (8 nets)
- orient: R3 J12=[180.0]
- keepout: R4 J11:N band [-1388.0, 238.4, -588.0, 388.4]; R5 J11:S band [-1388.0, -78.5, -588.0, 71.5]; R6 J12:N band [-1238.0, -611.6, -438.0, -461.6]; R7 J12:S band [-1238.0, -928.5, -438.0, -778.5]; R8 J13:N band [212.0, -661.6, 1012.0, -511.6]
- near (36): R9 C11→U1.6≤120, R10 C9→U1.36≤120, R11 C7→U1.37≤120, R12 C13→U3.5≤120, R13 C15→U2.6≤120, R14 C14→U2.7≤120, R15 C22→U6.6≤120, R16 C23→U6.6≤120, R17 C20→U6.2≤120, R18 C25→U7.6≤120, R19 C27→U8.5≤120, R20 C29→U9.7≤120, R21 C28→U9.7≤120, R22 Y1→U1.6≤250, R23 C1→Y1.*≤150, R24 C1→Y1.*≤150, R25 C11→Y1.*≤150, R26 C11→Y1.*≤150, R27 C17→Y1.*≤150, R28 C17→Y1.*≤150 …
