"""
bot.py — Zenus Discord Bypass Bot
===================================
Commands:
  /bypass  <url>          — bypass a single URL (slash command)
  /bypass_batch <urls>    — bypass multiple URLs separated by spaces/newlines
  !bypass  <url>          — same, prefix version
  !bypass_batch <urls>    — same, prefix version
  /supported              — list all supported domains
  /help                   — show help

Setup:
  1. Copy .env.example → .env and fill in your bot token.
  2. pip install -r requirements.txt
  3. python bot.py
"""

import os
import asyncio
import re
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

import bypass as bpmod

# ── config ────────────────────────────────────────────────────────────
load_dotenv()

TOKEN          = os.getenv("DISCORD_TOKEN", "")
PREFIX         = os.getenv("PREFIX", "!")
MAX_BATCH      = int(os.getenv("MAX_BATCH", "10"))   # max URLs per batch request
COOLDOWN_SECS  = int(os.getenv("COOLDOWN_SECS", "5"))
COLOR_OK       = 0x34D399   # green
COLOR_ERR      = 0xF87171   # red
COLOR_INFO     = 0x22D3EE   # cyan

if not TOKEN:
    raise SystemExit("❌  DISCORD_TOKEN not set. Copy .env.example → .env and add your token.")

# ── bot setup ─────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)
tree = bot.tree


# ── helpers ───────────────────────────────────────────────────────────

def extract_urls(text: str) -> list[str]:
    """Pull URLs out of a string (space/newline/comma separated)."""
    raw = re.split(r"[\s,]+", text.strip())
    return [u for u in raw if u and (u.startswith("http") or "." in u)][:MAX_BATCH]


def bypass_embed(url: str, result: dict) -> discord.Embed:
    if result["success"]:
        embed = discord.Embed(
            title="✅ Bypass Successful",
            color=COLOR_OK,
            timestamp=datetime.utcnow(),
        )
        embed.add_field(name="Original", value=f"```{url}```", inline=False)
        embed.add_field(name="Bypassed URL", value=result["result"], inline=False)
    else:
        embed = discord.Embed(
            title="❌ Bypass Failed",
            description=result["error"],
            color=COLOR_ERR,
            timestamp=datetime.utcnow(),
        )
        embed.add_field(name="URL", value=f"```{url}```", inline=False)
    embed.set_footer(text="Powered by izen.lol • Zenus Bypass Bot")
    return embed


def batch_embed(results: list[dict]) -> discord.Embed:
    ok  = [r for r in results if r["success"]]
    err = [r for r in results if not r["success"]]
    embed = discord.Embed(
        title=f"Batch Bypass — {len(ok)}/{len(results)} succeeded",
        color=COLOR_OK if ok else COLOR_ERR,
        timestamp=datetime.utcnow(),
    )
    for r in ok:
        embed.add_field(
            name=f"✅ {r['url'][:50]}{'…' if len(r['url'])>50 else ''}",
            value=r["result"],
            inline=False,
        )
    for r in err:
        embed.add_field(
            name=f"❌ {r['url'][:50]}{'…' if len(r['url'])>50 else ''}",
            value=r["error"],
            inline=False,
        )
    embed.set_footer(text="Powered by izen.lol • Zenus Bypass Bot")
    return embed


async def run_bypass(url: str) -> dict:
    """Run the blocking bypass() in a thread so the bot stays responsive."""
    loop = asyncio.get_event_loop()
    res  = await loop.run_in_executor(None, bpmod.bypass, url)
    return {"url": url, **res}


# ── events ────────────────────────────────────────────────────────────

@bot.event
async def on_ready():
    await tree.sync()
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name=f"{PREFIX}bypass | /bypass",
        )
    )
    print(f"✅  Logged in as {bot.user} (ID: {bot.user.id})")
    print(f"    Prefix : {PREFIX}    |    Slash commands synced")
    print(f"    Supports {len(bpmod.SUPPORTED_DOMAINS)} domains via izen.lol")


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.reply(
            embed=discord.Embed(
                description=f"⏳ Slow down! Try again in **{error.retry_after:.1f}s**.",
                color=COLOR_ERR,
            ),
            mention_author=False,
        )
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.reply(
            embed=discord.Embed(
                description=f"Usage: `{PREFIX}bypass <url>`",
                color=COLOR_ERR,
            ),
            mention_author=False,
        )


# ── slash: /bypass ────────────────────────────────────────────────────

@tree.command(name="bypass", description="Bypass a link shortener / ad-gate URL")
@app_commands.describe(url="The link-shortener URL to bypass")
async def slash_bypass(interaction: discord.Interaction, url: str):
    await interaction.response.defer(thinking=True)
    result = await run_bypass(url)
    await interaction.followup.send(embed=bypass_embed(url, result))


# ── slash: /bypass_batch ──────────────────────────────────────────────

@tree.command(name="bypass_batch", description=f"Bypass up to {MAX_BATCH} URLs at once (space/newline separated)")
@app_commands.describe(urls="URLs separated by spaces or newlines")
async def slash_bypass_batch(interaction: discord.Interaction, urls: str):
    url_list = extract_urls(urls)
    if not url_list:
        await interaction.response.send_message(
            embed=discord.Embed(description="No valid URLs found.", color=COLOR_ERR),
            ephemeral=True,
        )
        return
    await interaction.response.defer(thinking=True)
    tasks   = [run_bypass(u) for u in url_list]
    results = await asyncio.gather(*tasks)
    await interaction.followup.send(embed=batch_embed(list(results)))


# ── slash: /supported ─────────────────────────────────────────────────

@tree.command(name="supported", description="List all supported link-shortener domains")
async def slash_supported(interaction: discord.Interaction):
    domains = sorted(bpmod.SUPPORTED_DOMAINS)
    chunks  = [domains[i:i+30] for i in range(0, len(domains), 30)]
    embed   = discord.Embed(
        title=f"Supported Domains ({len(domains)} total)",
        description="\n".join(f"`{d}`" for d in chunks[0]),
        color=COLOR_INFO,
    )
    if len(chunks) > 1:
        embed.add_field(
            name="More…",
            value="\n".join(f"`{d}`" for d in chunks[1]),
            inline=False,
        )
    embed.set_footer(text="Zenus Bypass Bot • izen.lol")
    await interaction.response.send_message(embed=embed, ephemeral=True)


# ── slash: /help ──────────────────────────────────────────────────────

@tree.command(name="help", description="Show bot commands and usage")
async def slash_help(interaction: discord.Interaction):
    embed = discord.Embed(
        title="Zenus Bypass Bot — Help",
        color=COLOR_INFO,
        description=(
            "Bypass link shorteners and ad-gate URLs using [izen.lol](https://izen.lol).\n"
            "No API key required — works on 100+ services."
        ),
    )
    embed.add_field(
        name="Slash Commands",
        value=(
            "`/bypass <url>` — Bypass a single URL\n"
            f"`/bypass_batch <urls>` — Bypass up to {MAX_BATCH} URLs at once\n"
            "`/supported` — List all supported domains\n"
            "`/help` — This message"
        ),
        inline=False,
    )
    embed.add_field(
        name="Prefix Commands",
        value=(
            f"`{PREFIX}bypass <url>` — Bypass a single URL\n"
            f"`{PREFIX}bypass_batch <urls>` — Batch bypass\n"
            f"`{PREFIX}supported` — Supported domains"
        ),
        inline=False,
    )
    embed.add_field(
        name="Supported Services",
        value=(
            "Linkvertise, Work.ink, Lootlabs, Lockr, Sub2Unlock, "
            "Pastebin, Rekonise, and 100+ more."
        ),
        inline=False,
    )
    embed.set_footer(text="Zenus Bypass Bot • izen.lol")
    await interaction.response.send_message(embed=embed, ephemeral=True)


# ── prefix: !bypass ───────────────────────────────────────────────────

@bot.command(name="bypass")
@commands.cooldown(1, COOLDOWN_SECS, commands.BucketType.user)
async def prefix_bypass(ctx: commands.Context, *, url: str = ""):
    if not url:
        await ctx.reply(
            embed=discord.Embed(
                description=f"Usage: `{PREFIX}bypass <url>`", color=COLOR_ERR
            ),
            mention_author=False,
        )
        return
    async with ctx.typing():
        result = await run_bypass(url.strip())
    await ctx.reply(embed=bypass_embed(url.strip(), result), mention_author=False)


# ── prefix: !bypass_batch ─────────────────────────────────────────────

@bot.command(name="bypass_batch")
@commands.cooldown(1, COOLDOWN_SECS * 2, commands.BucketType.user)
async def prefix_bypass_batch(ctx: commands.Context, *, raw: str = ""):
    url_list = extract_urls(raw)
    if not url_list:
        await ctx.reply(
            embed=discord.Embed(description="No valid URLs found.", color=COLOR_ERR),
            mention_author=False,
        )
        return
    async with ctx.typing():
        tasks   = [run_bypass(u) for u in url_list]
        results = await asyncio.gather(*tasks)
    await ctx.reply(embed=batch_embed(list(results)), mention_author=False)


# ── prefix: !supported ────────────────────────────────────────────────

@bot.command(name="supported")
async def prefix_supported(ctx: commands.Context):
    domains = sorted(bpmod.SUPPORTED_DOMAINS)
    embed = discord.Embed(
        title=f"Supported Domains ({len(domains)} total)",
        description="\n".join(f"`{d}`" for d in domains[:40]),
        color=COLOR_INFO,
    )
    embed.set_footer(text="Zenus Bypass Bot • izen.lol")
    await ctx.reply(embed=embed, mention_author=False)


# ── prefix: !help ─────────────────────────────────────────────────────

@bot.command(name="help")
async def prefix_help(ctx: commands.Context):
    embed = discord.Embed(
        title="Zenus Bypass Bot — Help",
        color=COLOR_INFO,
        description="Bypass link shorteners instantly. No API key needed.",
    )
    embed.add_field(
        name="Commands",
        value=(
            f"`{PREFIX}bypass <url>`\n"
            f"`{PREFIX}bypass_batch <url1> <url2> …`\n"
            f"`{PREFIX}supported`\n"
            "or use `/bypass`, `/bypass_batch`, `/supported` (slash commands)"
        ),
        inline=False,
    )
    await ctx.reply(embed=embed, mention_author=False)


# ── entry ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    bot.run(TOKEN)
