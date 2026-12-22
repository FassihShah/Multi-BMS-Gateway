"""Driver registration. Adding a profile changes this mapping, not the core."""

from .base import BatteryDriver
from .synthetic_a import SyntheticADriver
from .synthetic_b import SyntheticBDriver

BATTERY_DRIVERS: dict[str, BatteryDriver] = {
    driver.profile_id: driver for driver in (SyntheticADriver(), SyntheticBDriver())
}
