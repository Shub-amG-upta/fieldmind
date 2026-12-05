"""bench/nd_phone_check.py: the chip -> plan map, thermal parsing across vendors' zone names, the NPU-use check."""
from bench import nd_phone_check as P


def test_plan_maps_each_chip_family():
    assert P.plan({"ro.soc.model": "MT6993", "ro.soc.manufacturer": "Mediatek"})["model"].endswith("mt6993.litertlm")
    t = P.plan({"ro.soc.model": "Tensor G5", "ro.soc.manufacturer": "Google"})
    assert t["backend"] == "google_tensor" and "Tensor_G5" in t["model"] and "8-bit" in t["note"]
    assert P.plan({"ro.soc.model": "Tensor G4", "ro.soc.manufacturer": "Google"})["model"] is None
    m = P.plan({"ro.soc.model": "MT6897", "ro.soc.manufacturer": "Mediatek"})
    assert m["model"] is None and "8.7" in m["note"]
    assert P.plan({"ro.soc.model": "SM8650", "ro.soc.manufacturer": "QTI"})["vendor"] == "qualcomm"
    assert P.plan({"ro.soc.model": "SM7435", "ro.soc.manufacturer": "QTI"})["backend"] is None


def test_temps_reads_vendor_zone_names():
    z = P.parse_zones("BIG 66000\nTPU 70500\nbattery 30\nsoc_max 58\nbogus -273000\ncpu_big0 63000\n")
    assert dict(z)["soc_max"] == 58.0 and dict(z)["BIG"] == 66.0
    t = P.temps(z)
    assert t["max_c"] == 70.5 and t["cpu_max_c"] == 66.0          # Pixel-style "BIG" counts as a CPU zone


def test_npu_used_needs_the_backend_line_and_no_dispatch_failure():
    assert P.npu_used("... backend=npu(/x) loaded ...", "npu")
    assert not P.npu_used("... backend=npu(/x) ... Failed to initialize Dispatch API", "npu")
    assert P.npu_used("backend=google_tensor loaded", "google_tensor") and not P.npu_used("backend=npu(/x)", "google_tensor")


HAL = """Cached temperatures:
\tTemperature{mValue=84.007, mType=0, mName=CPU, mStatus=0}
\tTemperature{mValue=82.296, mType=9, mName=NPU, mStatus=0}
HAL Ready: true
Current temperatures from HAL:
\tTemperature{mValue=39.672, mType=0, mName=CPU, mStatus=0}
\tTemperature{mValue=39.059, mType=9, mName=NPU, mStatus=0}
\tTemperature{mValue=32.9, mType=2, mName=BATTERY, mStatus=0}
Current cooling devices from HAL:
\tCoolingDevice{mValue=0, mType=2, mName=battery}
"""


def test_hal_temps_reads_only_the_live_block():
    z = P.hal_temps(HAL)
    assert z == [("CPU", 39.672), ("NPU", 39.059), ("BATTERY", 32.9)]
    t = P.temps(z)
    assert t["cpu_max_c"] == 39.672 and t["npu_max_c"] == 39.059
