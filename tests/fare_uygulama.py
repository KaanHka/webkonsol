"""Test uygulaması: Claude Code gibi fare izlemeyi açar (DECSET 1000 + SGR 1006), gelen fare olaylarını ve
yazılan metni bir günlüğe kaydeder. Yalnız e2e testinin kendi screen oturumunda çalışır."""
import os
import re
import select
import sys
import termios
import tty

gunluk = open(sys.argv[1], "a", buffering=1, encoding="utf-8")
fd = sys.stdin.fileno()
eski = termios.tcgetattr(fd)
tty.setraw(fd)


def yaz(metin: str) -> None:
    sys.stdout.write(metin)
    sys.stdout.flush()


yaz("\x1b[2J\x1b[H\x1b[?1000h\x1b[?1006h")
yaz("FARE-TEST HAZIR\r\nSECILECEK-METIN-12345 ğüşıöç ĞÜŞİÖÇ\r\n")
for i in range(8):
    yaz(f"satir {i:02d}\r\n")

SGR = re.compile(rb"\x1b\[<(\d+);(\d+);(\d+)([Mm])")
X10 = re.compile(rb"\x1b\[M(.)(.)(.)", re.S)
ADLAR = {0: "TIK", 3: "BIRAK", 64: "TEKERLEK-YUKARI", 65: "TEKERLEK-ASAGI"}
tampon = b""
try:
    while True:
        hazir, _, _ = select.select([fd], [], [], 0.5)
        if not hazir:
            continue
        veri = os.read(fd, 4096)
        if not veri:
            break
        tampon += veri
        while True:
            m = SGR.search(tampon) or X10.search(tampon)
            if not m:
                break
            if m.re is SGR:
                b, x, y, t = int(m[1]), int(m[2]), int(m[3]), m[4].decode()
                gunluk.write(f"SGR {ADLAR.get(b, b)} {x} {y} {'bas' if t == 'M' else 'birak'}\n")
            else:
                b, x, y = m[1][0] - 32, m[2][0] - 32, m[3][0] - 32
                gunluk.write(f"X10 {ADLAR.get(b, b)} {x} {y}\n")
            tampon = tampon[:m.start()] + tampon[m.end():]
        if tampon and b"\x1b" not in tampon:
            with open(sys.argv[1] + ".girdi", "a", encoding="utf-8") as f:    # yazılan metin birleşik
                f.write(tampon.decode("utf-8", "replace"))
            tampon = b""
finally:
    yaz("\x1b[?1000l\x1b[?1006l")
    termios.tcsetattr(fd, termios.TCSADRAIN, eski)
