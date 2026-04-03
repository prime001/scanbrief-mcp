"""ScanBrief MCP Server — tech intelligence brief for agents."""

import json
import os

import httpx
from mcp.server.fastmcp import FastMCP

API_BASE = os.getenv("SCANBRIEF_API_URL", "https://scanbrief.dev")

mcp = FastMCP(
    "ScanBrief",
    instructions=(
        "ScanBrief MCP server for tech intelligence. "
        "Use get_latest_brief for today's top tech signals across all topics. "
        "Use scanbrief_devwatch to find signals relevant to YOUR current stack — "
        "pass the technologies, frameworks, and tools you're working with "
        "(e.g. 'python,fastapi,nats,react') and get only the items that matter to you. "
        "Sources: Hacker News, GitHub, ArXiv, Reddit, RSS from 20+ feeds."
    ),
)


@mcp.tool()
async def get_latest_brief() -> str:
    """Get today's ScanBrief — top tech signals deduplicated and scored from 20+ sources.

    Returns the latest daily brief with up to 10 items, each with:
    - rank: position (1 = top signal)
    - title: headline
    - url: link to source
    - source: where it was found (HN, GitHub, ArXiv, etc.)
    - score: relevance score (0-100)
    - summary: AI-generated 2-sentence summary (free tier: top 5 only)
    - pro_only: true for items 6-10 (summaries withheld)
    """
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"{API_BASE}/api/brief/latest")
            resp.raise_for_status()
            return json.dumps(resp.json(), indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
async def get_brief_item(rank: int) -> str:
    """Get a specific item from today's brief by rank (1-10).

    Args:
        rank: The item rank (1 = top signal, 10 = lowest).
    """
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(f"{API_BASE}/api/brief/latest")
            resp.raise_for_status()
            data = resp.json()
            items = data.get("items", [])
            for item in items:
                if item["rank"] == rank:
                    return json.dumps(item, indent=2)
            return json.dumps({"error": f"No item at rank {rank}. Valid ranks: 1-{len(items)}"})
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
async def scanbrief_devwatch(stack: str, days: int = 1) -> str:
    """Get tech signals relevant to your current stack or project.

    Searches today's 150+ ingested items (from HN, GitHub, ArXiv, Reddit, RSS feeds)
    and returns only those matching your technologies. Use this to stay aware of
    breaking changes, new releases, security advisories, or trending tools in your stack.

    Args:
        stack: Comma-separated technologies to monitor (e.g. "python,fastapi,nats,react,claude").
               Include frameworks, languages, libraries, and tools you use.
        days: How many days back to search (1-7, default 1 for today only).

    Returns:
        Matching items with title, url, summary, score, and which keywords matched.
    """
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{API_BASE}/api/brief/devwatch",
                params={"stack": stack, "days": days},
            )
            resp.raise_for_status()
            data = resp.json()
            if not data.get("items"):
                return json.dumps({
                    "stack": stack.split(","),
                    "message": f"No signals found matching your stack in the last {days} day(s). Your tools are quiet today.",
                    "items": [],
                })
            return json.dumps(data, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


if __name__ == "__main__":
    mcp.run(transport="stdio")
