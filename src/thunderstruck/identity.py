"""LC200 identification and manufacturing registry - reference model for firmware/tooling (ADR-0008).

Three identities, deliberately independent:
  STM32 UID      96-bit, immutable, secondary identity (detects copied records)
  serial number  LC200-000012, assigned once at provisioning, primary identity, owns the calibration
  position       CH04, logical, configured in the instrument; RS-485 address is a fourth, volatile value

The flash layout, record format and rules here are the executable specification the STM32 firmware and
the provisioning tool must match (byte layout little-endian).
"""

import json
import math
import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path

PRODUCT = "LC200"
SERIAL_DIGITS = 6

# --------------------------------------------------------------------------- serial numbers


def format_serial(n: int, product: str = PRODUCT) -> str:
    if not 1 <= n < 10**SERIAL_DIGITS:
        raise ValueError(f"serial out of range: {n}")
    return f"{product}-{n:0{SERIAL_DIGITS}d}"


def parse_serial(text: str) -> tuple[str, int]:
    product, _, num = text.partition("-")
    if not product or len(num) != SERIAL_DIGITS or not num.isdigit() or int(num) == 0:
        raise ValueError(f"invalid serial: {text!r}")
    return product, int(num)


# --------------------------------------------------------------------------- records

MFG_MAGIC = b"EMXM"
CAL_MAGIC = b"EMXC"
_MFG = struct.Struct("<4sH8sIBBI12sHI")  # magic, version, product, serial, hw maj, hw min, date, uid, cal rev, cal date
_CAL = struct.Struct("<4sHIHI6f")  # magic, version, serial, cal rev, cal date, gains/offsets (I, V, NTC)
RECORD_VERSION = 1


class CorruptRecord(ValueError):
    pass


def _seal(payload: bytes) -> bytes:
    return payload + struct.pack("<I", zlib.crc32(payload))


def _open(blob: bytes, size: int) -> bytes:
    if len(blob) < size + 4:
        raise CorruptRecord("record truncated")
    payload, (crc,) = blob[:size], struct.unpack("<I", blob[size : size + 4])
    if zlib.crc32(payload) != crc:
        raise CorruptRecord("CRC32 mismatch")
    return payload


@dataclass(frozen=True)
class ManufacturingRecord:
    serial: int
    uid: bytes  # 12 bytes
    hw_rev: tuple[int, int] = (1, 0)
    mfg_date: int = 20270115  # YYYYMMDD
    cal_rev: int = 0
    cal_date: int = 0
    product: str = PRODUCT

    def pack(self) -> bytes:
        if len(self.uid) != 12:
            raise ValueError("STM32 UID is 96 bit")
        return _seal(
            _MFG.pack(
                MFG_MAGIC,
                RECORD_VERSION,
                self.product.encode().ljust(8, b"\0"),
                self.serial,
                *self.hw_rev,
                self.mfg_date,
                self.uid,
                self.cal_rev,
                self.cal_date,
            )
        )

    @classmethod
    def unpack(cls, blob: bytes) -> "ManufacturingRecord":
        magic, ver, prod, serial, hmaj, hmin, date, uid, crev, cdate = _MFG.unpack(_open(blob, _MFG.size))
        if magic != MFG_MAGIC or ver != RECORD_VERSION:
            raise CorruptRecord("bad magic/version")
        return cls(serial, uid, (hmaj, hmin), date, crev, cdate, prod.rstrip(b"\0").decode())

    @property
    def serial_text(self) -> str:
        return format_serial(self.serial, self.product)


@dataclass(frozen=True)
class CalibrationRecord:
    serial: int  # calibration belongs to the serial number, never to a position
    cal_rev: int
    cal_date: int
    coeffs: tuple[float, float, float, float, float, float] = (1.0, 0.0, 1.0, 0.0, 1.0, 0.0)

    def pack(self) -> bytes:
        return _seal(_CAL.pack(CAL_MAGIC, RECORD_VERSION, self.serial, self.cal_rev, self.cal_date, *self.coeffs))

    @classmethod
    def unpack(cls, blob: bytes) -> "CalibrationRecord":
        magic, ver, serial, rev, date, *c = _CAL.unpack(_open(blob, _CAL.size))
        if magic != CAL_MAGIC or ver != RECORD_VERSION:
            raise CorruptRecord("bad magic/version")
        return cls(serial, rev, date, tuple(c))


# --------------------------------------------------------------------------- flash model

PAGE = 2048  # STM32C0/G0 flash page size (VERIFY per selected part)


class FlashProtectionError(RuntimeError):
    pass


@dataclass
class ModuleFlash:
    """Flash of one module: application region + two reserved pages at the top.

    MFG page: write-once (manufacturing record). CAL page: rewritable only via the calibration command,
    which must present a record for the module's own serial. Firmware updates may only touch the app region.
    """

    uid: bytes
    pages: int = 32
    data: dict[int, bytes] = field(default_factory=dict)

    @property
    def mfg_page(self) -> int:
        return self.pages - 1

    @property
    def cal_page(self) -> int:
        return self.pages - 2

    def _write(self, page: int, blob: bytes) -> None:
        if len(blob) > PAGE:
            raise ValueError("blob larger than a page")
        self.data[page] = blob

    def read_mfg(self) -> ManufacturingRecord | None:
        blob = self.data.get(self.mfg_page)
        return None if blob is None else ManufacturingRecord.unpack(blob)

    def read_cal(self) -> CalibrationRecord | None:
        blob = self.data.get(self.cal_page)
        return None if blob is None else CalibrationRecord.unpack(blob)

    def provision(self, rec: ManufacturingRecord) -> None:
        if self.mfg_page in self.data:
            raise FlashProtectionError("manufacturing record is write-once")
        if rec.uid != self.uid:
            raise FlashProtectionError("record UID does not match this chip")
        self._write(self.mfg_page, rec.pack())

    def write_calibration(self, cal: CalibrationRecord) -> None:
        mfg = self.read_mfg()
        if mfg is None:
            raise FlashProtectionError("not provisioned")
        if cal.serial != mfg.serial:
            raise FlashProtectionError("calibration belongs to another serial")
        old = self.read_cal()
        if old is not None and cal.cal_rev <= old.cal_rev:
            raise FlashProtectionError("calibration revision must increase")
        self._write(self.cal_page, cal.pack())

    def firmware_update(self, image: dict[int, bytes]) -> None:
        """Write an application image {page: bytes}; reserved pages are rejected, never erased."""
        if any(p >= self.cal_page for p in image):
            raise FlashProtectionError("image overlaps reserved pages")
        for p in range(self.cal_page):
            self.data.pop(p, None)  # mass-erase of the application region only
        for p, blob in image.items():
            self._write(p, blob)

    def boot_check(self) -> list[str]:
        """Faults the firmware reports at boot (module stays OFF if any)."""
        faults = []
        try:
            mfg = self.read_mfg()
        except CorruptRecord:
            return ["MFG_CORRUPT"]
        if mfg is None:
            return ["NOT_PROVISIONED"]
        if mfg.uid != self.uid:
            faults.append("UID_MISMATCH")  # record copied from another module
        try:
            cal = self.read_cal()
        except CorruptRecord:
            cal, faults = None, [*faults, "CAL_CORRUPT"]
        if cal is None and "CAL_CORRUPT" not in faults:
            faults.append("NOT_CALIBRATED")
        elif cal is not None and cal.serial != mfg.serial:
            faults.append("CAL_SERIAL_MISMATCH")
        if cal is not None and not all(math.isfinite(c) for c in cal.coeffs):
            faults.append("CAL_INVALID")  # A2-05: a valid CRC over a NaN coefficient is still no calibration
        return faults


# --------------------------------------------------------------------------- central serial registry


class DuplicateIdentity(RuntimeError):
    pass


@dataclass
class SerialRegistry:
    """Central manufacturing register kept by the provisioning tool (JSON). Serials are never reused."""

    path: Path
    next_serial: int = 1
    by_serial: dict[int, str] = field(default_factory=dict)  # serial -> uid hex

    @classmethod
    def load(cls, path: Path) -> "SerialRegistry":
        if not path.exists():
            return cls(path)
        d = json.loads(path.read_text())
        reg = cls(path, d["next_serial"], {int(k): v for k, v in d["by_serial"].items()})
        reg.validate()
        return reg

    def save(self) -> None:
        self.validate()
        self.path.write_text(json.dumps({"next_serial": self.next_serial, "by_serial": self.by_serial}, indent=1))

    def validate(self) -> None:
        uids = list(self.by_serial.values())
        if len(uids) != len(set(uids)):
            raise DuplicateIdentity("one UID registered under two serials")
        if self.by_serial and max(self.by_serial) >= self.next_serial:
            raise DuplicateIdentity("next_serial would reissue an existing serial")

    def serial_for(self, uid: bytes) -> int | None:
        for s, u in self.by_serial.items():
            if u == uid.hex():
                return s
        return None

    def allocate(self, uid: bytes) -> int:
        """Idempotent per chip: re-provisioning the same UID returns its existing serial."""
        existing = self.serial_for(uid)
        if existing is not None:
            return existing
        s = self.next_serial
        self.by_serial[s] = uid.hex()
        self.next_serial += 1
        self.save()
        return s


def provision_module(flash: ModuleFlash, registry: SerialRegistry, date: int = 20270115) -> ManufacturingRecord:
    """Production programming step: allocate (or recover) the serial and write the record once."""
    current = flash.read_mfg()
    serial = registry.allocate(flash.uid)
    if current is not None:
        if current.serial != serial:
            raise DuplicateIdentity("chip already carries a different serial than the register")
        return current
    rec = ManufacturingRecord(serial=serial, uid=flash.uid, mfg_date=date)
    flash.provision(rec)
    return rec


# --------------------------------------------------------------------------- instrument registry


@dataclass(frozen=True)
class Discovered:
    uid: bytes
    serial: int
    address: int  # RS-485 address assigned by discovery, independent of serial and position


@dataclass
class Instrument:
    """Thunderstruck instrument (e.g. TS-000001): logical positions -> module serials, with history."""

    name: str
    positions: dict[str, int] = field(default_factory=dict)  # "CH04" -> serial
    history: list[dict] = field(default_factory=list)

    def _log(self, event: str, **kw) -> None:
        self.history.append({"seq": len(self.history) + 1, "event": event, **kw})

    def assign(self, position: str, serial: int) -> None:
        if serial in self.positions.values():
            raise DuplicateIdentity(f"{format_serial(serial)} already placed")
        old = self.positions.get(position)
        self.positions[position] = serial
        self._log("replace" if old else "assign", position=position, old=old, new=serial)

    def move(self, serial: int, to: str) -> None:
        frm = next(p for p, s in self.positions.items() if s == serial)
        if to in self.positions:
            raise DuplicateIdentity(f"{to} occupied")
        del self.positions[frm]
        self.positions[to] = serial
        self._log("move", serial=serial, frm=frm, to=to)

    def check(self, found: list[Discovered], registry: SerialRegistry) -> list[str]:
        """Plausibility of the discovered bus against register and configuration (arming blocked if any)."""
        issues = []
        serials = [d.serial for d in found]
        for s in {s for s in serials if serials.count(s) > 1}:
            issues.append(f"DUPLICATE_SERIAL {format_serial(s)}")
        addrs = [d.address for d in found]
        for a in {a for a in addrs if addrs.count(a) > 1}:
            issues.append(f"ADDRESS_CONFLICT {a}")
        for d in found:
            reg_uid = registry.by_serial.get(d.serial)
            if reg_uid is None:
                issues.append(f"UNKNOWN_SERIAL {format_serial(d.serial)}")
            elif reg_uid != d.uid.hex():
                issues.append(f"UID_MISMATCH {format_serial(d.serial)}")
        for pos, s in sorted(self.positions.items()):
            if s not in serials:
                issues.append(f"MISSING {pos} {format_serial(s)}")
        for s in sorted(set(serials) - set(self.positions.values())):
            issues.append(f"UNPLACED {format_serial(s)}")
        return issues
