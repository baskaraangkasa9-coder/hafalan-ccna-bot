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
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, ".telegram_config.json")
MASTER_JSON_PATH = os.path.join(BASE_DIR, "Hafalan_CCNA_Master_Bilingual_Exam.json")

# Tanggal patokan Hari ke-1 (Lab 1-5)
START_DATE_WIB = datetime.date(2026, 12, 16)
SCHEDULE_HOURS_WIB = [9, 12, 15, 18, 21]  # 5 slot per hari = 5 lab per hari


def load_config():
    env_token = os.environ.get("TG_BOT_TOKEN", "").strip()
    env_chat_id = os.environ.get("TG_CHAT_ID", "").strip()
    if env_token:
        return {"bot_token": env_token, "chat_id": env_chat_id}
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
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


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
            save_config(cfg)
            return cfg["chat_id"]
    print("Tidak menemukan chat_id dari getUpdates.")
    sys.exit(1)


def send_telegram_html(cfg, chat_id, text):
    chunks = []
    while len(text) > 3900:
        split_at = text.rfind("\n\n", 0, 3900)
        if split_at == -1:
            split_at = 3900
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip()
    chunks.append(text)

    for chunk in chunks:
        res = tg_request(
            cfg["bot_token"],
            "sendMessage",
            {"chat_id": chat_id, "text": chunk, "parse_mode": "HTML"},
        )
        if not res.get("ok"):
            print("Gagal kirim:", res)
            sys.exit(1)


def send_bilingual_cards(cfg, chat_id, cards, title, subtitle="", use_spoiler=True):
    header = f"🎯 <b>{html.escape(title)}</b>\n"
    if subtitle:
        header += f"🗓️ {html.escape(subtitle)}\n"
    header += "<i>Tap bagian buram untuk buka jawaban &amp; trik hafal!</i>\n"

    lines = [header]
    for idx, c in enumerate(cards, 1):
        topic = html.escape(c["topic"])
        en_q = html.escape(c["en_q"])
        id_q = html.escape(c["id_q"])
        ans = html.escape(c["answer"])
        trick = html.escape(c["trick"])
        vocab = html.escape(c["vocab"])

        ans_block = f"<tg-spoiler>{ans}</tg-spoiler>" if use_spoiler else ans
        trick_block = f"<tg-spoiler>{trick}</tg-spoiler>" if use_spoiler else trick

        lines.append(
            f"━━━━━━━━━━━━━━━\n"
            f"<b>#{idx} 🏷️ {topic}</b>\n"
            f"🇬🇧 <b>{en_q}</b>\n"
            f"🇮🇩 <i>{id_q}</i>\n\n"
            f"🔑 <b>Jawaban:</b> {ans_block}\n"
            f"💡 <b>Trik Hafal:</b> {trick_block}\n"
            f"📖 <b>Vocab:</b> <code>{vocab}</code>\n"
        )

    send_telegram_html(cfg, chat_id, "\n".join(lines))
    print(f"Berhasil mengirim {len(cards)} kartu ({title}) ke Telegram!")


def pick_scheduled_lab(master_cards):
    wib_tz = datetime.timezone(datetime.timedelta(hours=7))
    now_wib = datetime.datetime.now(wib_tz)
    all_labs = sorted({c["lab"] for c in master_cards})
    labs_per_day = len(SCHEDULE_HOURS_WIB)  # 5 lab per hari

    # Kelompokkan lab per 5 (Batch 0: Lab 1-5, Batch 1: Lab 6-10, dst.)
    batches = [all_labs[i : i + labs_per_day] for i in range(0, len(all_labs), labs_per_day)]
    day_offset = (now_wib.date() - START_DATE_WIB).days
    batch_idx = day_offset % len(batches)
    today_batch = batches[batch_idx]

    # Pilih slot jam terdekat dari [9, 12, 15, 18, 21] WIB
    current_hour = now_wib.hour + now_wib.minute / 60.0
    slot_idx = min(range(len(SCHEDULE_HOURS_WIB)), key=lambda i: abs(SCHEDULE_HOURS_WIB[i] - current_hour))
    target_lab = today_batch[min(slot_idx, len(today_batch) - 1)]

    slot_label = f"{SCHEDULE_HOURS_WIB[slot_idx]:02d}:00 WIB"
    batch_label = f"Lab {today_batch[0]}–{today_batch[-1]}"
    cards = [c for c in master_cards if c["lab"] == target_lab]
    return target_lab, cards, f"Jadwal {slot_label} | Target Hari Ini: {batch_label}"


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

    if args.scheduled:
        lab_num, cards, subtitle = pick_scheduled_lab(master_cards)
        send_bilingual_cards(
            cfg,
            chat_id,
            cards,
            f"Hafalan CCNA 200-301 — LAB {lab_num}",
            subtitle=subtitle,
            use_spoiler=use_spoiler,
        )
    elif args.lab is not None:
        cards = [c for c in master_cards if c["lab"] == args.lab]
        if not cards:
            print(f"Tidak ada kartu untuk Lab {args.lab}.")
            sys.exit(1)
        send_bilingual_cards(cfg, chat_id, cards, f"Hafalan CCNA 200-301 — LAB {args.lab}", use_spoiler=use_spoiler)
    elif args.all:
        send_bilingual_cards(cfg, chat_id, master_cards, f"Bank Hafalan CCNA 200-301 ({len(master_cards)} Kartu)", use_spoiler=use_spoiler)
    else:
        n = args.random or 5
        chosen = random.sample(master_cards, min(n, len(master_cards)))
        send_bilingual_cards(cfg, chat_id, chosen, f"Hafalan Harian CCNA 200-301 ({len(chosen)} Soal Bilingual)", use_spoiler=use_spoiler)


if __name__ == "__main__":
    main()
