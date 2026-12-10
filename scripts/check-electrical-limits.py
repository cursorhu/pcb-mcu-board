import hashlib
import json
from pathlib import Path


def current_limits(resistance_kohm):
    return {
        'minimum_mA': 25230 / (resistance_kohm * 1.01) ** 1.016,
        'maximum_mA': 22980 / (resistance_kohm * 0.99) ** 0.94,
    }


main_limit = current_limits(68)
dut_limit = current_limits(220)
pullup_power = 16 ** 2 / (1000 * 0.99)
result = {
    'design_sha256': hashlib.sha256(Path('design/board-design.json').read_bytes()).hexdigest(),
    'source_files': ['docs/evidence/tps2553.pdf', 'docs/evidence/c175051.pdf',
                     'docs/evidence/esd1lin24-q1.pdf', 'docs/evidence/c330065.pdf'],
    'main_current_limit': main_limit,
    'dut_current_limit': dut_limit,
    'usb_direct_load_budget_mA': 500 - main_limit['maximum_mA'],
    'lin_master_pullup': {
        'input_max_V': 16, 'resistor_min_ohm': 990,
        'power_upper_bound_W': pullup_power,
        'rating_W_through_70C': 0.75,
        'rating_utilization': pullup_power / 0.75,
        'legacy_250mW_utilization': pullup_power / 0.25,
    },
    'lin_supply_protection': {
        'smbj18ca_clamp_V_at_20_6A': 29.2,
        'C29_rating_V': 50,
        'clamp_to_cap_rating_margin_V': 50 - 29.2,
    },
    'qualification_open': [
        'Measure direct USB loads across voltage, temperature and USB states; CP2102N current table provides typical values.',
        'Measure total input current during concurrent CAN dominant, DUT load and MCU peripheral activity.',
        'Verify USB 500mA descriptor by readback before fitting JP1.',
        'Qualify LIN clamp at the board connector; ESD1LIN24 table provides typical clamping voltage.',
        'Validate buck effective output capacitance, transient response and thermal performance on the final layout.',
    ],
}
checks = {
    'dut_100mA_below_minimum_limit': dut_limit['minimum_mA'] > 100,
    'main_max_below_500mA': main_limit['maximum_mA'] < 500,
    'pullup_below_50percent_rating': pullup_power < 0.75 * 0.5,
    'lin_cap_above_supply_tvs_clamp': 50 > 29.2,
}
result.update(checks=checks, calculated_checks_passed=all(checks.values()))
Path('reports/electrical-limits.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
raise SystemExit(not result['calculated_checks_passed'])
