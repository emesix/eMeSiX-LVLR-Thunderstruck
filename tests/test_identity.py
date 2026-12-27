"""TS-ID-*: provisioning, firmware update, replacement, duplicate identity, calibration retention."""

import random

import pytest

from thunderstruck import identity as idn
from thunderstruck.discovery import UID_BITS, DuplicateUID, SimBus, SimModule, discover


def uid(n: int) -> bytes:
    return n.to_bytes(12, "little")


@pytest.fixture
def registry(tmp_path):
    return idn.SerialRegistry.load(tmp_path / "lc200-register.json")


# --------------------------------------------------------------------------- serials and records
def test_serial_format_roundtrip():
    assert idn.format_serial(12) == "LC200-000012"
    assert idn.parse_serial("LC200-000012") == ("LC200", 12)
    for bad in ("LC200-12", "LC200-000000", "LC200000012", "-000012"):
        with pytest.raises(ValueError):
            idn.parse_serial(bad)


def test_manufacturing_record_roundtrip_and_crc():
    rec = idn.ManufacturingRecord(serial=12, uid=uid(0xABC), hw_rev=(1, 0), mfg_date=20270115)
    blob = rec.pack()
    assert idn.ManufacturingRecord.unpack(blob) == rec
    flipped = bytes([blob[0], blob[1], blob[2], blob[3], blob[4] ^ 1]) + blob[5:]
    with pytest.raises(idn.CorruptRecord):
        idn.ManufacturingRecord.unpack(flipped)


# --------------------------------------------------------------------------- provisioning
def test_provisioning_assigns_incrementing_serials(registry):
    flashes = [idn.ModuleFlash(uid(i)) for i in range(1, 4)]
    serials = [idn.provision_module(f, registry).serial for f in flashes]
    assert serials == [1, 2, 3]
    assert idn.SerialRegistry.load(registry.path).next_serial == 4  # persisted


def test_reprovisioning_same_chip_is_idempotent(registry):
    f = idn.ModuleFlash(uid(7))
    a = idn.provision_module(f, registry)
    b = idn.provision_module(f, registry)
    assert a == b
    assert registry.next_serial == 2


def test_manufacturing_record_is_write_once(registry):
    f = idn.ModuleFlash(uid(7))
    idn.provision_module(f, registry)
    with pytest.raises(idn.FlashProtectionError):
        f.provision(idn.ManufacturingRecord(serial=99, uid=uid(7)))


def test_record_cannot_be_written_to_another_chip():
    f = idn.ModuleFlash(uid(1))
    with pytest.raises(idn.FlashProtectionError):
        f.provision(idn.ManufacturingRecord(serial=5, uid=uid(2)))


def test_serials_are_never_reused(registry):
    idn.provision_module(idn.ModuleFlash(uid(1)), registry)
    idn.provision_module(idn.ModuleFlash(uid(2)), registry)
    registry.by_serial.pop(2)  # module scrapped / removed from the register
    registry.save()
    assert idn.provision_module(idn.ModuleFlash(uid(3)), registry).serial == 3


def test_register_with_reissued_serial_is_rejected(registry):
    registry.by_serial = {1: uid(1).hex(), 2: uid(2).hex()}
    registry.next_serial = 2
    with pytest.raises(idn.DuplicateIdentity):
        registry.save()


def test_register_with_uid_under_two_serials_is_rejected(registry):
    registry.by_serial = {1: uid(1).hex(), 2: uid(1).hex()}
    registry.next_serial = 3
    with pytest.raises(idn.DuplicateIdentity):
        registry.validate()


# --------------------------------------------------------------------------- calibration and firmware update
def _calibrated(registry, n=1):
    f = idn.ModuleFlash(uid(n))
    rec = idn.provision_module(f, registry)
    f.write_calibration(idn.CalibrationRecord(rec.serial, 1, 20270115, (1.002, -0.01, 0.999, 0.003, 1.0, 0.0)))
    return f, rec


def test_firmware_update_preserves_manufacturing_and_calibration(registry):
    f, rec = _calibrated(registry)
    cal = f.read_cal()
    f.firmware_update({0: b"app v1"})
    f.firmware_update({0: b"app v2", 1: b"more"})
    assert f.read_mfg() == rec
    assert f.read_cal() == cal
    assert f.boot_check() == []


def test_firmware_image_touching_reserved_pages_is_rejected(registry):
    f, _ = _calibrated(registry)
    with pytest.raises(idn.FlashProtectionError):
        f.firmware_update({f.cal_page: b"oops"})
    with pytest.raises(idn.FlashProtectionError):
        f.firmware_update({f.mfg_page: b"oops"})


def test_calibration_is_bound_to_serial_and_revision_increases(registry):
    f, rec = _calibrated(registry)
    with pytest.raises(idn.FlashProtectionError):
        f.write_calibration(idn.CalibrationRecord(rec.serial + 1, 2, 20270201))
    with pytest.raises(idn.FlashProtectionError):
        f.write_calibration(idn.CalibrationRecord(rec.serial, 1, 20270201))
    f.write_calibration(idn.CalibrationRecord(rec.serial, 2, 20270201))
    assert f.read_cal().cal_rev == 2


def test_boot_check_detects_copied_and_corrupt_records(registry):
    f, _ = _calibrated(registry)
    clone = idn.ModuleFlash(uid(99), data=dict(f.data))  # flash image copied to another chip
    assert "UID_MISMATCH" in clone.boot_check()
    f.data[f.cal_page] = f.data[f.cal_page][:-1] + b"\0"
    assert "CAL_CORRUPT" in f.boot_check()
    assert idn.ModuleFlash(uid(5)).boot_check() == ["NOT_PROVISIONED"]


# --------------------------------------------------------------------------- instrument registry
def test_module_replacement_keeps_position_and_history(registry):
    ts = idn.Instrument("TS-000001")
    for ch in range(1, 11):
        ts.assign(f"CH{ch:02d}", ch)
    ts.assign("CH04", 12)  # LC200-000004 replaced by LC200-000012
    assert ts.positions["CH04"] == 12
    assert ts.history[-1] == {"seq": 11, "event": "replace", "position": "CH04", "old": 4, "new": 12}


def test_serial_cannot_occupy_two_positions():
    ts = idn.Instrument("TS-000001")
    ts.assign("CH01", 1)
    with pytest.raises(idn.DuplicateIdentity):
        ts.assign("CH02", 1)


def test_move_is_logged():
    ts = idn.Instrument("TS-000001")
    ts.assign("CH01", 1)
    ts.move(1, "CH09")
    assert ts.positions == {"CH09": 1}
    assert ts.history[-1]["event"] == "move"


def test_bus_check_reports_identity_problems(registry):
    for i in range(1, 4):
        idn.provision_module(idn.ModuleFlash(uid(i)), registry)
    ts = idn.Instrument("TS-000001", positions={"CH01": 1, "CH02": 2, "CH03": 3})
    found = [
        idn.Discovered(uid(1), 1, 1),
        idn.Discovered(uid(2), 2, 1),  # same address as module 1
        idn.Discovered(uid(9), 2, 3),  # serial 2 reported by a foreign chip (copied record)
        idn.Discovered(uid(8), 77, 4),  # never provisioned here
    ]
    issues = ts.check(found, registry)
    assert "ADDRESS_CONFLICT 1" in issues
    assert "DUPLICATE_SERIAL LC200-000002" in issues
    assert "UID_MISMATCH LC200-000002" in issues
    assert "UNKNOWN_SERIAL LC200-000077" in issues
    assert "MISSING CH03 LC200-000003" in issues
    assert "UNPLACED LC200-000077" in issues
    clean = [idn.Discovered(uid(i), i, 10 + i) for i in range(1, 4)]
    assert ts.check(clean, registry) == []


# --------------------------------------------------------------------------- RS-485 discovery
@pytest.mark.parametrize("capture", [False, True], ids=["garbled", "dominant-driver"])
def test_discovery_finds_every_module_once(capture):
    rng = random.Random(7)
    mods = [SimModule(rng.getrandbits(UID_BITS)) for _ in range(40)]
    bus = SimBus(mods, capture=capture, rng=random.Random(3))
    table = discover(bus)
    assert sorted(table.values()) == sorted(m.uid for m in mods)
    assert sorted(table) == list(range(1, 41))
    assert bus.transactions < 40 * 40  # well below one search per UID bit per module


def test_discovery_with_uids_sharing_long_prefixes():
    base = 0xDEADBEEF << 64
    mods = [SimModule(base | (1 << k)) for k in range(10)]  # differ only in the low bits
    table = discover(SimBus(mods, capture=True, rng=random.Random(1)))
    assert len(table) == 10


def test_identical_uids_with_nonce_and_no_capture_are_detected():
    mods = [SimModule(0x1234), SimModule(0x1234), SimModule(0x9999)]
    with pytest.raises(DuplicateUID):
        discover(SimBus(mods, nonce=True, capture=False))


def test_identical_uids_without_nonce_are_invisible_on_the_bus(registry):
    """Bit-identical simultaneous replies form one valid frame: the bus cannot see the clone."""
    mods = [SimModule(0x1234), SimModule(0x1234), SimModule(0x9999)]
    table = discover(SimBus(mods, nonce=False))
    assert len(table) == 2  # three modules, two found, no error raised by discovery
    # deterministic backstop: discovered set versus configured instrument
    for i in (1, 2, 3):
        idn.provision_module(idn.ModuleFlash(uid(i)), registry)
    ts = idn.Instrument("TS-000001", positions={"CH01": 1, "CH02": 2, "CH03": 3})
    found = [idn.Discovered(uid(1), 1, 1), idn.Discovered(uid(3), 3, 2)]  # the clone pair reports as one
    assert "MISSING CH02 LC200-000002" in ts.check(found, registry)


def test_duplicate_detection_with_capture_is_probabilistic_not_guaranteed():
    detected = 0
    for seed in range(300):
        mods = [SimModule(0x1234), SimModule(0x1234)]
        try:
            discover(SimBus(mods, nonce=True, capture=True, rng=random.Random(seed)))
        except DuplicateUID:
            detected += 1
    assert 0.5 * 300 < detected < 300  # usually detected, but some runs miss it


def test_addresses_are_independent_of_serial():
    mods = [SimModule(u) for u in (5, 3, 9)]
    table = discover(SimBus(mods))
    assert set(table) == {1, 2, 3}  # assigned in search order, carries no serial or position meaning


def test_calibration_with_valid_crc_but_nan_is_refused(registry):  # A2-05 (AUDIT-002)
    f = idn.ModuleFlash(uid(9))
    mfg = idn.provision_module(f, registry)
    f.write_calibration(idn.CalibrationRecord(mfg.serial, 1, 20261218, (float("nan"), 0, 1, 0, 1, 0)))
    assert f.boot_check() == ["CAL_INVALID"]
    f.write_calibration(idn.CalibrationRecord(mfg.serial, 2, 20261218))
    assert f.boot_check() == []
