# Roblox Story Shorts: a Claude connector

Gives Claude 8 tools for writing viral Roblox story shorts:

| Tool | What it does |
|---|---|
| `build_storyscript` | Turns a story into **valid Lua** for the Story Shorts Roblox Studio kit (handles quotes, colors, timing) |
| `check_storyscript` | Finds mistakes: smart quotes, missing braces, bad effects, long lines, runtime |
| `retention_score` | Scores a story out of 6 (hook, length, pacing, midpoint re-hook, cliffhanger, loop ending) with tips |
| `storyscript_to_voiceover` | Plain voiceover script with speaker tags and pauses |
| `story_ideas`, `hook_ideas`, `series_plan` | Premises, hook examples, 3 or 5 part series arcs |
| `post_kit` | Title check, hashtags, comment bait |

It also includes 2 prompts (Write a Roblox story short, Improve my Roblox story) and 2 resources (the story rules, the StoryScript format).

The tools don't store anything or touch your accounts. They only build, check, and score text.

---

## Option A: Claude Desktop on your own computer (easiest)

1. Install Python 3.10+ and run: `pip install -r requirements.txt`
2. Open Claude Desktop > Settings > Developer > Edit Config, and add:

```json
{
  "mcpServers": {
    "roblox-story-shorts": {
      "command": "python",
      "args": ["C:/full/path/to/roblox-story-connector/server.py"]
    }
  }
}
```
(On Mac/Linux use the real path, and `python3` if needed.)

3. Restart Claude Desktop. The tools show up under the tools/hammer icon.

## Option B: Connector for claude.ai (website and phone)

claude.ai can only reach servers on the internet, so you need to host this. Any host that runs Python or Docker works. Example with Render:

1. Put this folder in a GitHub repo.
2. On render.com choose **New > Blueprint**, pick the repo. It reads `render.yaml`.
3. When it's live, open the service's **Environment** tab and copy the value of `MCP_PATH` (random letters).
4. Your connector URL is: `https://YOUR-SERVICE.onrender.com/` + that value.
   Example: `https://roblox-story-shorts.onrender.com/k3j9x...`
5. In Claude: **Settings > Connectors > Add custom connector**, give it a name, paste the URL.
   (Menu names may differ a little. Custom connectors may need a paid plan.)
6. In a chat, turn the connector on, then ask: *"Write a Brookhaven mystery text message story, Part 1."*

Notes:
- The random `MCP_PATH` is the only lock. Anyone with the URL can use the tools, so don't share it. The tools are harmless, but don't put private info in your stories.
- Free hosting plans often go to sleep when unused, so the first request can be slow.
- Locally you can test with `python server.py --http` and open `http://localhost:8000/health`.

## Tests

```
pip install -r requirements.txt lupa httpx
python test_storykit.py   # logic
python test_mcp.py        # real MCP protocol over stdio and HTTP
```

## Using the story in Roblox Studio

Paste the Lua from `build_storyscript` into `StarterGui > StoryShortsKit > StoryScript`
(created by InstallChatKit.lua / InstallCaptionKit.lua, or the Studio plugin).
