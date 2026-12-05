"""M9-S123 readings (bench/nd_s123.py)."""
from bench import nd_s123 as S

H = {"LITE": "holds", "MEDIUM": "holds", "VERY_HARD": "holds"}


def test_phone_reading():
    assert S.phone_reading(H, "holds") == "holds everywhere"
    assert S.phone_reading(H | {"VERY_HARD": "varies"}, "holds") == "varies under two processes only"
    assert S.phone_reading(H | {"VERY_HARD": "varies"}, "varies") == "varies in one process"
    assert S.phone_reading(H | {"MEDIUM": "varies"}, "holds") == "varies in one process"
    assert S.phone_reading(H | {"LITE": "invalid"}, "holds").startswith("no reading")
    assert S.phone_reading(H, "fails") == "fails (no text change)"


def test_cross_vendor():
    assert S.cross_vendor({"x300": "holds everywhere", "pixel": "holds everywhere"}) == "LiteRT varies only on the Qualcomm NPU"
    assert S.cross_vendor({"x300": "holds everywhere", "pixel": "varies under two processes only"}) == \
        "LiteRT varies across vendors under two processes"
    assert S.cross_vendor({"x300": "varies under two processes only", "pixel": "varies in one process"}) == \
        "LiteRT varies across vendors"
    # a phone with no NPU path or a short file does not count; none left -> no reading
    assert S.cross_vendor({"x300": "holds everywhere", "pixel": "NPU not reachable on this phone"}) == \
        "LiteRT varies only on the Qualcomm NPU"
    assert S.cross_vendor({"pixel": "no reading (a file is short or missing)"}).startswith("no reading")


def test_file_validity_threshold():
    assert S.file_ok([{}] * 285, 300) and not S.file_ok([{}] * 284, 300)
