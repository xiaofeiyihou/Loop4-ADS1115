"""Bench acquisition for Pico / MicroPython. Use 3.3 V logic only.
The samples are raw counts and nominal conversions, before user calibration.
See the accompanying guide for the current-limited wiring and data formats.
"""
import time


def u16(bus, addr, reg):
    b = bus.readfrom_mem(addr, reg, 2)
    if len(b) != 2:
        raise OSError("short I2C read")
    return (b[0] << 8) | b[1]


def signed(n):
    return n - 65536 if n >= 32768 else n


def write16(bus, addr, reg, value):
    bus.writeto_mem(addr, reg, bytes((value >> 8, value & 255)))


def wait_bits(bus, addr, reg, mask, timeout_ms):
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
        v = u16(bus, addr, reg)
        if v & mask:
            return v
        time.sleep_ms(1)
    raise OSError("conversion timeout")


class Loop4:
    address = 0x48

    def __init__(self, bus):
        self.bus = bus
        u16(bus, self.address, 1)

    def read(self, ch):
        if ch not in (0, 1, 2, 3):
            raise ValueError("invalid channel")
        # OS=1, MUX=100..111 single-ended, PGA=001 (+/-4.096V),
        # single shot, 128 SPS, comparator off. TI ADS1115 table 8-3.
        cfg = 0x8383 | ((4 + ch) << 12)
        write16(self.bus, self.address, 1, cfg)
        time.sleep_ms(2)
        result = wait_bits(self.bus, self.address, 1, 0x8000, 40)
        if (result & 0x7fff) != (cfg & 0x7fff):
            raise OSError("ADS1115 configuration mismatch")
        return signed(u16(self.bus, self.address, 0))

    def sample(self):
        codes = [self.read(i) for i in range(4)]
        # 0.125 mV per count / 100 ohm = 0.00125 mA per count.
        return codes, [n * 0.00125 for n in codes]


def line(model, stamp, pair):
    counts, data = pair
    return ",".join([model, str(stamp)] + [str(n) for n in counts] +
                    ["%.6f" % v for v in data])


def run(model):
    from machine import I2C, Pin
    if model != "Loop4":
        raise ValueError("board mismatch")
    cls = Loop4
    board = None
    elapsed = 0
    prev = time.ticks_ms()
    while True:
        now = time.ticks_ms()
        elapsed += time.ticks_diff(now, prev)
        prev = now
        try:
            if board is None:
                board = cls(I2C(0, sda=Pin(4), scl=Pin(5), freq=100000))
            print(line(model, elapsed, board.sample()))
            time.sleep_ms(max(1, 200 - time.ticks_diff(time.ticks_ms(), now)))
        except OSError as exc:
            # Do not replace missing or stale sensor values with a zero.
            print("#ERROR,%s,%s,%s" % (model, elapsed, exc))
            board = None
            time.sleep_ms(1000)
