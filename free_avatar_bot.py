import io
import os
import discord
from discord.ext import commands
from PIL import Image, ImageFilter, ImageDraw
import requests
import time

# =========================
# KEEP ALIVE (RENDER)
# =========================
from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "Bot Alive"

def run():
    app.run(host='0.0.0.0', port=10000)

def keep_alive():
    t = Thread(target=run)
    t.start()

# =========================
# CONFIG
# =========================
TOKEN = os.getenv("DISCORD_TOKEN")

CANVAS_W = 700
CANVAS_H = 1500

COLOR_MAP = {
    "red": (255, 80, 80),
    "blue": (80, 150, 255),
    "green": (80, 255, 140),
    "purple": (180, 100, 255),
    "yellow": (255, 220, 90),
    "orange": (255, 150, 70),
    "pink": (255, 110, 180),
    "cyan": (80, 240, 255),
}

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# =========================
# SAFE FETCH (RETRY SYSTEM)
# =========================
def get_render(username):
    url = f"https://mc-heads.net/body/{username}/1024"

    for i in range(3):  # retry 3 times
        try:
            res = requests.get(url, timeout=10)

            if res.status_code != 200:
                continue

            img = Image.open(io.BytesIO(res.content)).convert("RGBA")
            return img

        except:
            time.sleep(1)

    raise Exception("Skin fetch failed after retries")

# =========================
# BACKGROUND
# =========================
def make_bg(color):
    bg = Image.new("RGBA", (CANVAS_W, CANVAS_H), (10, 10, 10))
    glow = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(glow)

    for i in range(4):
        draw.ellipse([
            50 - i*40,
            300 - i*40,
            CANVAS_W - 50 + i*40,
            CANVAS_H - 200 + i*40
        ], fill=color + (30,))

    glow = glow.filter(ImageFilter.GaussianBlur(80))
    return Image.alpha_composite(bg, glow)

# =========================
# GENERATE
# =========================
def generate(username, color_name):
    color = COLOR_MAP[color_name]

    avatar = get_render(username)
    avatar.thumbnail((600, 900))

    bg = make_bg(color)

    alpha = avatar.getchannel("A")
    glow = alpha.filter(ImageFilter.GaussianBlur(30))

    glow_img = Image.new("RGBA", avatar.size, color + (0,))
    glow_img.putalpha(glow)

    final = bg.copy()

    x = (CANVAS_W - avatar.width)//2
    y = 300

    final.alpha_composite(glow_img, (x, y))
    final.alpha_composite(avatar, (x, y))

    out = io.BytesIO()
    final.save(out, format="PNG")
    out.seek(0)
    return out

# =========================
# READY
# =========================
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    try:
        await bot.tree.sync()
        print("Slash synced")
    except Exception as e:
        print("Sync error:", e)

# =========================
# COMMAND
# =========================
@bot.tree.command(name="free_avatar", description="Generate MC Avatar")
async def free_avatar(interaction: discord.Interaction):

    await interaction.response.send_message("Username bhej", ephemeral=True)

    def check(m):
        return m.author == interaction.user and m.channel == interaction.channel

    try:
        msg = await bot.wait_for("message", check=check, timeout=60)
        username = msg.content.strip()

        await interaction.followup.send("Color bhej (red/blue)", ephemeral=True)

        msg2 = await bot.wait_for("message", check=check, timeout=60)
        color = msg2.content.strip().lower()

        if color not in COLOR_MAP:
            await interaction.followup.send("Invalid color ❌", ephemeral=True)
            return

        try:
            img = generate(username, color)
        except Exception as e:
            await interaction.followup.send(f"Skin error: {e}", ephemeral=True)
            return

        await interaction.followup.send(file=discord.File(img, "avatar.png"))

    except:
        await interaction.followup.send("Time out ❌", ephemeral=True)

# =========================
# RUN
# =========================
keep_alive()

if not TOKEN:
    print("TOKEN MISSING ❌")
else:
    bot.run(TOKEN)