"""Send a text report to a Telegram chat.

usage: TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... python grocery/notify_telegram.py report.txt
Splits into <4000-char messages (Telegram's limit is 4096).
"""
import json
import os
import sys
import urllib.request


def send(token, chat, text):
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps({"chat_id": chat, "text": text, "disable_web_page_preview": True}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        if not json.load(r).get("ok"):
            raise RuntimeError("telegram send failed")


def main():
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("telegram not configured, skipping")
        return
    text = open(sys.argv[1], encoding="utf-8").read()
    chunk = ""
    for line in text.splitlines(keepends=True):
        if len(chunk) + len(line) > 4000:
            send(token, chat, chunk)
            chunk = ""
        chunk += line
    if chunk.strip():
        send(token, chat, chunk)
    print("sent to telegram")


if __name__ == "__main__":
    main()
