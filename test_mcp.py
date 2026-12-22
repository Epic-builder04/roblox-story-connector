"""End-to-end test over the real MCP protocol. Run: python test_mcp.py"""
import asyncio
import json
import os
import subprocess
import sys
import time

import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client

ARGS = {
    "style": "Chat", "part": "PART 1", "hook": "My group chat has 5 people. We're only 4.",
    "end_card": "Follow for Part 2. Who is #5?", "you": "Ava",
    "lines": [
        {"speaker": "", "text": "Friday night. Our usual group chat."},
        {"speaker": "Zoe", "text": "ok who's coming to Brookhaven tonight??", "type_time": 1},
        {"speaker": "Kai", "text": "me!!"},
        {"speaker": "Ava", "text": "Wait, why does it say 5 members?"},
        {"speaker": "Zoe", "text": "lol you're glitching, it's 4"},
        {"speaker": "Ava", "text": "Open the member list."},
        {"speaker": "Kai", "text": "...I see it too."},
        {"speaker": "", "text": "A fifth name. No profile picture.", "effect": "Shake"},
        {"speaker": "Unknown", "text": "I've been here since the beginning.", "type_time": 1.8},
        {"speaker": "Zoe", "text": "Kai this isn't funny."},
        {"speaker": "Kai", "text": "I didn't add anyone. I swear."},
        {"speaker": "Unknown", "text": "Ask Zoe why her name is on the list twice."},
        {"speaker": "", "text": "Zoe was typing...", "effect": "FadeOut"},
        {"speaker": "Zoe", "text": "ok who's coming to Brookhaven tonight??"},
    ],
    "options": {"watermark": "@test", "show_progress": True},
}


def text_of(result):
    assert not result.isError, result
    return "".join(c.text for c in result.content if getattr(c, "type", "") == "text")


async def exercise(session: ClientSession, label: str):
    await session.initialize()
    tools = {t.name: t for t in (await session.list_tools()).tools}
    expected = {"story_ideas", "hook_ideas", "series_plan", "build_storyscript", "check_storyscript",
                "retention_score", "storyscript_to_voiceover", "post_kit"}
    assert expected <= set(tools), set(tools)
    assert all(t.annotations and t.annotations.readOnlyHint for t in tools.values())

    prompts = {p.name for p in (await session.list_prompts()).prompts}
    assert {"write_roblox_story", "improve_roblox_story"} <= prompts, prompts
    resources = {str(r.uri) for r in (await session.list_resources()).resources}
    assert {"roblox://story-rules", "roblox://storyscript-format"} <= resources, resources

    built = json.loads(text_of(await session.call_tool("build_storyscript", ARGS)))
    assert built.get("lua", "").startswith("return {"), built
    lua = built["lua"]

    checked = json.loads(text_of(await session.call_tool("check_storyscript", {"lua": lua})))
    assert checked["ok"], checked
    scored = json.loads(text_of(await session.call_tool("retention_score", {"lua": lua})))
    assert scored["score"] >= 5, scored
    vo = text_of(await session.call_tool("storyscript_to_voiceover", {"lua": lua}))
    assert "[HOOK]" in vo
    ideas = json.loads(text_of(await session.call_tool("story_ideas", {"genre": "horror", "count": 3})))
    assert len(ideas["ideas"]) == 3, ideas
    pk = json.loads(text_of(await session.call_tool("post_kit", {"title": "Group chat", "game": "Brookhaven", "part": "Part 1"})))
    assert "#brookhaven" in pk["hashtags"]

    # bad input comes back as a clear error, not a crash
    bad = json.loads(text_of(await session.call_tool("build_storyscript", {**ARGS, "lines": [{"text": "x", "effect": "Flash"}] * 41})))
    assert bad["lua"] is None and "Too many" in bad["error"], bad

    rules = await session.read_resource("roblox://story-rules")
    assert "Hook in the first 2 seconds" in rules.contents[0].text
    prompt = await session.get_prompt("write_roblox_story", {"genre": "horror", "style": "Caption", "game": "Berry Avenue"})
    assert "Berry Avenue" in prompt.messages[0].content.text

    print(f"[{label}] {len(tools)} tools, {len(prompts)} prompts, {len(resources)} resources; build -> check -> score ({scored['score']}/6) OK")


async def stdio_test():
    params = StdioServerParameters(command=sys.executable, args=["server.py"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await exercise(s, "stdio / Claude Desktop")


async def http_test():
    port = "8765"
    env = {**os.environ, "PORT": port, "MCP_PATH": "mcp-secret123"}
    proc = subprocess.Popen([sys.executable, "server.py", "--http"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                if httpx.get(f"http://127.0.0.1:{port}/health", timeout=1).text == "ok":
                    break
            except Exception:
                time.sleep(0.2)
        else:
            raise RuntimeError("server did not start")
        # pretend to be reached through a public domain (like on Render)
        hdr = {"Host": "my-roblox-story.onrender.com"}
        wrong = httpx.post(f"http://127.0.0.1:{port}/mcp", json={}, headers=hdr, timeout=5)
        assert wrong.status_code == 404, f"default /mcp path should be hidden, got {wrong.status_code}"
        async with streamablehttp_client(f"http://127.0.0.1:{port}/mcp-secret123", headers=hdr) as (r, w, _):
            async with ClientSession(r, w) as s:
                await exercise(s, "http / claude.ai connector")
    finally:
        proc.terminate()


asyncio.run(stdio_test())
asyncio.run(http_test())
print("MCP END-TO-END TESTS PASSED")
