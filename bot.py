import os
import re
import math
import logging
import discord
from discord.ext import commands
from dotenv import load_dotenv
from lmstudio_client import LMStudioClient

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
MONITOR_CHANNEL_ID = os.getenv("MONITOR_CHANNEL_ID")
OUTPUT_CHANNEL_ID = os.getenv("OUTPUT_CHANNEL_ID")

LMSTUDIO_API_URL = os.getenv("LMSTUDIO_API_URL", "http://localhost:1234/v1")
LMSTUDIO_MODEL = os.getenv("LMSTUDIO_MODEL", "meta-llama-3-8b-instruct")
SYSTEM_PROMPT = os.getenv("SYSTEM_PROMPT")

try:
    PROXIMITY_THRESHOLD = float(os.getenv("PROXIMITY_THRESHOLD", "300"))
    LOW_HP_THRESHOLD = float(os.getenv("LOW_HP_THRESHOLD", "10"))
except ValueError:
    PROXIMITY_THRESHOLD = 300.0
    LOW_HP_THRESHOLD = 10.0

# Initialize LMStudio Client
lmstudio_client = LMStudioClient(
    base_url=LMSTUDIO_API_URL,
    model=LMSTUDIO_MODEL,
    system_prompt=SYSTEM_PROMPT
)

# Regex to parse coordinate line:
# Example: Re_Nameco [overworld] X=1296 Y=66 Z=0 HP=20 Respawn(X=1290 Y=64 Z=10)
# Supports integers and decimals for coordinates and HP.
PLAYER_PATTERN = re.compile(
    r"(\S+)\s+\[([^\]]+)\]\s+X=(-?\d+(?:\.\d+)?)\s+Y=(-?\d+(?:\.\d+)?)\s+Z=(-?\d+(?:\.\d+)?)\s+HP=(\d+(?:\.\d+)?)\s+Respawn\(X=(-?\d+(?:\.\d+)?)\s+Y=(-?\d+(?:\.\d+)?)\s+Z=(-?\d+(?:\.\d+)?)\)"
)

# Initialize Bot
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)

def parse_player_report(text: str):
    """
    Parses raw report text to extract players list, categorizing into Friends and Enemies.
    """
    friends = []
    enemies = []
    current_team = None

    lines = text.split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Detect Team markers
        if "[Friends]" in line or "Friends" in line:
            current_team = "friends"
            continue
        elif "[Enemies]" in line or "Enemies" in line:
            current_team = "enemies"
            continue

        match = PLAYER_PATTERN.search(line)
        if match:
            player_info = {
                "name": match.group(1),
                "dimension": match.group(2),
                "x": float(match.group(3)),
                "y": float(match.group(4)),
                "z": float(match.group(5)),
                "hp": float(match.group(6)),
                "respawn_x": float(match.group(7)),
                "respawn_y": float(match.group(8)),
                "respawn_z": float(match.group(9)),
                "team": "Friend" if current_team == "friends" else "Enemy"
            }
            if current_team == "friends":
                friends.append(player_info)
            elif current_team == "enemies":
                enemies.append(player_info)

    return friends, enemies

def generate_proximity_and_hp_alerts(friends, enemies):
    """
    Performs distance calculations between friends and enemies in the same dimension
    and checks for low health status.
    """
    alerts = []

    # 1. Low HP checks for friends
    for f in friends:
        if f["hp"] <= LOW_HP_THRESHOLD:
            alerts.append(f"⚠️ [低HP警告] 味方 {f['name']} の残りHPが少ないです！ (HP: {f['hp']}/20) 座標: [{f['dimension']}] X={f['x']:.0f} Y={f['y']:.0f} Z={f['z']:.0f}")

    # 2. Distance alerts between friends and enemies
    for f in friends:
        for e in enemies:
            # Distance calculations are only valid in the same dimension
            if f["dimension"].lower() == e["dimension"].lower():
                dist = math.sqrt(
                    (f["x"] - e["x"]) ** 2 +
                    (f["y"] - e["y"]) ** 2 +
                    (f["z"] - e["z"]) ** 2
                )
                if dist <= PROXIMITY_THRESHOLD:
                    alerts.append(
                        f"🚨 [接近アラート] 味方 {f['name']} と 敵 {e['name']} が接近中！\n"
                        f"  - 距離: {dist:.1f} ブロック\n"
                        f"  - 味方: [{f['dimension']}] X={f['x']:.0f} Y={f['y']:.0f} Z={f['z']:.0f} (HP: {f['hp']})\n"
                        f"  - 敵: [{e['dimension']}] X={e['x']:.0f} Y={e['y']:.0f} Z={e['z']:.0f} (HP: {e['hp']})"
                    )

    return "\n".join(alerts) if alerts else "（システムによる緊急の接近アラートや低HP警告は検出されませんでした）"

async def process_report(message: discord.Message, text_content: str):
    """
    Helper function to parse the report, call LMStudio, and post the output.
    """
    # Parse report
    friends, enemies = parse_player_report(text_content)
    
    # Calculate proximity warnings
    proximity_alerts = generate_proximity_and_hp_alerts(friends, enemies)

    # Determine which channel to send the analysis results to
    output_channel = message.channel
    if OUTPUT_CHANNEL_ID:
        try:
            target_chan = bot.get_channel(int(OUTPUT_CHANNEL_ID))
            if target_chan:
                output_channel = target_chan
        except ValueError:
            logger.warning("OUTPUT_CHANNEL_ID is not a valid integer. Using current channel.")

    # Send status and start typing indicator
    async with output_channel.typing():
        try:
            analysis = await lmstudio_client.analyze_report(text_content, proximity_alerts)
            
            # Format output inside a Discord Embed
            embed = discord.Embed(
                title="⚔️ Minecraft リアルタイム戦況分析",
                description=analysis,
                color=discord.Color.dark_red() if "🚨" in proximity_alerts or "⚠️" in proximity_alerts else discord.Color.orange()
            )
            embed.set_footer(text=f"LMStudio Analyzer | モデル: {LMSTUDIO_MODEL}")
            
            # If the response is extremely long, split description or send as message
            if len(analysis) > 4096:
                # Fallback to plain text split if it exceeds Embed limits
                for chunk in [analysis[i:i+1900] for i in range(0, len(analysis), 1900)]:
                    await output_channel.send(f"**[戦況分析レポート]**\n{chunk}")
            else:
                await output_channel.send(embed=embed)
                
        except Exception as e:
            error_msg = f"❌ **LMStudioでの分析中にエラーが発生しました**\n{str(e)}"
            await output_channel.send(error_msg)

@bot.event
async def on_ready():
    logger.info(f"Bot is ready! Logged in as {bot.user}")
    print(f"========================================\n"
          f"Bot Name: {bot.user.name}\n"
          f"Bot ID:   {bot.user.id}\n"
          f"========================================")

@bot.event
async def on_message(message: discord.Message):
    # Ignore messages sent by the bot itself
    if message.author == bot.user:
        return

    # Check if the message matches the monitored channel
    is_monitored_channel = False
    if MONITOR_CHANNEL_ID:
        try:
            is_monitored_channel = (message.channel.id == int(MONITOR_CHANNEL_ID))
        except ValueError:
            logger.warning("MONITOR_CHANNEL_ID is not a valid integer.")

    # We process the message if:
    # 1. It is in the monitored channel and sent by a webhook OR
    # 2. It contains the Player Report signature (allows manual testing/pasting)
    is_webhook = (message.webhook_id is not None)
    is_player_report = "--- Player Report" in message.content

    if (is_monitored_channel and is_webhook) or is_player_report:
        logger.info(f"Detected player report message in #{message.channel.name}")
        
        # Accumulate text content from raw body and embeds
        full_content = message.content or ""
        for embed in message.embeds:
            parts = []
            if embed.title:
                parts.append(embed.title)
            if embed.description:
                parts.append(embed.description)
            for field in embed.fields:
                parts.append(f"{field.name}: {field.value}")
            full_content += "\n" + "\n".join(parts)

        # Trigger background task for parsing and analysis
        bot.loop.create_task(process_report(message, full_content))

    # Process default bot commands
    await bot.process_commands(message)

@bot.command(name="status")
async def status_command(ctx: commands.Context):
    """
    Checks the bot settings and connection to LMStudio.
    """
    status_embed = discord.Embed(
        title="🤖 Bot ステータス確認",
        color=discord.Color.blue()
    )
    status_embed.add_field(name="Bot ログイン状態", value=f"✅ 稼働中 ({bot.user})", inline=False)
    status_embed.add_field(name="監視対象チャンネル ID", value=f"`{MONITOR_CHANNEL_ID or '未設定 (すべてのチャンネルで手動入力可能)'}`", inline=True)
    status_embed.add_field(name="出力先チャンネル ID", value=f"`{OUTPUT_CHANNEL_ID or '未設定 (受信チャンネルと同じ)'}`", inline=True)
    
    # Check LMStudio connection
    lm_status = "⚠️ 接続確認中..."
    try:
        # Perform a cheap quick request or model list to verify connectivity
        await lmstudio_client.client.models.list()
        lm_status = f"✅ 接続成功 (API URL: `{LMSTUDIO_API_URL}`)"
    except Exception as e:
        lm_status = f"❌ 接続エラー (API URL: `{LMSTUDIO_API_URL}`)\n理由: {str(e)}"
        
    status_embed.add_field(name="LMStudio 接続状態", value=lm_status, inline=False)
    status_embed.add_field(name="使用予定モデル", value=f"`{LMSTUDIO_MODEL}`", inline=True)
    status_embed.add_field(name="接近アラート閾値", value=f"`{PROXIMITY_THRESHOLD} ブロック`", inline=True)
    
    await ctx.send(embed=status_embed)

if __name__ == "__main__":
    if not TOKEN or TOKEN == "YOUR_DISCORD_BOT_TOKEN":
        logger.error("Error: DISCORD_BOT_TOKEN is not set in the environment variables.")
        print("Please configure your .env file with your Discord Bot Token.")
    else:
        bot.run(TOKEN)
