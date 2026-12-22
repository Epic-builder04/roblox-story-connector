"""Core logic for the Roblox Story Shorts connector. Pure functions, no network."""
from __future__ import annotations

import difflib
import random
import re
from typing import Any

VALID_STYLES = ("Caption", "Chat")
VALID_EFFECTS = ("Flash", "Shake", "FadeOut", "FadeIn")
GENRES = ("drama", "mystery", "horror", "comedy", "revenge", "secret identity")

MAX_LINES = 40
MAX_TEXT = 200

PALETTE = [
    (255, 120, 200), (90, 190, 255), (255, 150, 90), (120, 220, 140),
    (190, 140, 255), (255, 220, 90), (120, 230, 230), (255, 110, 110),
]

# ---------------------------------------------------------------- idea banks

PREMISES: dict[str, list[str]] = {
    "drama": [
        "Two best friends: one is secretly moving away and hasn't told the other.",
        "The group chat has a hidden second group chat, and you just found its name.",
        "Your friend's new friend turns out to be your old rival.",
        "Someone posts your secrets in the school group, but every one is true.",
        "They invited everyone except you. Then you found out why.",
    ],
    "mystery": [
        "Every morning one item in your Bloxburg house is moved.",
        "A mystery gift appears in your inventory with a note: 'You'll know why.'",
        "The server's top player disappears the day you join.",
        "A lost-and-found box holds something with YOUR name on it from 10 years ago.",
        "Your group chat has 5 members but you're only 4 friends.",
    ],
    "horror": [
        "The 'empty' server where someone is still typing in chat.",
        "A house with a room that isn't on the blueprint.",
        "A neighbor who only waves at midnight.",
        "A game keeps loading the same level, but one thing changes each time.",
        "A rule on the wall: never go to the 2nd floor.",
    ],
    "comedy": [
        "You accidentally become the mayor and everyone follows your terrible rules.",
        "Your little brother streams as you and gets you famous (and banned).",
        "A pizza delivery that goes around the whole map and gets weirder every stop.",
        "You get banned from your own house.",
    ],
    "revenge": [
        "They took credit for your build. You kept the timestamps.",
        "The 'perfect' player has been cheating. You filmed it.",
        "They laughed when you lost. They stopped when you came back.",
    ],
    "secret identity": [
        "Your favorite teacher is the top Roblox builder you idolize.",
        "The shy new girl is the anonymous creator of the map everyone loves.",
        "The most popular player in school is secretly your online best friend.",
    ],
}

HOOKS: dict[str, list[str]] = {
    "drama": [
        "My best friend sold my account and smiled about it...",
        "They invited everyone except me. Then I found out why.",
        "She said she'd never tell my secret. Everyone knew by lunch.",
        "I found out who has been lying to me this whole time...",
    ],
    "mystery": [
        "Someone has been logging into my account at 3AM...",
        "The new kid knows things nobody told him...",
        "Every night one item disappears from my house.",
        "I got a message from a player who was banned last year...",
    ],
    "horror": [
        "Never go to the 2nd floor of this house...",
        "This server had one player who never moved.",
        "I heard my own voice from the other room...",
        "The door was locked from the inside. And I was outside.",
    ],
    "comedy": [
        "I accidentally became the mayor of Brookhaven.",
        "My little brother used my account and now I'm famous?!",
        "I got banned from my own house.",
    ],
    "revenge": [
        "They laughed when I lost. They stopped when I came back.",
        "He thought I wouldn't find out. I had proof the whole time.",
    ],
    "secret identity": [
        "The most popular player in school was secretly...",
        "I found out my online friend was actually...",
        "The new teacher isn't who she says she is.",
    ],
}

TWISTS = [
    "The helper was the culprit.",
    "It was the main character all along (they forgot or were tricked).",
    "Two characters are actually the same person.",
    "The evidence was fake, planted to frame someone.",
    "The victim wanted it to happen.",
    "It was a prank, but planned for much longer than anyone knew.",
    "The scary thing was protecting them.",
]

ARCS = {
    3: [
        ("Part 1", "The hook mystery/betrayal, ending with the reveal that there IS a secret."),
        ("Part 2", "The secret deepens, a twist flips who is guilty, ending with someone unexpected appearing."),
        ("Part 3", "The truth and payoff, one last small twist, and a tease for Season 2."),
    ],
    5: [
        ("Part 1", "The incident, ending on a cliffhanger."),
        ("Part 2", "Suspects and clues, each pointing at a different person."),
        ("Part 3", "The big twist: the trusted person lied."),
        ("Part 4", "The confrontation."),
        ("Part 5", "The truth, plus a final sting that opens a new mystery."),
    ],
}

GENRE_STYLE = {
    "drama": "Chat", "mystery": "Chat", "secret identity": "Chat",
    "horror": "Caption", "revenge": "Caption", "comedy": "Chat",
}

GENRE_TAGS = {
    "drama": ["#drama", "#friendship"], "mystery": ["#mystery", "#whodunit"],
    "horror": ["#scary", "#creepy"], "comedy": ["#funny", "#comedy"],
    "revenge": ["#revenge", "#justice"], "secret identity": ["#plottwist", "#secret"],
}

GAME_TAGS = {
    "brookhaven": "#brookhaven", "berry avenue": "#berryavenue",
    "bloxburg": "#bloxburg", "adopt me": "#adoptme",
}


def pick_genre(genre: str | None) -> str:
    g = (genre or "").strip().lower()
    return g if g in GENRES else "drama"


def story_ideas(genre: str | None = None, count: int = 5, seed: int | None = None) -> list[dict]:
    rng = random.Random(seed)
    genres = [pick_genre(genre)] if genre else list(GENRES)
    pool = [(g, p) for g in genres for p in PREMISES[g]]
    rng.shuffle(pool)
    out = []
    for g, premise in pool[: max(1, min(count, 10))]:
        out.append({
            "genre": g,
            "premise": premise,
            "best_style": GENRE_STYLE[g],
            "example_hook": rng.choice(HOOKS[g]),
            "twist_to_try": rng.choice(TWISTS),
        })
    return out


def hook_ideas(genre: str | None = None, count: int = 5, seed: int | None = None) -> dict:
    rng = random.Random(seed)
    g = pick_genre(genre)
    hooks = HOOKS[g][:]
    rng.shuffle(hooks)
    return {
        "genre": g,
        "hooks": hooks[: max(1, min(count, 10))],
        "rules": [
            "Under 10 words when possible, never more than 14.",
            "A person plus a surprising action or secret.",
            "Raise a question only the next 50 seconds answer.",
            "No spoilers. Never give away the twist.",
            "Never start with 'Hi guys' or an intro.",
        ],
    }


def series_plan(title: str, genre: str | None, parts: int = 3) -> dict:
    parts = 5 if parts >= 5 else 3
    g = pick_genre(genre)
    return {
        "title": title,
        "genre": g,
        "suggested_style": GENRE_STYLE[g],
        "parts": [{"part": name, "beat": beat} for name, beat in ARCS[parts]],
        "character_bible_template": [
            "Name, one personality word, one speaking habit, one color, one secret (can stay hidden).",
        ],
        "continuity_rules": [
            "Same names, colors, and location every part.",
            "Start Part 2+ with Recap = \"Previously: ...\" (max ~4 seconds).",
            "Each part ends on a NEW question (except the finale).",
            "Plant one detail early that pays off two parts later.",
        ],
        "twist_options": TWISTS,
    }


def post_kit(title: str, genre: str | None, game: str | None, part: str | None) -> dict:
    g = pick_genre(genre)
    tags = ["#roblox", "#robloxstory", "#robloxshorts"]
    gl = (game or "").strip().lower()
    if gl in GAME_TAGS:
        tags.append(GAME_TAGS[gl])
    tags += GENRE_TAGS[g] + ["#storytime"]
    seen: list[str] = []
    for t in tags:
        if t not in seen:
            seen.append(t)
    full_title = f"{title} | {part}" if part and part.lower() not in title.lower() else title
    notes = []
    if len(full_title) > 60:
        notes.append(f"Title is {len(full_title)} characters. Aim for 60 or fewer.")
    return {
        "title": full_title,
        "title_length": len(full_title),
        "hashtags": seen[:8],
        "comment_bait": "End the post caption with a question, like 'Who do you think did it?'",
        "notes": notes,
    }


# -------------------------------------------------------------- Lua building

def lua_str(value: Any) -> str:
    s = str(value)
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "\\n")
    return f'"{s}"'


def _word_count(text: str) -> int:
    return len(text.split())


def default_time(text: str) -> float:
    return round(max(2.0, _word_count(text) / 4 + 1.0), 1)


def _parse_color(value: Any) -> tuple[int, int, int] | None:
    if value is None or value == "":
        return None
    if isinstance(value, (list, tuple)) and len(value) == 3:
        return tuple(max(0, min(255, int(x))) for x in value)  # type: ignore[return-value]
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", str(value).strip())
    if m:
        h = m.group(1)
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    return None


def _num(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _fmt(n: float) -> str:
    return str(int(n)) if float(n).is_integer() else f"{round(n, 3):g}"


def build_storyscript(
    style: str,
    part: str,
    hook: str,
    lines: list[dict],
    end_card: str = "Follow for Part 2!",
    you: str | None = None,
    options: dict | None = None,
) -> dict:
    """Return {'lua': str, 'warnings': [...]} or raise ValueError with a clear message."""
    options = options or {}
    warnings: list[str] = []

    style = (style or "").strip().capitalize()
    if style not in VALID_STYLES:
        raise ValueError('style must be "Caption" or "Chat".')
    if not hook or not str(hook).strip():
        raise ValueError("hook is required.")
    if not isinstance(lines, list) or not lines:
        raise ValueError("lines must be a non-empty list.")
    if len(lines) > MAX_LINES:
        raise ValueError(f"Too many lines ({len(lines)}). Maximum is {MAX_LINES}.")

    speakers: list[str] = []
    for ln in lines:
        sp = str(ln.get("speaker", "") or "").strip()
        if sp and sp not in speakers and sp != (you or ""):
            speakers.append(sp)
    auto_colors = {sp: PALETTE[i % len(PALETTE)] for i, sp in enumerate(speakers)}

    lua_lines: list[str] = []
    for idx, ln in enumerate(lines, 1):
        text = str(ln.get("text", "") or "").strip()
        if not text:
            raise ValueError(f"Line {idx} has no text.")
        if len(text) > MAX_TEXT:
            raise ValueError(f"Line {idx} is {len(text)} characters. Maximum is {MAX_TEXT}.")
        if _word_count(text) > 14:
            warnings.append(f"Line {idx} has {_word_count(text)} words. Aim for 12 or fewer.")
        speaker = str(ln.get("speaker", "") or "").strip()

        fields = [f"Speaker = {lua_str(speaker)}"]
        color = _parse_color(ln.get("color")) or (auto_colors.get(speaker) if speaker else None)
        if color and speaker and speaker != (you or ""):
            fields.append(f"Color = Color3.fromRGB({color[0]}, {color[1]}, {color[2]})")
        fields.append(f"Text = {lua_str(text)}")
        if style == "Chat" and ln.get("type_time") is not None and speaker and speaker != (you or ""):
            fields.append(f"TypeTime = {_fmt(_num(ln['type_time'], 1.0))}")
        t = _num(ln.get("time"), 0) or default_time(text)
        fields.append(f"Time = {_fmt(t)}")

        effect = ln.get("effect")
        if effect:
            if effect not in VALID_EFFECTS:
                raise ValueError(f'Line {idx}: effect "{effect}" is invalid. Use one of {", ".join(VALID_EFFECTS)}.')
            fields.append(f"Effect = {lua_str(effect)}")
        if ln.get("shot"):
            fields.append(f"Shot = {lua_str(ln['shot'])}")
            if ln.get("shot_time") is not None:
                fields.append(f"ShotTime = {_fmt(_num(ln['shot_time'], 0.8))}")
        if ln.get("voice"):
            fields.append(f"Voice = {lua_str(ln['voice'])}")
        if str(ln.get("side", "")).capitalize() == "Right":
            fields.append('Side = "Right"')
        lua_lines.append("\t\t{" + ", ".join(fields) + "},")

    o = options
    head = [
        f"Style = {lua_str(style)},",
        f"Part = {lua_str(part or 'PART 1')},",
        f"Hook = {lua_str(hook)},",
        f"EndCard = {lua_str(end_card or '')},",
    ]
    if style == "Chat":
        head.append(f"You = {lua_str(you or '')},")
        if not you:
            warnings.append("Chat style needs `you` (the person whose messages show on the right in blue).")
    head += [
        f"StartDelay = {_fmt(_num(o.get('start_delay'), 1.5))},",
        "AutoPlay = true,",
        "HideRobloxUI = true,",
        f"ShowGuide = {'true' if o.get('show_guide') else 'false'},",
        f"PopSound = {lua_str(o.get('pop_sound') or '')},",
    ]
    if style == "Caption":
        head.append(f"TypeSpeed = {_fmt(_num(o.get('type_speed'), 0.025))},")
    else:
        head.append("ShowNames = true,")
    if o.get("hook_seconds"):
        head.append(f"HookSeconds = {_fmt(_num(o['hook_seconds'], 4))},")
    if o.get("recap"):
        head.append(f"Recap = {lua_str(o['recap'])},")
        head.append(f"RecapSeconds = {_fmt(_num(o.get('recap_seconds'), 3))},")
    if o.get("watermark"):
        head.append(f"Watermark = {lua_str(o['watermark'])},")
    if o.get("show_progress"):
        head.append("ShowProgress = true,")
    if o.get("start_shot"):
        head.append(f"StartShot = {lua_str(o['start_shot'])},")

    lua = "return {\n\t" + "\n\t".join(head) + "\n\n\tLines = {\n" + "\n".join(lua_lines) + "\n\t},\n}\n"
    return {"lua": lua, "warnings": warnings}


# ------------------------------------------------------------ Lua analysis

def _strip_comments(src: str) -> str:
    return re.sub(r"--.*", "", src)


def _field(src: str, name: str) -> str | None:
    m = re.search(rf'\b{name}\s*=\s*"((?:[^"\\]|\\.)*)"', src)
    return m.group(1) if m else None


def parse_lines(src: str) -> list[dict]:
    out = []
    for block in re.findall(r"\{\s*Speaker\s*=.*?\}(?=\s*,|\s*\})", src, flags=re.S):
        out.append({
            "raw": block,
            "speaker": _field(block, "Speaker") or "",
            "text": _field(block, "Text"),
            "time": (float(m.group(1)) if (m := re.search(r"\bTime\s*=\s*([\d.]+)", block)) else None),
            "effect": _field(block, "Effect"),
            "shot": _field(block, "Shot"),
        })
    return out


def check_storyscript(lua: str) -> dict:
    src = _strip_comments(lua)
    errors: list[str] = []
    warnings: list[str] = []

    if re.search(r"[\u2018\u2019\u201c\u201d]", lua):
        errors.append("Smart quotes found. Use straight quotes only.")
    for o, c, name in (("{", "}", "braces"), ("(", ")", "parentheses")):
        if src.count(o) != src.count(c):
            errors.append(f"Unbalanced {name}: {src.count(o)} open vs {src.count(c)} close.")
    if src.count('"') % 2:
        errors.append("Odd number of double quotes.")
    if "return {" not in src:
        errors.append("Missing 'return {' at the start of the story table.")

    style = _field(src, "Style")
    if style is None:
        warnings.append('No Style set (defaults to "Caption").')
    elif style not in VALID_STYLES:
        errors.append('Style must be "Caption" or "Chat".')
    for f in ("Hook", "Part", "EndCard"):
        if _field(src, f) is None:
            warnings.append(f"Missing {f}.")
    if style == "Chat" and not re.search(r"\bYou\s*=", src):
        warnings.append('Chat style but no You = "Name" (everyone shows on the left).')

    lines = parse_lines(src)
    if not lines:
        errors.append("No Lines found. Each needs {Speaker = ..., Text = ..., Time = ...}.")

    total = 0.0
    effects = 0
    shots: set[str] = set()
    for i, ln in enumerate(lines, 1):
        if ln["text"] is None:
            errors.append(f"Line {i}: missing Text.")
            continue
        words = _word_count(ln["text"])
        if words > 14:
            warnings.append(f"Line {i}: {words} words is long. Aim for 12 or fewer.")
        if ln["time"] is None:
            warnings.append(f"Line {i}: no Time (defaults apply).")
            total += 3
        else:
            total += ln["time"]
            if ln["time"] < 1.5:
                warnings.append(f"Line {i}: Time {ln['time']} may be too fast to read.")
        if ln["effect"]:
            effects += 1
            if ln["effect"] not in VALID_EFFECTS:
                errors.append(f'Line {i}: Effect "{ln["effect"]}" is invalid. Use {", ".join(VALID_EFFECTS)}.')
        if ln["shot"]:
            shots.add(ln["shot"])

    n = len(lines)
    if n and (n < 8 or n > 22):
        warnings.append(f"{n} lines. Aim for 10-18 for a 35-60 second short.")
    if effects > max(3, n // 3):
        warnings.append(f"{effects} effects is a lot. Use 1-3 (twist and cliffhanger).")
    runtime = round(total + 1.5) if total else None
    if total > 75:
        warnings.append("Runtime over 75s. Trim lines for better retention.")

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "line_count": n,
        "estimated_runtime_seconds": runtime,
        "camera_shots_used": sorted(shots),
    }


def storyscript_to_voiceover(lua: str) -> str:
    src = _strip_comments(lua)
    out = []
    if (p := _field(src, "Part")):
        out.append(f"[{p}]")
    if (h := _field(src, "Hook")):
        out.append(f"[HOOK] {h}")
    for ln in parse_lines(src):
        if ln["text"] is None:
            continue
        out.append(f"{(ln['speaker'] or 'NARRATOR').upper()}: {ln['text']}")
        if ln["time"] and ln["time"] >= 3.5:
            out.append("(pause 1s)")
    if (e := _field(src, "EndCard")):
        out.append(f"[END CARD] {e}")
    return "\n".join(out)


def retention_score(lua: str) -> dict:
    src = _strip_comments(lua)
    hook = _field(src, "Hook") or ""
    lines = [ln for ln in parse_lines(src) if ln["text"]]
    n = len(lines)
    checks: list[dict] = []

    def add(name: str, passed: bool, tip: str):
        checks.append({"check": name, "passed": passed, "tip": None if passed else tip})

    hook_words = _word_count(hook)
    add("Short hook (12 words or fewer)", 0 < hook_words <= 12,
        f"Hook is {hook_words} words. Cut it to one punchy line under 12 words.")

    add("10-18 lines", 10 <= n <= 18, f"{n} lines. Aim for 10-18 for a 35-60 second short.")

    longest = max((_word_count(ln["text"]) for ln in lines), default=0)
    avg = (sum(_word_count(ln["text"]) for ln in lines) / n) if n else 0
    add("Short lines (avg 9 words or fewer, none over 14)", n > 0 and avg <= 9 and longest <= 14,
        f"Average {avg:.1f} words, longest {longest}. Split or trim long lines.")

    mid = False
    if n >= 4:
        lo, hi = int(n * 0.33), int(n * 0.7) + 1
        for ln in lines[lo:hi]:
            if ln["speaker"] == "" or ln["effect"] or (ln["speaker"].lower() in ("unknown", "narrator")):
                mid = True
    add("Midpoint re-hook (narration, new voice, or effect in the middle)", mid,
        "Add a jolt around the middle: a narration line, an Unknown message, or Effect = \"Shake\"/\"Flash\".")

    last = lines[-1] if lines else None
    cliff = bool(last and (last["text"].rstrip().endswith(("?", "...", "…")) or last["effect"] or last["speaker"] == ""
                           or _field(src, "EndCard")))
    add("Cliffhanger or end card", cliff,
        "End on a question, a reveal, or add an EndCard like \"Follow for Part 2!\".")

    loop = False
    if len(lines) >= 2:
        ratio = difflib.SequenceMatcher(None, lines[0]["text"].lower(), lines[-1]["text"].lower()).ratio()
        loop = ratio >= 0.6
        if not loop and len(lines) >= 3:
            ratio2 = difflib.SequenceMatcher(None, lines[1]["text"].lower(), lines[-1]["text"].lower()).ratio()
            loop = ratio2 >= 0.6
    add("Loop ending (last line echoes an opening line)", loop,
        "Optional but strong: make the last line echo the first so the short replays smoothly.")

    score = sum(1 for c in checks if c["passed"])
    verdict = "Strong" if score >= 5 else "Okay, fix the tips" if score >= 3 else "Needs work"
    return {
        "score": score, "out_of": len(checks), "verdict": verdict, "checks": checks,
        "note": "This is a quick heuristic. A good story still needs a good twist.",
    }


STORY_RULES = """\
Roblox story shorts rules (use whenever writing a story):
- Hook in the first 2 seconds: one punchy line (12 words or fewer) that raises a question. Offer 3 hook options and pick the best.
- 10-18 lines, each 12 words or fewer. One idea per line. No filler.
- Setup in 3 lines or fewer. Escalate every line.
- Midpoint re-hook: a jolt around the middle (reveal, new character, shocking message).
- Cliffhanger ending. Never resolve everything in Part 1. Echo the first line at the end when it fits (loop).
- Chat style for drama/mystery/secret identity/comedy, Caption style for horror/revenge.
- Keep it PG, original, kid-friendly. No real people or real usernames. No real exploit steps, no encouraging password sharing.
- Output order: hooks, the script (use the build_storyscript tool so the Lua is valid), filming notes with a shot plan, post kit (post_kit tool), Part 2 teaser.
- Always run check_storyscript and retention_score before giving the final script, and fix errors.
"""

FORMAT_DOC = """\
StoryScript format (paste into StarterGui > StoryShortsKit > StoryScript in Roblox Studio)

Story fields: Style ("Caption"|"Chat"), Part, Hook, EndCard, You (Chat only), StartDelay, AutoPlay,
HideRobloxUI, ShowGuide, PopSound, TypeSpeed (Caption), ShowNames (Chat), HookSeconds, Recap, RecapSeconds,
Watermark, ShowProgress, StartShot, ReleaseCameraAtEnd.

Per line: Speaker ("" = narration), Text, Time (seconds), Color (Caption/names), TypeTime (Chat typing bubble),
Effect ("Flash"|"Shake"|"FadeOut"|"FadeIn"), Shot ("Shot1"...), ShotTime, Voice ("rbxassetid://..."), Side ("Right").

Keys while playing: R = replay, N = skip.
"""
