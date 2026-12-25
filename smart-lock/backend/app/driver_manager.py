import os
from typing import Optional
from app.serial_driver import SerialDriver

_driver: Optional[SerialDriver] = None


def init_driver() -> SerialDriver:
    global _driver
    mode = os.environ.get("DEVICE_MODE", "mock").lower()
    if mode == "hardware":
        from app.hardware_driver import HardwareDriver
        _driver = HardwareDriver()
    else:
        from app.mock_driver import MockDriver
        driver = MockDriver()
        driver.connect("MOCK")
        _driver = driver
    return _driver


def get_driver() -> Optional[SerialDriver]:
    global _driver
    if _driver is None:
        return init_driver()
    return _driver
