#!/usr/bin/env python3
"""Screen penceresinde bir webkonsol sohbetinin konuşması: sohbet_screen.py <sohbetler dizini> <sohbet id>

Aynı konuşmayı iki süreç birden sürdürürse Claude'un kaydı çatallanır. Bu yüzden konuşma <id>.kilit (flock) ile tek
elde tutulur: web/Telegram'dan mesaj gelince sunucu buradaki Claude'u kapatıp kilidi alır; Enter ile güncel hâli
yeniden açılır. <id>.screen: bu pencerenin ve içindeki Claude'un kimliği (sunucu okur)."""
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guvenlik as g  # noqa: E402
import sohbet  # noqa: E402


def sor(metin: str) -> str:
    print(f"\n  {metin}\n  Enter: konuşmayı aç · k: kabuk · q: pencereyi kapat ", end="", flush=True)
    try:
        return input().strip().lower()
    except (EOFError, KeyboardInterrupt):
        return ""


def main() -> int:
    dizin, sid = Path(sys.argv[1]), sys.argv[2]
    if not sohbet.SOHBET_KIMLIGI.fullmatch(sid):
        return 2
    signal.signal(signal.SIGINT, lambda *_: None)       # Ctrl-C Claude'a; işleyici çocuğa geçmez
    durum_yolu = dizin / f"{sid}.screen"
    durum = {"pencere_pid": os.getpid(), "sty": os.environ.get("STY", ""), "pencere": os.environ.get("WINDOW", "0")}

    def yaz(**ek):
        g.json_yaz(durum_yolu, {**durum, **ek})

    yaz()
    try:
        while True:
            with open(dizin / f"{sid}.kilit", "a") as kilit:
                try:
                    fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    print("\n  Claude bu sohbette şu an web'den çalışıyor; bitince konuşma burada açılacak.", flush=True)
                    while True:
                        try:
                            fcntl.flock(kilit, fcntl.LOCK_EX)
                            break
                        except InterruptedError:
                            continue
                s = g.json_oku(dizin / f"{sid}.json", {})
                if not s:
                    print("\n  Bu sohbet silinmiş.", flush=True)
                    time.sleep(3)
                    return 0
                if s.get("kes"):
                    not_metni = "Sohbette mesaj geri alındı. Geri alma, sohbetten bir sonraki mesajla işlenir; önce oradan yaz."
                else:
                    p = subprocess.Popen(sohbet.screen_komutu(s), cwd=s["dizin"], env=sohbet.claude_ortami(sid, screen=True))
                    yaz(claude=p.pid, bas=time.time())
                    kod = p.wait()
                    yaz()
                    subprocess.run(["stty", "sane"], check=False)
                    print("\033[?1000l\033[?1002l\033[?1003l\033[?1006l\033[?2004l\033[?25h", end="")
                    not_metni = ("Konuşma sohbetten (web/Telegram) sürüyor." if kod in (143, 137, -15, -9) else "Claude kapandı.")
            secim = sor(not_metni)
            if secim == "q":
                return 0
            if secim == "k":
                subprocess.run(["bash", "-l"], cwd=s["dizin"], check=False)
    finally:
        durum_yolu.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
