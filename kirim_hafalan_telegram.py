#!/usr/bin/env python3
"""
Kirim Kartu Hafalan CCNA Bilingual (English + Indonesia + Trik Hafal + Vocab) ke Telegram.
Penggunaan:
  python3 kirim_hafalan_telegram.py --random 5
  python3 kirim_hafalan_telegram.py --file Hafalan_CCNA_Lab9_Lab10_VTP_InterVLAN.csv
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
MASTER_JSON_PATH = os.path.join(BASE_DIR, "Hafalan_CCNA_Master_Bilingual_Exam.json")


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


def send_bilingual_cards(cfg, chat_id, cards, title, use_spoiler=True):
    lines = [f"🎯 <b>{html.escape(title)}</b>\n<i>Tap bagian buram untuk buka jawaban &amp; trik hafal!</i>\n"]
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
    print(f"Berhasil mengirim {len(cards)} kartu hafalan bilingual ({title}) ke Telegram!")


def read_csv_cards(filepath):
    cards = []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or ";" not in line:
                continue
            q, a = line.split(";", 1)
            cards.append((q.strip(), a.strip()))
    return cards


def send_csv_cards(cfg, chat_id, title, cards, use_spoiler=True):
    lines = [f"📚 <b>{html.escape(title)}</b>\n"]
    for idx, (q, a) in enumerate(cards, 1):
        q_esc = html.escape(q)
        a_esc = html.escape(a)
        ans_fmt = f"<tg-spoiler>{a_esc}</tg-spoiler>" if use_spoiler else a_esc
        lines.append(f"{idx}. <b>{q_esc}</b>\n👉 {ans_fmt}\n")
    if use_spoiler:
        lines.append("<i>💡 Tap bagian yang diburamkan untuk membuka jawaban!</i>")
    send_telegram_html(cfg, chat_id, "\n".join(lines))
    print(f"Berhasil mengirim {len(cards)} kartu CSV ({title}) ke Telegram!")


def main():
    parser = argparse.ArgumentParser(description="Kirim hafalan CCNA ke Telegram")
    parser.add_argument("--file", help="Nama file CSV tertentu di folder HAFALAN")
    parser.add_argument("--random", type=int, help="Kirim N soal acak dari Master Bilingual Exam JSON")
    parser.add_argument("--all", action="store_true", help="Kirim semua kartu dari Master Bilingual Exam JSON")
    parser.add_argument("--no-spoiler", action="store_true", help="Tampilkan jawaban langsung tanpa spoiler")
    args = parser.parse_args()

    cfg = load_config()
    chat_id = detect_chat_id(cfg)
    use_spoiler = not args.no_spoiler

    if args.file:
        path = args.file if os.path.isabs(args.file) else os.path.join(BASE_DIR, args.file)
        cards = read_csv_cards(path)
        title = os.path.basename(path).replace(".csv", "").replace("_", " ")
        send_csv_cards(cfg, chat_id, title, cards, use_spoiler=use_spoiler)
    else:
        with open(MASTER_JSON_PATH, "r", encoding="utf-8") as f:
            master_cards = json.load(f)
        if args.all:
            send_bilingual_cards(cfg, chat_id, master_cards, f"Bank Hafalan CCNA 200-301 ({len(master_cards)} Kartu)", use_spoiler=use_spoiler)
        else:
            n = args.random or 5
            chosen = random.sample(master_cards, min(n, len(master_cards)))
            send_bilingual_cards(cfg, chat_id, chosen, f"Hafalan Harian CCNA 200-301 ({len(chosen)} Soal Bilingual)", use_spoiler=use_spoiler)


if __name__ == "__main__":
    main()
