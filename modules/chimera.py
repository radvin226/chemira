"""«𝕮𝖍𝖎𝖒𝖊𝖗𝖆» rename layer.

- کلمات جدید را به کلمات قدیمی که هندلرهای موجود می‌فهمند تبدیل می‌کند.
- کلمات قدیمی (بن، سکوت، کال، ...) دیگر کار نمی‌کنند.
- دستورهای جدید: سلام یاخچیسان، خوش گلیبسوز، بازی دوز.
- سقف فعال‌سازی گروه‌ها.
"""
from __future__ import annotations

import random
import re

from core import utils

BOT_TITLE = "𝕮𝖍𝖎𝖒𝖊𝖗𝖆"
ACTIVE_GROUP_LIMIT = 5
FULL_MSG = (f"⛔️ سقف فعال‌سازی «{BOT_TITLE}» پر است "
            f"({ACTIVE_GROUP_LIMIT} گروه فعال). این گروه فعال نشد.")

# کلمه جدید → کلمه قدیمی که هندلر موجود آن را می‌شناسد
TOKEN_MAP = {"سیک": "بن", "خفه": "سکوت", "غیبت": "کال"}
# کلمات پیشوندی که بعدشان دستور می‌آید (حذف سکوت، لیست کال، آن سیک، راهنما بن ...)
MODS = {"حذف", "آن", "لیست", "قطع", "پاکسازی", "راهنما"}
OLD_HEADS = {"بن", "سکوت", "کال"}
OLD_PHRASES = {"سلام خوبی", "خوش اومدی"}


def _is_old(tokens) -> bool:
    if not tokens:
        return False
    if tokens[0] in OLD_HEADS or " ".join(tokens[:2]) in OLD_PHRASES:
        return True
    if tokens[0] in MODS and any(t in OLD_HEADS for t in tokens[1:3]):
        return True
    return False


def rewrite(ctx) -> bool:
    """Maps new words to old handler words. Old command words are blanked
    (text becomes empty) so they do nothing; the message still goes through
    moderation. Always returns True."""
    tokens = (ctx.text or "").split()
    if _is_old(tokens):
        ctx.text = ""
        ctx.key = ""
        return True
    for i in range(min(3, len(tokens))):
        if tokens[i] in TOKEN_MAP and (i == 0 or tokens[0] in MODS):
            tokens[i] = TOKEN_MAP[tokens[i]]
    if tokens != (ctx.text or "").split():
        ctx.text = " ".join(tokens)
        ctx.key = ctx.text.lower()
    return True


def can_activate(guid) -> bool:
    from core.db import db
    groups = db.data.get("groups", {}) or {}
    key = str(guid)
    if (groups.get(key) or {}).get("active"):
        return True
    active = sum(1 for k, v in groups.items()
                 if str(k) != key and isinstance(v, dict) and v.get("active"))
    return active < ACTIVE_GROUP_LIMIT


# ---------------------------------------------------------------- بازی دوز
_GAMES: dict = {}
MARKS = {"X": "❌", "O": "⭕"}
_WINS = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))


def _board(st) -> str:
    cells = [MARKS.get(c, utils.fa_digits(i + 1)) for i, c in enumerate(st["b"])]
    return "\n".join(" ".join(cells[r:r + 3]) for r in (0, 3, 6))


def _winner(b):
    for a, c, d in _WINS:
        if b[a] and b[a] == b[c] == b[d]:
            return b[a]
    return None


async def _start(ctx) -> bool:
    uid = str(ctx.author)
    st = _GAMES.get(ctx.guid)
    if not st:
        st = {"b": [""] * 9, "p": {"X": uid, "O": None}, "turn": "X"}
        _GAMES[ctx.guid] = st
        await ctx.reply("🎮 بازی دوز شروع شد!\nبازیکن دوم «بازی دوز» بفرستد تا بپیونده.\n" + _board(st))
        return True
    if st["p"]["O"] is None and uid != st["p"]["X"]:
        st["p"]["O"] = uid
        await ctx.reply("⭕ بازی شروع شد! نوبت ❌ است.\nبا «دوز ۱» تا «دوز ۹» بازی کن.\n" + _board(st))
        return True
    await ctx.reply("یک بازی دوز در جریان است. با «دوز ۱» تا «دوز ۹» بازی کن یا «لغو دوز» بفرست.")
    return True


async def _move(ctx, idx: int) -> bool:
    st = _GAMES.get(ctx.guid)
    if not st or st["p"]["O"] is None:
        return False
    if str(ctx.author) != st["p"][st["turn"]]:
        await ctx.reply("⏳ الان نوبت تو نیست.")
        return True
    if st["b"][idx]:
        await ctx.reply("این خانه پر است. یک خانه‌ی خالی انتخاب کن.")
        return True
    st["b"][idx] = st["turn"]
    winner = _winner(st["b"])
    if winner:
        _GAMES.pop(ctx.guid, None)
        await ctx.reply(f"🏆 {MARKS[winner]} برنده شد!\n" + _board(st))
    elif all(st["b"]):
        _GAMES.pop(ctx.guid, None)
        await ctx.reply("🤝 مساوی شد!\n" + _board(st))
    else:
        st["turn"] = "O" if st["turn"] == "X" else "X"
        await ctx.reply(f"نوبت {MARKS[st['turn']]}\n" + _board(st))
    return True


# ---------------------------------------------------------------- هندلر
async def handle(ctx) -> bool:
    if not ctx.is_group:
        return False
    text = ctx.text or ""
    if text == "سلام یاخچیسان":
        await ctx.reply(random.choice(["سلام یاخچیسان! 👋", f"یاخچیسان! 🌹 به «{BOT_TITLE}» خوش اومدی."]))
        return True
    if text in ("خوش گلیبسوز", "خوش اومد گویی", "خوش آمد گویی"):
        await ctx.reply(f"🌹 خوش گلیبسوز! به «{BOT_TITLE}» خوش اومدی.")
        return True
    if text == "بازی دوز":
        return await _start(ctx)
    if text == "لغو دوز":
        if _GAMES.pop(ctx.guid, None) is not None:
            await ctx.reply("بازی دوز لغو شد.")
            return True
        return False
    m = re.fullmatch(r"دوز (\d)", text)
    if m and 1 <= int(m.group(1)) <= 9:
        return await _move(ctx, int(m.group(1)) - 1)
    return False
