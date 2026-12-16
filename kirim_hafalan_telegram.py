#!/usr/bin/env python3
"""
Kirim Kartu Hafalan CCNA Bilingual (English + Indonesia + Trik Hafal + Vocab) ke Telegram.
Jadwal otomatis (--scheduled):
  - 5x sehari (WIB): 09:00, 12:00, 15:00, 18:00, 21:00
  - Setiap hari mengulas 5 Lab berurutan (Hari 1: Lab 1-5, Hari 2: Lab 6-10, dst.)
Penggunaan:
  python3 kirim_hafalan_telegram.py --scheduled
  python3 kirim_hafalan_telegram.py --lab 1
  python3 kirim_hafalan_telegram.py --random 5
  python3 kirim_hafalan_telegram.py --all
"""
import argparse
import datetime
import html
import json
import os
import random
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, ".telegram_config.json")
MASTER_JSON_PATH = os.path.join(BASE_DIR, "Hafalan_CCNA_Master_Bilingual_Exam.json")

# Tanggal patokan Hari ke-1 (Lab 1-5)
START_DATE_WIB = datetime.date(2026, 12, 16)
SCHEDULE_HOURS_WIB = [9, 12, 15, 18, 21]  # 5 slot per hari = 5 lab per hari
CRON_TO_SLOT = {
    "0 2 * * *": 0,   # 09:00 WIB
    "0 5 * * *": 1,   # 12:00 WIB
    "0 8 * * *": 2,   # 15:00 WIB
    "0 11 * * *": 3,  # 18:00 WIB
    "0 14 * * *": 4,  # 21:00 WIB
}
HARI_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN_ID = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def load_config():
    env_token = os.environ.get("TG_BOT_TOKEN", "").strip()
    env_chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    if env_token:
        return {"bot_token": env_token, "chat_id": env_chat_id}
    if not os.path.exists(CONFIG_PATH):
        print("Error: TG_BOT_TOKEN tidak diset dan .telegram_config.json tidak ditemukan.")
        sys.exit(1)
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def tg_request(token, method, payload=None):
    url = f"https://api.telegram.org/bot{token}/{method}"
    if payload:
        data = urllib.parse.urlencode(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data)
    else:
        req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"Telegram API HTTP {e.code} error: {body}")
        sys.exit(1)


def detect_chat_id(cfg):
    if cfg.get("chat_id"):
        return cfg["chat_id"]
    res = tg_request(cfg["bot_token"], "getUpdates")
    updates = res.get("result", [])
    if not updates:
        print("Belum ada chat masuk ke bot. Silakan buka t.me/hafalan_ccna_angkasa_bot lalu tekan START.")
        sys.exit(1)
    for upd in reversed(updates):
        msg = upd.get("message") or upd.get("channel_post") or {}
        chat = msg.get("chat")
        if chat and "id" in chat:
            cfg["chat_id"] = str(chat["id"])
            if os.path.exists(CONFIG_PATH):
                save_config(cfg)
            return cfg["chat_id"]
    print("Tidak menemukan chat_id dari getUpdates.")
    sys.exit(1)


def format_vocab(vocab_field):
    if isinstance(vocab_field, list):
        items = []
        for word, pron, meaning in vocab_field:
            items.append(f"  • <b>{html.escape(word)}</b> <i>({html.escape(pron)})</i> = {html.escape(meaning)}")
        return "\n".join(items)
    return f"  • {html.escape(str(vocab_field))}"


def format_card_block(idx, c, use_spoiler=True):
    topic = html.escape(c["topic"])
    en_q = html.escape(c["en_q"])
    id_q = html.escape(c["id_q"])
    ans = html.escape(c["answer"])
    trick = html.escape(c["trick"])
    vocab_html = format_vocab(c["vocab"])

    ans_block = f"<tg-spoiler>{ans}</tg-spoiler>" if use_spoiler else ans
    trick_block = f"<tg-spoiler>{trick}</tg-spoiler>" if use_spoiler else trick

    return (
        f"<b>#{idx} 🏷️ {topic}</b>\n"
        f"🇬🇧 <b>{en_q}</b>\n"
        f"🇮🇩 <i>{id_q}</i>\n\n"
        f"✅ <b>Jawaban:</b>\n{ans_block}\n\n"
        f"🧠 <b>Trik Hafal:</b>\n{trick_block}\n\n"
        f"📖 <b>Vocab Penting:</b>\n{vocab_html}"
    )


def send_bilingual_cards(cfg, chat_id, cards, title, subtitle="", footer="", use_spoiler=True):
    header = f"📘 <b>{html.escape(title)}</b>\n"
    if subtitle:
        header += f"{html.escape(subtitle)}\n"
    if use_spoiler:
        header += "<i>👆 Tap kotak buram untuk membuka jawaban &amp; trik hafal</i>\n"

    sep = "\n━━━━━━━━━━━━━━━━━━\n"
    card_blocks = [format_card_block(i, c, use_spoiler=use_spoiler) for i, c in enumerate(cards, 1)]

    # Pecah per-kartu (AMAN: tag HTML tidak akan pernah terpotong di tengah!)
    messages = []
    current = header
    for block in card_blocks:
        addition = sep + block
        if len(current) + len(addition) > 3800:
            messages.append(current)
            current = block
        else:
            current += addition

    if footer:
        foot_block = sep + footer
        if len(current) + len(foot_block) > 3950:
            messages.append(current)
            current = footer
        else:
            current += foot_block

    messages.append(current)

    for chunk in messages:
        res = tg_request(
            cfg["bot_token"],
            "sendMessage",
            {"chat_id": chat_id, "text": chunk, "parse_mode": "HTML"},
        )
        if not res.get("ok"):
            print("Gagal kirim:", res)
            sys.exit(1)

    print(f"Berhasil mengirim {len(cards)} kartu ({title}) dalam {len(messages)} pesan ke Telegram!")


def pick_scheduled_lab(master_cards, now_wib=None, github_schedule=""):
    wib_tz = datetime.timezone(datetime.timedelta(hours=7))
    if now_wib is None:
        now_wib = datetime.datetime.now(wib_tz)

    all_labs = sorted({c["lab"] for c in master_cards})
    labs_per_day = len(SCHEDULE_HOURS_WIB)  # 5 lab per hari
    batches = []
    for i in range(0, len(all_labs), labs_per_day):
        chunk = all_labs[i : i + labs_per_day]
        # Jika batch terakhir kurang dari 5 lab (misal baru selesai Lab 11),
        # lengkapi jadi 5 lab terakhir agar tidak mengulang 1 lab 5x sehari!
        if len(chunk) < labs_per_day and len(all_labs) >= labs_per_day:
            chunk = all_labs[-labs_per_day:]
        batches.append(chunk)

    day_offset = (now_wib.date() - START_DATE_WIB).days
    batch_idx = day_offset % len(batches)
    today_batch = batches[batch_idx]

    # Jika dipicu oleh GitHub Actions cron, pakai pemetaan eksak agar kebal delay cron!
    cron_key = (github_schedule or "").strip()
    if cron_key in CRON_TO_SLOT:
        slot_idx = CRON_TO_SLOT[cron_key]
    else:
        current_hour = now_wib.hour + now_wib.minute / 60.0
        slot_idx = min(range(len(SCHEDULE_HOURS_WIB)), key=lambda i: abs(SCHEDULE_HOURS_WIB[i] - current_hour))

    target_lab = today_batch[min(slot_idx, len(today_batch) - 1)]
    slot_label = f"{SCHEDULE_HOURS_WIB[slot_idx]:02d}:00 WIB"
    tgl_label = f"{HARI_ID[now_wib.weekday()]}, {now_wib.day} {BULAN_ID[now_wib.month]} {now_wib.year}"
    batch_label = f"Lab {today_batch[0]}–{today_batch[-1]}"

    # Info sesi berikutnya
    if slot_idx + 1 < len(SCHEDULE_HOURS_WIB):
        next_hour = f"{SCHEDULE_HOURS_WIB[slot_idx + 1]:02d}:00 WIB"
        next_lab = today_batch[min(slot_idx + 1, len(today_batch) - 1)]
        footer = f"⏭️ <i>Sesi berikutnya: <b>{next_hour}</b> (Lab {next_lab})</i>"
    else:
        next_batch = batches[(batch_idx + 1) % len(batches)]
        footer = f"🌙 <i>Target hari ini selesai! Besok <b>09:00 WIB</b> mulai <b>Lab {next_batch[0]}–{next_batch[-1]}</b></i>"

    subtitle = f"🗓️ {tgl_label} • Sesi {slot_label}\n🎯 Target Hari Ini: {batch_label} (Sesi {slot_idx + 1}/5)"
    cards = [c for c in master_cards if c["lab"] == target_lab]
    return target_lab, cards, subtitle, footer


def main():
    parser = argparse.ArgumentParser(description="Kirim hafalan CCNA ke Telegram")
    parser.add_argument("--scheduled", action="store_true", help="Kirim Lab sesuai jadwal hari & jam WIB (5 Lab/hari)")
    parser.add_argument("--lab", type=int, help="Kirim kartu untuk nomor Lab tertentu (misal: --lab 5)")
    parser.add_argument("--random", type=int, help="Kirim N soal acak")
    parser.add_argument("--all", action="store_true", help="Kirim semua kartu")
    parser.add_argument("--no-spoiler", action="store_true", help="Tampilkan jawaban langsung tanpa spoiler")
    args = parser.parse_args()

    cfg = load_config()
    chat_id = detect_chat_id(cfg)
    use_spoiler = not args.no_spoiler

    with open(MASTER_JSON_PATH, "r", encoding="utf-8") as f:
        master_cards = json.load(f)

    manual_lab = os.environ.get("MANUAL_LAB", "").strip()
    if manual_lab.isdigit():
        args.lab = int(manual_lab)
        args.scheduled = False

    if args.scheduled:
        gh_sched = os.environ.get("GITHUB_SCHEDULE", "")
        lab_num, cards, subtitle, footer = pick_scheduled_lab(master_cards, github_schedule=gh_sched)
        send_bilingual_cards(
            cfg,
            chat_id,
            cards,
            f"HAFALAN CCNA 200-301 — LAB {lab_num}",
            subtitle=subtitle,
            footer=footer,
            use_spoiler=use_spoiler,
        )
    elif args.lab is not None:
        cards = [c for c in master_cards if c["lab"] == args.lab]
        if not cards:
            print(f"Tidak ada kartu untuk Lab {args.lab}.")
            sys.exit(1)
        send_bilingual_cards(cfg, chat_id, cards, f"HAFALAN CCNA 200-301 — LAB {args.lab}", use_spoiler=use_spoiler)
    elif args.all:
        send_bilingual_cards(cfg, chat_id, master_cards, f"BANK HAFALAN CCNA 200-301 ({len(master_cards)} KARTU)", use_spoiler=use_spoiler)
    else:
        n = args.random or 5
        chosen = random.sample(master_cards, min(n, len(master_cards)))
        send_bilingual_cards(cfg, chat_id, chosen, f"HAFALAN HARIAN CCNA 200-301 ({len(chosen)} SOAL)", use_spoiler=use_spoiler)


if __name__ == "__main__":
    main()
