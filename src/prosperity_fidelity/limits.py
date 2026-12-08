"""Position limits of IMC Prosperity 4 products.

They are passed to the backtester explicitly so a comparison does not depend on the limits table
of whichever backtester version is installed (prosperity4btest 5.0.0 falls back to 50 for every
round 0-4 product).

Rounds 1-4 are confirmed by official runs that reached exactly these positions (+/-80 on
ASH_COATED_OSMIUM and INTARIAN_PEPPER_ROOT, +/-200 on HYDROGEL_PACK and VELVETFRUIT_EXTRACT,
+/-300 on the VEV vouchers). Round 0 and round 5 come from the prosperity4btest tables.
"""

from __future__ import annotations

_ROUND_5_FAMILIES = {
    "GALAXY_SOUNDS": ["DARK_MATTER", "BLACK_HOLES", "PLANETARY_RINGS", "SOLAR_WINDS", "SOLAR_FLAMES"],
    "SLEEP_POD": ["SUEDE", "LAMB_WOOL", "POLYESTER", "NYLON", "COTTON"],
    "MICROCHIP": ["CIRCLE", "OVAL", "SQUARE", "RECTANGLE", "TRIANGLE"],
    "PEBBLES": ["XS", "S", "M", "L", "XL"],
    "ROBOT": ["VACUUMING", "MOPPING", "DISHES", "LAUNDRY", "IRONING"],
    "UV_VISOR": ["YELLOW", "AMBER", "ORANGE", "RED", "MAGENTA"],
    "TRANSLATOR": ["SPACE_GRAY", "ASTRO_BLACK", "ECLIPSE_CHARCOAL", "GRAPHITE_MIST", "VOID_BLUE"],
    "PANEL": ["1X2", "2X2", "1X4", "2X4", "4X4"],
    "OXYGEN_SHAKE": ["MORNING_BREATH", "EVENING_BREATH", "MINT", "CHOCOLATE", "GARLIC"],
    "SNACKPACK": ["CHOCOLATE", "VANILLA", "PISTACHIO", "STRAWBERRY", "RASPBERRY"],
}

POSITION_LIMITS: dict[str, int] = {
    # Round 0 (tutorial)
    "EMERALDS": 80,
    "TOMATOES": 80,
    # Rounds 1-2
    "ASH_COATED_OSMIUM": 80,
    "INTARIAN_PEPPER_ROOT": 80,
    # Rounds 3-4
    "HYDROGEL_PACK": 200,
    "VELVETFRUIT_EXTRACT": 200,
    **{f"VEV_{strike}": 300 for strike in (4000, 4500, 5000, 5100, 5200, 5300, 5400, 5500, 6000, 6500)},
    # Round 5
    **{f"{family}_{variant}": 10 for family, variants in _ROUND_5_FAMILIES.items() for variant in variants},
}


def limits_for(products: list[str], overrides: dict[str, int] | None = None) -> dict[str, int]:
    """Limits for the given products. Unknown products are left out, so the backtester default applies."""
    limits = {p: POSITION_LIMITS[p] for p in products if p in POSITION_LIMITS}
    limits.update(overrides or {})
    return limits
