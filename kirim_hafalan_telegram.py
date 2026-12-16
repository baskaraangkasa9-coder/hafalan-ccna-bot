#!/usr/bin/env python3
"""
Kirim Kartu Hafalan CCNA (*.csv) ke Telegram dengan format interaktif (jawaban pakai spoiler!).
Penggunaan:
  python3 kirim_hafalan_telegram.py --file Hafalan_CCNA_Lab9_Lab10_VTP_InterVLAN.csv
  python3 kirim_hafalan_telegram.py --random 5
  python3 kirim_hafalan_telegram.py --all
"""
import argparse
import glob
import html
import json
import os
import random
import sys
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, ".telegram_config.json")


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
        print("Belum ada chat masuk ke bot. Silakan buka t.me/hafalan_ccna_angkasa_bot lalu tekan START (atau kirim pesan di grup).")
        sys.exit(1)
    # Ambil chat_id terbaru
    for upd in reversed(updates):
        msg = upd.get("message") or upd.get("channel_post") or {}
        chat = msg.get("chat")
        if chat and "id" in chat:
            cfg["chat_id"] = str(chat["id"])
            save_config(cfg)
            print(f"Chat ID terdeteksi otomatis & disimpan: {cfg['chat_id']} ({chat.get('title') or chat.get('username') or chat.get('first_name')})")
            return cfg["chat_id"]
    print("Tidak menemukan chat_id dari getUpdates.")
    sys.exit(1)


def read_csv_cards(filepath):
    cards = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or ";" not in line:
                continue
            q, a = line.split(";", 1)
            cards.append((q.strip(), a.strip(), os.path.basename(filepath)))
    return cards


def send_cards(cfg, chat_id, title, cards, use_spoiler=True):
    lines = [f"📚 <b>{html.escape(title)}</b>\n"]
    for idx, (q, a, _) in enumerate(cards, 1):
        q_esc = html.escape(q)
        a_esc = html.escape(a)
        ans_fmt = f"<tg-spoiler>{a_esc}</tg-spoiler>" if use_spoiler else a_esc
        lines.append(f"{idx}. <b>{q_esc}</b>\n👉 {ans_fmt}\n")

    if use_spoiler:
        lines.append("<i>💡 Tap bagian yang diburamkan untuk membuka jawaban!</i>")

    text = "\n".join(lines)
    # Telegram max message length is 4096 chars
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
    print(f"Berhasil mengirim {len(cards)} kartu hafalan ({title}) ke Telegram!")


def main():
    parser = argparse.ArgumentParser(description="Kirim hafalan CCNA CSV ke Telegram")
    parser.add_argument("--file", help="Nama file CSV tertentu di folder HAFALAN")
    parser.add_argument("--random", type=int, help="Kirim N soal acak dari semua file CSV")
    parser.add_argument("--all", action="store_true", help="Kirim semua file CSV")
    parser.add_argument("--no-spoiler", action="store_true", help="Tampilkan jawaban langsung tanpa spoiler")
    args = parser.parse_args()

    cfg = load_config()
    chat_id = detect_chat_id(cfg)
    use_spoiler = not args.no_spoiler

    if args.file:
        path = args.file if os.path.isabs(args.file) else os.path.join(BASE_DIR, args.file)
        cards = read_csv_cards(path)
        title = os.path.basename(path).replace(".csv", "").replace("_", " ")
        send_cards(cfg, chat_id, title, cards, use_spoiler=use_spoiler)
    elif args.all:
        for path in sorted(glob.glob(os.path.join(BASE_DIR, "Hafalan_CCNA_*.csv"))):
            cards = read_csv_cards(path)
            title = os.path.basename(path).replace(".csv", "").replace("_", " ")
            send_cards(cfg, chat_id, title, cards, use_spoiler=use_spoiler)
    else:
        n = args.random or 5
        all_cards = []
        for path in sorted(glob.glob(os.path.join(BASE_DIR, "Hafalan_CCNA_*.csv"))):
            all_cards.extend(read_csv_cards(path))
        chosen = random.sample(all_cards, min(n, len(all_cards)))
        send_cards(cfg, chat_id, f"Hafalan Harian CCNA ({len(chosen)} Soal Acak)", chosen, use_spoiler=use_spoiler)


if __name__ == "__main__":
    main()
