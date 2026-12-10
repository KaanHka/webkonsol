#!/usr/bin/env python3
"""Testler için sahte `claude -p --input-format stream-json`: gerçek CLI'ın akışlı JSON'unu taklit eder, ağa çıkmaz.
Mesajda "uyu" geçerse 30 sn (durdurma testi), "yavaş" geçerse 1,5 sn bekler; "hata" geçerse hata koduyla çıkar.
Çalışırken gelen mesajlar araç sonucundan sonra ya da ("araçsız" turda) tur bitince okunur; cancel_async_message desteklenir.
"Hemen" (priority now) ve interrupt desteklenir: süren tur kesilir, hemen gönderilen önce okunur.
SAHTE_CLAUDE_KONUSMA verilirse konuşma kaydını gerçek CLI gibi <dizin>/p/<oturum>.jsonl'e yazar (geri alma testi).
SAHTE_CLAUDE_KAYIT ortam değişkeni verilirse argümanları o dosyaya satır satır yazar."""
import json
import os
import subprocess
import sys
import threading
import time
import uuid

arg = sys.argv[1:]
oturum = arg[arg.index("--session-id") + 1] if "--session-id" in arg else (arg[arg.index("--resume") + 1] if "--resume" in arg else "")
kayit = os.environ.get("SAHTE_CLAUDE_KAYIT")
if kayit:
    with open(kayit, "a", encoding="utf-8") as f:
        f.write(json.dumps(arg, ensure_ascii=False) + "\n")
kosul = threading.Condition(threading.RLock())
sira, kapandi, kes = [], False, threading.Event()
konusma = os.environ.get("SAHTE_CLAUDE_KONUSMA")
ust = arg[arg.index("--resume-session-at") + 1] if "--resume-session-at" in arg else None
if konusma:
    konusma = os.path.join(konusma, "p", oturum + ".jsonl")
    os.makedirs(os.path.dirname(konusma), exist_ok=True)
    if not ust and os.path.exists(konusma):
        ust = json.loads(open(konusma, encoding="utf-8").read().splitlines()[-1])["uuid"]


class Kesildi(Exception):
    pass


def kaydet(tur, icerik, kimlik=None):
    global ust
    if konusma:
        kimlik = kimlik or str(uuid.uuid4())
        with open(konusma, "a", encoding="utf-8") as f:
            f.write(json.dumps({"type": tur, "uuid": kimlik, "parentUuid": ust, "message": {"content": icerik}}) + "\n")
        ust = kimlik


def bekle(sn):
    if kes.wait(sn):
        raise Kesildi


def yaz(o):
    with kosul:
        print(json.dumps(o, ensure_ascii=False), flush=True)


def yasam(mid, durum):
    yaz({"type": "command_lifecycle", "command_uuid": mid, "state": durum})


def girdi():
    global kapandi
    for satir in sys.stdin:
        o = json.loads(satir)
        with kosul:
            if o["type"] == "user":
                icerik = o["message"]["content"]
                if isinstance(icerik, list):
                    icerik = " ".join([f"[görsel {b['source']['media_type']}]" if b["type"] == "image" else b["text"] for b in icerik])
                sira.insert(0 if o.get("priority") == "now" else len(sira), (o["uuid"], icerik, o.get("priority") == "now"))
                yasam(o["uuid"], "queued")
            elif o["request"]["subtype"] == "interrupt":
                kes.set()
            else:
                mid = o["request"]["message_uuid"]
                if any(x[0] == mid for x in sira):
                    sira[:] = [x for x in sira if x[0] != mid]
                    yasam(mid, "cancelled")
            kosul.notify_all()
    with kosul:
        kapandi = True
        kosul.notify_all()


def oku(yalniz_ilk=False):
    """Sıradakileri okur; gerçek CLI gibi ilk mesaj tek başına, sonrakiler birleşik."""
    with kosul:
        n = 1 if yalniz_ilk or (sira and sira[0][2]) else len(sira)
        alinan, sira[:] = sira[:n], sira[n:]
        for mid, metin, _ in alinan:
            yasam(mid, "started")
            kaydet("user", metin, mid)
            yaz({"type": "user", "uuid": mid, "isReplay": True, "message": {"role": "user", "content": metin}})
        return "\n".join(m for _, m, _ in alinan)


def tur(mesaj):
    yaz({"type": "system", "subtype": "init", "session_id": oturum, "cwd": os.getcwd(), "model": "sahte", "permissionMode": "auto"})
    if "hata" in mesaj:
        time.sleep(0.5)
        print("sahte hata: bir şey ters gitti", file=sys.stderr, flush=True)
        os._exit(1)
    yaz({"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "thinking"}}})
    if "düşün" in mesaj:
        bekle(1.5)
    yaz({"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "text"}}})
    for parca in ("Mer", "haba"):
        yaz({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": parca}}})
        time.sleep(0.05)
    yaz({"type": "assistant", "message": {"content": [{"type": "text", "text": "Merhaba"}]}})
    if "iki görev" in mesaj:                             # Claude'un kart açması: `pano` komutu sohbetin ortamıyla çalışır
        pano = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pano.py")
        for baslik, durum in (("Birinci iş", "yapiliyor"), ("İkinci iş", "sirada")):
            subprocess.run([sys.executable, pano, "ekle", "--proje", "analiz", "--baslik", baslik, "--durum", durum],
                           check=True, stdout=subprocess.DEVNULL)
    if "uyu" in mesaj:
        bekle(30)
    if "yavaş" in mesaj:
        bekle(1.5)
    if "araçsız" not in mesaj:
        yaz({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash",
                                                            "input": {"command": "ls /tmp", "description": "listele"}}]}})
        bekle(4 if "uzun komut" in mesaj else 0.05)
        yaz({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "dosya1\ndosya2"}]}})
        oku()
    if "dosya düzenle:" in mesaj:                        # Edit + Write (değişiklik özeti testi)
        yol = mesaj.split("dosya düzenle:", 1)[1].split()[0]
        eski = open(yol, encoding="utf-8").read()
        yaz({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "e1", "name": "Edit",
             "input": {"file_path": yol, "old_string": "ikinci", "new_string": "İKİNCİ\nüçüncü"}}]}})
        open(yol, "w", encoding="utf-8").write(eski.replace("ikinci", "İKİNCİ\nüçüncü"))
        yaz({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "e1", "content": "ok"}]}})
        yaz({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "e2", "name": "Write",
             "input": {"file_path": yol + ".yeni", "content": "a\nb\n"}}]}})
        time.sleep(0.2)                                  # gerçek CLI: araç çağrısı çalışmadan önce akışa düşer
        open(yol + ".yeni", "w", encoding="utf-8").write("a\nb\n")
        yaz({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "e2", "content": "ok"}]}})
        yaz({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "e3", "name": "Edit",
             "input": {"file_path": yol, "old_string": "yok", "new_string": "x"}}]}})
        yaz({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "e3", "is_error": True,
             "content": "String to replace not found"}]}})
    if "alt ajan" in mesaj:                              # Agent aracı: alt ajanın adımları parent_tool_use_id taşır
        ajanlar = [("a1", "Dosyaları tara", ("/etc/hostname", "/etc/hosts"))]
        if "iki alt ajan" in mesaj:                      # aynı anda iki alt ajan
            ajanlar.append(("a2", "Logları incele", ("/var/log/syslog", "/var/log/auth.log", "/var/log/kern.log")))
        yaz({"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "tool_use", "name": "Agent"}}})
        yaz({"type": "assistant", "message": {"content": [{"type": "tool_use", "id": aid, "name": "Agent",
             "input": {"description": ad, "prompt": "tara"}} for aid, ad, _ in ajanlar]}})
        for aid, _, _ in ajanlar:
            yaz({"type": "user", "parent_tool_use_id": aid, "message": {"content": [{"type": "text", "text": "tara"}]}})
        for i in range(max(len(y) for _, _, y in ajanlar)):
            for aid, _, yollar in ajanlar:
                if i >= len(yollar):
                    continue
                bekle(0.4 if "yavaş" in mesaj else 0.05)
                yaz({"type": "stream_event", "parent_tool_use_id": aid, "event": {"type": "content_block_delta",
                     "delta": {"type": "text_delta", "text": "alt ajan metni"}}})
                yaz({"type": "assistant", "parent_tool_use_id": aid, "message": {"content": [
                    {"type": "text", "text": "alt ajan metni"},
                    {"type": "tool_use", "id": f"{aid}r{i}", "name": "Read", "input": {"file_path": yollar[i]}}]}})
                yaz({"type": "user", "parent_tool_use_id": aid, "message": {"content": [
                    {"type": "tool_result", "tool_use_id": f"{aid}r{i}", "content": "x"}]}})
        for aid, _, yollar in ajanlar:
            yaz({"type": "assistant", "parent_tool_use_id": aid, "message": {"content": [
                {"type": "tool_use", "id": "h" + aid, "name": "SubagentHandback", "input": {"message": "bitti"}}]}})
            yaz({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": aid,
                 "content": "iki dosya okundu" if aid == "a1" else f"{len(yollar)} log okundu"}]}})
    if "argümanlar" in mesaj:                            # model ve efor gerçekten geçti mi (sohbet başına seçim)
        ek = [x for i, x in enumerate(arg) if x in ("--model", "--effort") or (i and arg[i - 1] in ("--model", "--effort"))]
        yaz({"type": "assistant", "message": {"content": [{"type": "text", "text": "Argümanlar: " + " ".join(ek)}]}})
    if "yankı" in mesaj:                                 # aldığı metni geri söyler (bağlam ekleme testi)
        yaz({"type": "assistant", "message": {"content": [{"type": "text", "text": "Aldım: " + mesaj}]}})
    if "dosyayı ver:" in mesaj:                          # Claude'un kullanıcıya dosya vermesi
        yollar = mesaj.split("dosyayı ver:", 1)[1].split()
        yaz({"type": "assistant", "message": {"content": [{"type": "text", "text":
             "Hazırladım.\n" + "\n".join(f"[[dosya: {y}]]" for y in yollar)}]}})
    kaydet("assistant", "Bitti")
    son_metin = "SORUN YOK\nHer şey yolunda." if "sorunsuz" in mesaj else "Bitti: **iki** dosya var."
    yaz({"type": "assistant", "message": {"content": [{"type": "text", "text": son_metin}]}})
    if "denetim" in mesaj:                               # Stop kancası geri çevirdi
        yaz({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text":
             "Stop hook feedback:\nTur sonu denetimi (webkonsol):\n- x"}]}})
        yaz({"type": "assistant", "message": {"content": [{"type": "text", "text": "Pano: #1 bitti"}]}})
    yaz({"type": "result", "subtype": "success", "is_error": False, "result": "Bitti", "session_id": oturum,
         "duration_ms": 120, "total_cost_usd": 0.01})


if "-p" not in arg:                                     # screen'deki etkileşimli Claude: satır satır konuşur
    def satir_yaz(tur, icerik, **ek):
        with open(konusma, "a", encoding="utf-8") as f:
            f.write(json.dumps({"type": tur, "uuid": str(uuid.uuid4()), "parentUuid": ust, "entrypoint": "cli",
                                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.999Z", time.gmtime()),
                                "message": {"content": icerik, **ek}}) + "\n")
    print("SAHTE CLAUDE", oturum, flush=True)
    for metin in sys.stdin:
        satir_yaz("user", metin.strip())
        if "uyu" in metin:
            time.sleep(30)
        satir_yaz("assistant", [{"type": "text", "text": "Screen yanıtı"}], stop_reason="end_turn")
        print("Screen yanıtı", flush=True)
    sys.exit(0)
threading.Thread(target=girdi, daemon=True).start()
basta = True
while True:
    with kosul:
        kosul.wait_for(lambda: sira or kapandi)
        if not sira:
            os._exit(0)
        ilk, basta = oku(yalniz_ilk=basta), False
        kes.clear()
    try:
        tur(ilk)
    except Kesildi:
        yaz({"type": "result", "subtype": "error_during_execution", "is_error": True, "terminal_reason": "aborted_tools",
             "session_id": oturum, "total_cost_usd": 0.01})
        time.sleep(0.1)
