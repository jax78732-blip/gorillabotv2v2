import logging
import os
import time
from datetime import datetime, timezone

import aiohttp
import discord
from discord.ext import commands, tasks

TOKEN = os.getenv("DISCORD_TOKEN") or os.getenv("BOT_TOKEN")
WATCH_URL = os.getenv("WATCH_URL", "https://gorillabot.aclclouds.online")
CHECK_INTERVAL = max(30, int(os.getenv("CHECK_INTERVAL", "60")))
ALERT_CHANNEL_ID = int(os.getenv("ALERT_CHANNEL_ID", "0"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                    handlers=[logging.StreamHandler(), logging.FileHandler("monitor.log", encoding="utf-8")])
log = logging.getLogger("gorillabot")
bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())
last_state = None
last_latency = None
last_checked = None


async def check_website():
    global last_latency, last_checked
    started = time.monotonic()
    last_checked = datetime.now(timezone.utc)
    try:
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(WATCH_URL, allow_redirects=True) as response:
                last_latency = round((time.monotonic() - started) * 1000)
                return 200 <= response.status < 400, response.status
    except Exception as exc:
        last_latency = round((time.monotonic() - started) * 1000)
        log.warning("Website check failed: %s", exc)
        return False, str(exc)


async def alert(message):
    if not ALERT_CHANNEL_ID:
        log.info("Set ALERT_CHANNEL_ID to enable alerts in a Discord channel.")
        return
    channel = bot.get_channel(ALERT_CHANNEL_ID)
    if channel is None:
        try:
            channel = await bot.fetch_channel(ALERT_CHANNEL_ID)
        except Exception:
            log.exception("Cannot access alert channel")
            return
    await channel.send(message)


@tasks.loop(seconds=CHECK_INTERVAL)
async def monitor():
    global last_state
    up, detail = await check_website()
    log.info("Website %s | %s | %s ms", "UP" if up else "DOWN", detail, last_latency)
    if last_state is None:
        last_state = up
        await alert(f"GorillaBot monitor started: website is {'ONLINE' if up else 'OFFLINE'} ({detail}).")
    elif up != last_state:
        last_state = up
        await alert(f"Website status changed: {'🟢 ONLINE' if up else '🔴 OFFLINE'} — {WATCH_URL} ({detail}).")


@monitor.before_loop
async def before_monitor():
    await bot.wait_until_ready()


@bot.event
async def on_ready():
    log.info("Discord bot online as %s", bot.user)
    if not monitor.is_running():
        monitor.start()
    try:
        await bot.tree.sync()
    except Exception:
        log.exception("Could not sync slash commands")


@bot.tree.command(name="ping", description="Check if GorillaBot is online.")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"Pong! {round(bot.latency * 1000)} ms.")


@bot.tree.command(name="website", description="Show the monitored website status.")
async def website(interaction: discord.Interaction):
    if last_state is None:
        result = "First check is still pending."
    else:
        result = f"**Status:** {'ONLINE' if last_state else 'OFFLINE'}\n**URL:** {WATCH_URL}\n**Response:** {last_latency} ms\n**Checked:** {last_checked.strftime('%H:%M:%S UTC')}"
    await interaction.response.send_message(result, ephemeral=True)


@bot.tree.command(name="check", description="Check the website immediately.")
async def check(interaction: discord.Interaction):
    await interaction.response.defer(thinking=True)
    up, detail = await check_website()
    await interaction.followup.send(f"**{WATCH_URL}** — {'ONLINE' if up else 'OFFLINE'} ({detail}, {last_latency} ms)")


if not TOKEN:
    raise RuntimeError("Set DISCORD_TOKEN in ACLClouds environment variables.")
bot.run(TOKEN)
