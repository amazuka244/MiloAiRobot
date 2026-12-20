"""Mo phong VAD 2.9.2 (audio_in.cpp) theo log that 20/12/2026.

Log that: nen 623-2142, nguong cu nen x2 = 1246-4284,
giong RMS 1343-5266 -> luc nhan luc khong.
Thuat toan moi: nen bam muc thap, tran 900, nguong max(350, nen*1.45),
xac nhan 3/6 cum giong noi (ZCR 0.02-0.45).
Chay: python3 tests/test_vad_sim.py
"""
import sys

THRESHOLD = 350
FLOOR_MAX = 900
START_MULT = 1.45


class Vad:
    def __init__(self):
        self.floor = float(FLOOR_MAX)
        self.mask = 0
        self.calib = 0

    def feed(self, rms, zcr=0.15):
        """Tra True khi xac nhan bat dau cau."""
        if self.calib < 50:  # hieu chuan 0,8s dau: nen = muc thap nhat
            self.floor = min(self.floor, rms)
            self.calib += 1
            if self.calib == 50:
                self.floor = max(self.floor, 80)
            return False
        start_at = max(THRESHOLD, self.floor * START_MULT)
        voice = rms > start_at and 0.02 < zcr < 0.45
        self.mask = ((self.mask << 1) | (1 if voice else 0)) & 0x3F
        if rms < self.floor:
            self.floor += (rms - self.floor) * 0.08
        elif rms < start_at * 1.6:
            self.floor += (rms - self.floor) * 0.0015
        self.floor = min(max(self.floor, 80), FLOOR_MAX)
        return bin(self.mask).count("1") >= 3


def run(name, frames, expect_detect):
    vad = Vad()
    detected_at = None
    for i, (rms, zcr) in enumerate(frames):
        if vad.feed(rms, zcr):
            detected_at = i
            break
    ok = (detected_at is not None) == expect_detect
    print(f"{'PASS' if ok else 'FAIL'} {name}: detect={detected_at} "
          f"floor={vad.floor:.0f} nguong={max(THRESHOLD, vad.floor*START_MULT):.0f}")
    return ok


def main():
    results = []
    # 1. Phong yen nen 623 (log that), giong nho 1343 -> nhan
    results.append(run("yen 623 + giong 1343",
                       [(623, 0.1)] * 200 + [(1343, 0.15)] * 10, True))
    # 2. TV on keo nen: TV RMS 2142 lien tuc 60s (3750 cum) roi
    #    giong 1343 chen vao -> nen tran 900, nguong 1305, van nhan
    #    (TV giong noi cung kich hoat kiem tra ten tren server,
    #    o day xet rieng viec nen khong vuot tran)
    vad = Vad()
    for _ in range(3750):
        vad.feed(2142, 0.5)  # nhac/xi TV: ZCR cao, khong phai giong
    ok = vad.floor <= FLOOR_MAX and max(THRESHOLD, vad.floor * START_MULT) <= 1306
    print(f"{'PASS' if ok else 'FAIL'} TV 2142 60s: floor={vad.floor:.0f} "
          f"nguong={max(THRESHOLD, vad.floor*START_MULT):.0f} (cu: 4284)")
    results.append(ok)
    results.append(run("sau TV + giong 1343",
                       [(2142, 0.5)] * 3750 + [(1343, 0.15)] * 10, True))
    # 3. Giong to 5266 (log that) -> nhan ngay
    results.append(run("giong 5266", [(623, 0.1)] * 100 + [(5266, 0.15)] * 5, True))
    # 4. Xi cao tan RMS 3000 ZCR 0.6 -> khong kich hoat
    results.append(run("xi ZCR cao", [(3000, 0.6)] * 100, False))
    # 5. U tram RMS 3000 ZCR 0.005 -> khong kich hoat
    results.append(run("u tram ZCR thap", [(3000, 0.005)] * 100, False))
    # 6. Tieng dong ngan 1 cum -> khong kich hoat (can 3/6)
    results.append(run("dong 1 cum", [(623, 0.1)] * 100 + [(5000, 0.15)] + [(623, 0.1)] * 20, False))
    # 7. Nen tu ha khi phong yen lai: on 2000 roi yen 200 -> nen < 400
    vad = Vad()
    for _ in range(500):
        vad.feed(2000, 0.5)
    for _ in range(300):
        vad.feed(200, 0.1)
    ok = vad.floor < 400
    print(f"{'PASS' if ok else 'FAIL'} nen tu ha khi yen: floor={vad.floor:.0f}")
    results.append(ok)
    # 8. Giong rat nho 500 phong yen 200 -> nguong 350, nhan
    results.append(run("giong nho 500", [(200, 0.1)] * 200 + [(500, 0.15)] * 10, True))

    print(f"\n{sum(results)}/{len(results)} PASS")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
