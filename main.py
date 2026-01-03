import discord
from discord.ext import commands
from discord import app_commands, ui
import asyncio
import time
import re
import json
import os
import aiohttp
from datetime import timedelta

TOKEN = "DISCORD_TOKEN"
ADMIN_ID = 1456374262024900835
WEBHOOK_URL = "https://discord.com/api/webhooks/1457060544660897926/kbKL4TRV9pHQRNzExXUxrgFzfOnPalgsRs_ont9kqOKEo4pmgLwId5f219KvZXqXUqWA"
DB_FILE = "fortress_v24.json"

LANG_DATA = {
    "jp": {
        "title": "荒らし対策管理パネル",
        "shield_field": "🌐 対策システム",
        "raid_field": "📊 レイド設定",
        "spam_field": "💬 スパム設定",
        "status_field": "🚨 状態",
        "owner_field": "👑 オーナー",
        "lock_on": "封鎖中", "lock_off": "正常稼働",
        "btn_shield": "対策 ON/OFF", "btn_raid": "レイド設定", 
        "btn_spam": "スパム設定", "btn_unlock": "ロック解除", 
        "btn_purge": "一括削除 (Purge)", "btn_lang": "言語切替",
        "unit_p": "人", "unit_s": "秒", "unit_t": "回", "unit_m": "分"
    },
    "en": {
        "title": "🛡️ Fortress OS - Ultimate Dashboard",
        "shield_field": "🌐 PROTECTION SYSTEM",
        "raid_field": "📊 RAID CONFIG",
        "spam_field": "💬 SPAM CONFIG",
        "status_field": "🚨 STATUS",
        "owner_field": "👑 OWNER",
        "lock_on": "LOCKED", "lock_off": "NORMAL",
        "btn_shield": "SHIELD ON/OFF", "btn_raid": "RAID SETTINGS", 
        "btn_spam": "SPAM SETTINGS", "btn_unlock": "UNLOCK", 
        "btn_purge": "PURGE ALL", "btn_lang": "LANGUAGE",
        "unit_p": "P", "unit_s": "S", "unit_t": "T", "unit_m": "M"
    }
}
MASS_RESPONSES = {
    "神": "管理者「1456374262024900835」を確認",
    **{f"ワード{i}": f"対策オン：第{i}プロトコル" for i in range(1, 4999)}
}

class SystemDB:
    def __init__(self):
        self.default = {
            "lang": "jp", "lockdown": False, "anti_bot": True, "anti_link": True,
            "raid_limit": 4, "raid_time": 5, "spam_limit": 5, "mute_min": 15
        }
        self.data = self.load()

    def load(self):
        if os.path.exists(DB_FILE):
            with open(DB_FILE, "r", encoding="utf-8") as f: return {**self.default, **json.load(f)}
        return self.default

    def save(self):
        with open(DB_FILE, "w", encoding="utf-8") as f: json.dump(self.data, f, indent=4, ensure_ascii=False)

    def update(self, key, val):
        self.data[key] = val
        self.save()

db = SystemDB()

class ControlUI(ui.View):
    def __init__(self): super().__init__(timeout=None)
    def embed(self):
        d = db.data
        l = LANG_DATA[d["lang"]]
        e = discord.Embed(title=l["title"], color=0x2b2d31)
        e.add_field(name=l["shield_field"], value=f"Bot/Link: {'✅ ON' if d['anti_bot'] else '❌ OFF'}", inline=False)
        e.add_field(name=l["status_field"], value=f"{'🔴' if d['lockdown'] else '🟢'} {l['lock_on'] if d['lockdown'] else l['lock_off']}", inline=False)
        e.add_field(name=l["raid_field"], value=f"{d['raid_time']}{l['unit_s']} / {d['raid_limit']}{l['unit_p']}", inline=True)
        e.add_field(name=l["spam_field"], value=f"3{l['unit_s']} / {d['spam_limit']}{l['unit_t']}", inline=True)
        e.add_field(name=l["owner_field"], value=f"<@{ADMIN_ID}>", inline=False)
        return e

    def sync(self):
        l = LANG_DATA[db.data["lang"]]
        for c in self.children:
            if c.custom_id == "shield": c.label = l["btn_shield"]
            if c.custom_id == "raid": c.label = l["btn_raid"]
            if c.custom_id == "spam": c.label = l["btn_spam"]
            if c.custom_id == "unlock": c.label = l["btn_unlock"]
            if c.custom_id == "purge": c.label = l["btn_purge"]
            if c.custom_id == "lang": c.label = l["btn_lang"]
        return self

    @ui.button(label="対策", style=discord.ButtonStyle.primary, custom_id="shield", row=0)
    async def shield(self, i, b):
        if i.user.id != ADMIN_ID: return
        db.update("anti_bot", not db.data["anti_bot"])
        db.update("anti_link", not db.data["anti_link"])
        await i.response.edit_message(embed=self.embed(), view=self.sync())

    @ui.button(label="レイド設定", style=discord.ButtonStyle.secondary, custom_id="raid", row=0)
    async def raid_set(self, i, b):
        await i.response.send_message("設定変更はコード内のデータベースを直接変更", ephemeral=True)

    @ui.button(label="スパム設定", style=discord.ButtonStyle.secondary, custom_id="spam", row=1)
    async def spam_set(self, i, b):
        await i.response.send_message("設定変更はコード内のデータベースを直接変更中", ephemeral=True)

    @ui.button(label="解除", style=discord.ButtonStyle.success, custom_id="unlock", row=2)
    async def unlock(self, i, b):
        if i.user.id != ADMIN_ID: return
        db.update("lockdown", False)
        await i.response.edit_message(embed=self.embed(), view=self.sync())

    @ui.button(label="一括洗浄", style=discord.ButtonStyle.danger, custom_id="purge", row=2)
    async def purge(self, i, b):
        if i.user.id != ADMIN_ID: return
        await i.channel.purge(limit=100)
        await i.response.send_message("100件のメッセージを消去しました。", ephemeral=True)

    @ui.button(label="🌐", style=discord.ButtonStyle.secondary, custom_id="lang", row=1)
    async def lang(self, i, b):
        if i.user.id != ADMIN_ID: return
        db.update("lang", "en" if db.data["lang"] == "jp" else "jp")
        await i.response.edit_message(embed=self.embed(), view=self.sync())

class FortressBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="f!", intents=discord.Intents.all())
        self.joins = []
        self.cache = {}
        sk = sorted(MASS_RESPONSES.keys(), key=len, reverse=True)
        self.engine = re.compile("|".join(re.escape(k) for k in sk))

    async def setup_hook(self): await self.tree.sync()

bot = FortressBot()

async def hook_send(text):
    async with aiohttp.ClientSession() as s:
        wh = discord.Webhook.from_url(WEBHOOK_URL, session=s)
        await wh.send(content=text, username="Fortress OS")

@bot.event
async def on_member_join(m):
    if db.data["lockdown"]: return await m.kick()
    if m.bot and db.data["anti_bot"]:
        async for entry in m.guild.audit_logs(limit=1, action=discord.AuditLogAction.bot_add):
            if entry.user.id != ADMIN_ID: await m.ban(); await entry.user.ban()
    now = time.time()
    bot.joins = [t for t in bot.joins if now - t < db.data["raid_time"]]
    bot.joins.append(now)
    if len(bot.joins) >= db.data["raid_limit"]: db.update("lockdown", True)

@bot.event
async def on_message(msg):
    if msg.author.bot or msg.author.id == ADMIN_ID: await bot.process_commands(msg); return
    if db.data["anti_link"] and "http" in msg.content: return await msg.delete()

    match = bot.engine.search(msg.content)
    if match:
        ans = MASS_RESPONSES.get(match.group())
        if ans: await hook_send(ans)

    uid, now = msg.author.id, time.time()
    if uid not in bot.cache: bot.cache[uid] = []
    bot.cache[uid] = [t for t in bot.cache[uid] if now - t < 3]
    bot.cache[uid].append(now)
    if len(bot.cache[uid]) >= db.data["spam_limit"]:
        try: await msg.author.timeout(timedelta(minutes=db.data["mute_min"]))
        except: pass
    await bot.process_commands(msg)

@bot.tree.command(name="setup_panel")
async def p(i: discord.Interaction):
    if i.user.id != ADMIN_ID: return
    view = ControlUI()
    await i.response.send_message(embed=view.embed(), view=view.sync())

bot.run(TOKEN)
