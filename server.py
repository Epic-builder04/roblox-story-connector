"""Roblox Story Shorts - a Claude connector (MCP server).

Run locally for Claude Desktop (stdio):   python server.py
Run as a web server for claude.ai:        python server.py --http
"""
from __future__ import annotations

import argparse
import os
from typing import Any, Literal, Optional

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field
from starlette.requests import Request
from starlette.responses import PlainTextResponse

import storykit

MCP_PATH = os.environ.get("MCP_PATH", "/mcp").strip() or "/mcp"
if not MCP_PATH.startswith("/"):
    MCP_PATH = "/" + MCP_PATH

mcp = FastMCP(
    "Roblox Story Shorts",
    instructions=(
        "Tools for writing viral Roblox story shorts (YouTube Shorts / TikTok). "
        "Write the story yourself, then use build_storyscript to produce valid Lua for the "
        "Story Shorts Roblox Studio kit, check_storyscript and retention_score to review it, "
        "post_kit for titles/hashtags, and storyscript_to_voiceover for a voice script. "
        "Read the roblox://story-rules resource before writing."
    ),
    host="0.0.0.0",
    port=int(os.environ.get("PORT", "8000")),
    streamable_http_path=MCP_PATH,
    stateless_http=True,
)

READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


class StoryLine(BaseModel):
    speaker: str = Field("", description='Who talks. Use "" for narration.')
    text: str = Field(..., description="What is said. Aim for 12 words or fewer.")
    time: Optional[float] = Field(None, description="Seconds the line stays. Leave out to auto-calculate.")
    color: Optional[str] = Field(None, description='Optional hex color like "#FF78C8". Auto-assigned per speaker if omitted.')
    type_time: Optional[float] = Field(None, description="Chat only: seconds the typing '...' bubble shows for other people.")
    effect: Optional[Literal["Flash", "Shake", "FadeOut", "FadeIn"]] = Field(None, description="Screen effect on this line. Use sparingly.")
    shot: Optional[str] = Field(None, description='Saved camera shot name, e.g. "Shot2". Only if the user saved shots.')
    shot_time: Optional[float] = Field(None, description="Seconds for the camera move.")
    voice: Optional[str] = Field(None, description='Roblox audio id like "rbxassetid://123", only if the user provided one.')
    side: Optional[Literal["Left", "Right"]] = Field(None, description="Chat only: force the message side.")


class StoryOptions(BaseModel):
    start_delay: Optional[float] = None
    type_speed: Optional[float] = Field(None, description="Caption style seconds per letter.")
    hook_seconds: Optional[float] = Field(None, description="Hide the hook after this many seconds.")
    recap: Optional[str] = Field(None, description='For Part 2+: "Previously: ..."')
    recap_seconds: Optional[float] = None
    watermark: Optional[str] = Field(None, description="Channel name, only if the user gave one.")
    show_progress: Optional[bool] = None
    show_guide: Optional[bool] = None
    start_shot: Optional[str] = None
    pop_sound: Optional[str] = Field(None, description="Roblox audio id, only if the user provided one.")


@mcp.tool(annotations=READ_ONLY)
def story_ideas(genre: Optional[str] = None, count: int = 5) -> dict:
    """Get fresh story premises for Roblox story shorts.

    genre: drama, mystery, horror, comedy, revenge, or secret identity (omit to mix).
    Each idea includes the best style (Chat or Caption), an example hook, and a twist to try.
    """
    return {"ideas": storykit.story_ideas(genre, count)}


@mcp.tool(annotations=READ_ONLY)
def hook_ideas(genre: Optional[str] = None, count: int = 5) -> dict:
    """Get example scroll-stopping hooks for a genre, plus the rules for a good hook.

    Use as inspiration. Always write fresh hooks for the user's own story.
    """
    return storykit.hook_ideas(genre, count)


@mcp.tool(annotations=READ_ONLY)
def series_plan(title: str, genre: Optional[str] = None, parts: int = 3) -> dict:
    """Get a 3-part or 5-part series arc with a continuity checklist and twist options.

    Fill in the beats yourself using the user's characters and mystery.
    """
    return storykit.series_plan(title, genre, parts)


@mcp.tool(annotations=READ_ONLY)
def build_storyscript(
    style: Literal["Caption", "Chat"],
    part: str,
    hook: str,
    lines: list[StoryLine],
    end_card: str = "Follow for Part 2!",
    you: Optional[str] = None,
    options: Optional[StoryOptions] = None,
) -> dict:
    """Build a valid StoryScript (Lua) for the Story Shorts Roblox Studio kit.

    Pass the story as structured lines and get back Lua that pastes into
    StarterGui > StoryShortsKit > StoryScript. Handles quoting, colors, and timing so the Lua is always valid.
    Chat style: set `you` to the person whose messages show on the right in blue.
    Returns {"lua": "...", "warnings": [...]}.
    """
    try:
        return storykit.build_storyscript(
            style=style,
            part=part,
            hook=hook,
            lines=[ln.model_dump(exclude_none=True) for ln in lines],
            end_card=end_card,
            you=you,
            options=options.model_dump(exclude_none=True) if options else None,
        )
    except ValueError as e:
        return {"lua": None, "error": str(e), "warnings": []}


@mcp.tool(annotations=READ_ONLY)
def check_storyscript(lua: str) -> dict:
    """Check a StoryScript (Lua) for mistakes: bad quotes/braces, missing fields, long lines, bad effects, runtime.

    Returns {"ok", "errors", "warnings", "line_count", "estimated_runtime_seconds", "camera_shots_used"}.
    Fix every error before giving the script to the user.
    """
    return storykit.check_storyscript(lua)


@mcp.tool(annotations=READ_ONLY)
def retention_score(lua: str) -> dict:
    """Score a StoryScript out of 6 for retention: short hook, 10-18 lines, short lines, midpoint re-hook,
    cliffhanger, and loop ending. Returns tips for every failed check. A quick heuristic, not a guarantee."""
    return storykit.retention_score(lua)


@mcp.tool(annotations=READ_ONLY)
def storyscript_to_voiceover(lua: str) -> str:
    """Turn a StoryScript (Lua) into a plain-text voiceover script with speaker tags and pause marks."""
    return storykit.storyscript_to_voiceover(lua)


@mcp.tool(annotations=READ_ONLY)
def post_kit(title: str, genre: Optional[str] = None, game: Optional[str] = None, part: Optional[str] = None) -> dict:
    """Get the video title check, hashtags (5-8), and comment-bait advice for posting a story short.

    game: e.g. Brookhaven, Berry Avenue, Bloxburg. part: e.g. "Part 1".
    """
    return storykit.post_kit(title, genre, game, part)


@mcp.resource("roblox://story-rules", mime_type="text/plain")
def story_rules() -> str:
    """The viral story short rules: hooks, pacing, retention, safety, and output order."""
    return storykit.STORY_RULES


@mcp.resource("roblox://storyscript-format", mime_type="text/plain")
def storyscript_format() -> str:
    """Reference for every StoryScript field the Roblox Studio kit understands."""
    return storykit.FORMAT_DOC


@mcp.prompt(title="Write a Roblox story short")
def write_roblox_story(genre: str = "mystery", style: str = "Chat", game: str = "Brookhaven") -> str:
    """Write a viral Roblox story short using the connector's tools."""
    return (
        f"Write a viral Roblox story short. Genre: {genre}. Style: {style}. Filmed in: {game}. "
        "Part 1 of a series.\n\n" + storykit.STORY_RULES +
        "\nFirst give 3 hook options and pick one. Then write the story, call build_storyscript, "
        "check_storyscript, and retention_score, fix any problems, and finish with filming notes, post_kit, and a Part 2 teaser."
    )


@mcp.prompt(title="Improve my Roblox story")
def improve_roblox_story(story: str) -> str:
    """Improve a story the user already wrote."""
    return (
        "Improve this Roblox story short. Keep my idea and characters. Fix the hook first, cut filler lines, "
        "sharpen the twist, add a midpoint re-hook, then return it with build_storyscript and check it with "
        "check_storyscript and retention_score. Tell me what you changed.\n\n" + storykit.STORY_RULES +
        "\nMy story:\n" + story
    )


@mcp.custom_route("/health", methods=["GET"])
async def health(_: Request) -> PlainTextResponse:
    return PlainTextResponse("ok")


def main() -> None:
    parser = argparse.ArgumentParser(description="Roblox Story Shorts connector")
    parser.add_argument("--http", action="store_true", help="Run as a web server (for claude.ai connectors)")
    args = parser.parse_args()
    http = args.http or os.environ.get("MCP_TRANSPORT", "").lower() == "http"
    mcp.run(transport="streamable-http" if http else "stdio")


if __name__ == "__main__":
    main()
