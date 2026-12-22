"""Run: python test_storykit.py"""
import re
import storykit as sk

try:
    from lupa import LuaRuntime
    _lua = LuaRuntime()
    _load = _lua.eval('function(c) local f, e = load(c) if f then return "OK" else return e end end')
except Exception:  # lupa is optional
    _load = None


def lua_ok(code: str) -> str:
    return _load(code) if _load else "SKIPPED"


LINES = [
    {"speaker": "", "text": "Friday night. Our usual group chat."},
    {"speaker": "Zoe", "text": "ok who's coming to Brookhaven tonight??", "type_time": 1},
    {"speaker": "Kai", "text": "me!!", "type_time": 0.6},
    {"speaker": "Ava", "text": 'Me too. Wait, why does it say "5 members"?'},
    {"speaker": "Zoe", "text": "lol you're glitching, it's 4"},
    {"speaker": "Ava", "text": "Open the member list."},
    {"speaker": "Kai", "text": "...I see it too.", "type_time": 1.2},
    {"speaker": "", "text": "A fifth name. No profile picture.", "effect": "Shake"},
    {"speaker": "Unknown", "text": "I've been here since the beginning.", "type_time": 1.8},
    {"speaker": "Zoe", "text": "Kai this isn't funny."},
    {"speaker": "Kai", "text": "I didn't add anyone. I swear."},
    {"speaker": "Unknown", "text": "Ask Zoe why her name is on the list twice.", "type_time": 2},
    {"speaker": "", "text": "Zoe was typing...", "effect": "FadeOut"},
    {"speaker": "Zoe", "text": "ok who's coming to Brookhaven tonight??", "type_time": 1},
]


def test_build_check_score():
    r = sk.build_storyscript("Chat", "PART 1", "My group chat has 5 people. We're only 4.", LINES,
                             end_card="Follow for Part 2. Who is #5?", you="Ava",
                             options={"watermark": "@test", "show_progress": True})
    lua = r["lua"]
    assert lua.startswith("return {"), lua[:40]
    assert 'You = "Ava"' in lua and 'Watermark = "@test"' in lua and "ShowProgress = true" in lua
    assert 'Text = "Me too. Wait, why does it say \\"5 members\\"?"' in lua, "quotes must be escaped"
    assert lua_ok(lua) in ("OK", "SKIPPED"), lua_ok(lua)

    c = sk.check_storyscript(lua)
    assert c["ok"], c
    assert c["line_count"] == 14, c
    assert 25 <= c["estimated_runtime_seconds"] <= 60, c

    s = sk.retention_score(lua)
    assert s["out_of"] == 6 and s["score"] >= 5, s
    v = sk.storyscript_to_voiceover(lua)
    assert v.startswith("[PART 1]") and "[HOOK]" in v and "AVA:" in v and "[END CARD]" in v, v
    print("build/check/score/voiceover: OK", "| score", s["score"], "/ 6 | runtime", c["estimated_runtime_seconds"], "s")


def test_caption_style_and_colors():
    r = sk.build_storyscript("caption", "PART 1", "Never go to the 2nd floor...", [
        {"speaker": "Narrator", "text": "My cousin dared me to stay the night."},
        {"speaker": "Narrator", "text": "One rule: never go upstairs."},
        {"speaker": "", "text": "Then my own voice called my name.", "effect": "Flash"},
    ])
    assert 'Style = "Caption"' in r["lua"] and "TypeSpeed = 0.025" in r["lua"]
    assert "Color3.fromRGB(255, 120, 200)" in r["lua"]  # auto color
    assert lua_ok(r["lua"]) in ("OK", "SKIPPED")
    print("caption style + auto colors: OK")


def test_errors():
    for bad, msg in [
        (dict(style="Video", part="P", hook="x", lines=[{"text": "a"}]), "style"),
        (dict(style="Chat", part="P", hook="", lines=[{"text": "a"}]), "hook"),
        (dict(style="Chat", part="P", hook="x", lines=[]), "lines"),
        (dict(style="Chat", part="P", hook="x", lines=[{"text": ""}]), "no text"),
        (dict(style="Chat", part="P", hook="x", lines=[{"text": "a", "effect": "Boom"}]), "effect"),
        (dict(style="Chat", part="P", hook="x", lines=[{"text": "a"}] * 41), "Too many"),
    ]:
        try:
            sk.build_storyscript(**bad)
            raise AssertionError(f"expected an error for {msg}")
        except ValueError as e:
            assert msg.lower() in str(e).lower(), (msg, str(e))
    print("input errors rejected clearly: OK")


def test_checker_catches_problems():
    bad = 'return { Style = "Chat", Hook = “Smart”, Lines = { {Speaker = "A", Text = "hi", Time = 2, Effect = "Bang"}, }'
    c = sk.check_storyscript(bad)
    assert not c["ok"]
    joined = " ".join(c["errors"])
    assert "Smart quotes" in joined and "Unbalanced braces" in joined and "Bang" in joined, c
    print("checker catches smart quotes, braces, bad effect: OK")


def test_banks():
    assert len(sk.story_ideas("horror", 3, seed=1)) == 3
    assert len(sk.story_ideas(None, 6, seed=1)) == 6
    assert sk.hook_ideas("nonsense")["genre"] == "drama"
    assert len(sk.series_plan("X", "mystery", 5)["parts"]) == 5
    pk = sk.post_kit("He texted me from MY account...", "mystery", "Brookhaven", "Part 1")
    assert "#brookhaven" in pk["hashtags"] and len(pk["hashtags"]) <= 8, pk
    print("idea/hook/series/post banks: OK")


if __name__ == "__main__":
    test_build_check_score()
    test_caption_style_and_colors()
    test_errors()
    test_checker_catches_problems()
    test_banks()
    print("ALL TESTS PASSED")
