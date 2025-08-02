import discord
from discord.ext import commands
from datetime import timedelta
from discord.ui import View, Button
from discord.ext import tasks
import asyncio
import json
import os
import random
from dotenv import load_dotenv

load_dotenv()

print("ENV VARS:", dict(os.environ))

print("Token loaded:", os.getenv("DISCORD_TOKEN"))


intents = discord.Intents.default()
intents.members = True
intents.messages = True
intents.message_content = True
intents.guilds = True

bot = commands.Bot(command_prefix='!', intents=intents)

# --- Level config
LEVEL_ROLES = {
    1: 1391777513167913071,   # Minion
    5: 1392262293659586591,   # Cannon Minion
    10: 1399782322735153162,  # Jungle Creep
    20: 1399782301201731727,  # Scuttle Crab
    30: 1399782368138760223,  # Dragon Caller
    40: 1399782380213895229,  # Elder Soul
    50: 1399782584459984947,  # Baron Slayer
    60: 1399782682002456677,  # Nexus Destroyer
}

DATA_FILE = "levels.json"

# --- Load or initialize data
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r") as f:
        user_data = json.load(f)
else:
    user_data = {}

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(user_data, f)

def get_xp_for_level(level):
    return 5 * (level ** 2) + 50 * level + 100


async def assign_level_roles(member, level):
    for lvl, role_id in LEVEL_ROLES.items():
        role = member.guild.get_role(role_id)
        if role in member.roles:
            await member.remove_roles(role)

    # Assign the highest role the level qualifies for
    eligible_roles = [lvl for lvl in LEVEL_ROLES if level >= lvl]
    if eligible_roles:
        highest_level = max(eligible_roles)
        role_id = LEVEL_ROLES[highest_level]
        role = member.guild.get_role(role_id)
        if role:
            await member.add_roles(role)

async def check_level_up(member, channel):
    user_id = str(member.id)

    # Initialize if user doesn't exist
    if user_id not in user_data:
        user_data[user_id] = {"xp": 0, "level": 1}

    xp = user_data[user_id]["xp"]
    level = user_data[user_id]["level"]
    leveled_up = False

    # Keep leveling up as long as enough XP
    while xp >= get_xp_for_level(level):
        xp -= get_xp_for_level(level)
        level += 1
        leveled_up = True

    # Update user data
    user_data[user_id]["xp"] = xp
    user_data[user_id]["level"] = level

    # Notify and assign role if leveled up
    if leveled_up:
        await channel.send(f"🎉 {member.mention} leveled up to **Level {level}**!")
        await assign_level_roles(member, level)

    return leveled_up



# 🔍 Finds the user log channel
def get_user_log_channel(guild):
    return discord.utils.get(guild.text_channels, name="user-logs")

@bot.event
async def on_member_join(member):
    channel = discord.utils.get(member.guild.text_channels, name="user-logs")
    if channel:
        embed = discord.Embed(
            title="📥 Member Joined",
            description=f"{member.mention} joined the server.",
            color=discord.Color.from_str("#B50101")
        )
        embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
        embed.set_footer(text=f"Account created: {member.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        await channel.send(embed=embed)

    # Welcome embed
    welcome_channel_id = 1398770246718066809
    welcome_channel = member.guild.get_channel(welcome_channel_id)

    if welcome_channel:
        embed = discord.Embed(
            title="𝐰𝐞𝐥𝐜𝐨𝐦𝐞 𝐭𝐨 𝐓𝐡𝐞 𝐃𝐚𝐫𝐤𝐢𝐧 𝐁𝐥𝐚𝐝𝐞! ⚔️",
            description=f"""
Hey **{member.mention},** glad to have you here!

🗡️ Before jumping in, check out <#1391780025736630414> to stay updated on server guidelines.

🗡️ Once you're settled, feel free to say hi in <#1399743541055590462> — we’re a friendly bunch!

🗡️ Got questions? Just ask. Enjoy your stay!
            """,
            color=0xB50101
        )
        embed.set_image(url="https://cdn.discordapp.com/attachments/1391822244975612055/1400510992294871301/Aatrox_0.png?ex=688e3880&is=688ce700&hm=d349132c34de3aa15f457038029832cf2a1b7c8a71a1ea5c4e3547fe17046f1a&")
        await welcome_channel.send(embed=embed)

    # Add base role and init data
    base_role = member.guild.get_role(LEVEL_ROLES[1])
    if base_role:
        await member.add_roles(base_role)

    user_data[str(member.id)] = {"xp": 0, "level": 1}
    save_data()



import time

user_cooldowns = {}

@bot.event
async def on_message(message):
    if message.author.bot or not isinstance(message.channel, discord.TextChannel):
        return

    user_id = str(message.author.id)
    now = time.time()

    # 60-second cooldown
    if user_id in user_cooldowns and now - user_cooldowns[user_id] < 60:
        await bot.process_commands(message)
        return
    user_cooldowns[user_id] = now

    # Initialize user data
    if user_id not in user_data:
        user_data[user_id] = {"xp": 0, "level": 1}

    # Add XP
    xp_earned = random.randint(5, 15)
    user_data[user_id]["xp"] += xp_earned

    # Save XP and check level up
    save_data()
    await check_level_up(message.author, message.channel)

    # Process other commands
    await bot.process_commands(message)


@bot.event
async def on_message_delete(message):
    if message.author.bot:
        return  # Don't log bot messages

    log_channel = get_user_log_channel(message.guild)
    if log_channel:
        embed = discord.Embed(
            title="🗑️ Message Deleted",
            description=f"**User:** {message.author.mention}\n**Channel:** {message.channel.mention}",
            color=0xB50101
        )
        embed.add_field(name="Content", value=message.content or "*No content*", inline=False)
        embed.set_footer(text=f"User ID: {message.author.id}")
        await log_channel.send(embed=embed)

    
@bot.event
async def on_message_edit(before, after):
    if before.author.bot:
        return

    channel = get_user_log_channel(before.guild)
    if channel:
        embed = discord.Embed(
            title="✏️ Message Edited",
            color=0xF0A500,
            description=f"**User:** {before.author.mention}\n**Channel:** {before.channel.mention}"
        )
        embed.add_field(name="Before", value=before.content or "*No content*", inline=False)
        embed.add_field(name="After", value=after.content or "*No content*", inline=False)
        embed.set_footer(text=f"User ID: {before.author.id}")
        await channel.send(embed=embed)
 

@bot.event
async def on_member_update(before, after):
    log_channel = discord.utils.get(after.guild.text_channels, name="user-logs")
    if not log_channel:
        return

    # Timeout added
    if before.timed_out_until != after.timed_out_until:
        if after.timed_out_until and (not before.timed_out_until or after.timed_out_until > before.timed_out_until):
            embed = discord.Embed(
                title="⏳ Member Timed Out",
                description=(
                    f"**Member:** {after.mention} (`{after.id}`)\n"
                    f"**Until:** <t:{int(after.timed_out_until.timestamp())}:F>"
                ),
                color=discord.Color.from_str("#B50101")
            )
            embed.set_footer(text="Timeout Issued")
            await log_channel.send(embed=embed)

        elif not after.timed_out_until:
            embed = discord.Embed(
                title="✅ Timeout Removed",
                description=(
                    f"**Member:** {after.mention} (`{after.id}`)\n"
                    f"**Timeout has ended or was lifted early.**"
                ),
                color=discord.Color.from_str("#B50101")
            )
            embed.set_footer(text="Timeout Ended")
            await log_channel.send(embed=embed)

    # Nickname changed
    if before.nick != after.nick:
        embed = discord.Embed(
            title="✏️ Nickname Updated",
            description=(
                f"**Member:** {after.mention} (`{after.id}`)\n"
                f"**Before:** `{before.nick}`\n"
                f"**After:** `{after.nick}`"
            ),
            color=discord.Color.from_str("#B50101")
        )
        embed.set_thumbnail(url=after.avatar.url if after.avatar else after.default_avatar.url)
        await log_channel.send(embed=embed)

    # Role changes
    before_roles = set(before.roles)
    after_roles = set(after.roles)

    gained_roles = after_roles - before_roles
    lost_roles = before_roles - after_roles

    for role in gained_roles:
        embed = discord.Embed(
            title="➕ Role Added",
            description=(
                f"**Member:** {after.mention} (`{after.id}`)\n"
                f"**Role:** {role.mention}"
            ),
            color=discord.Color.from_str("#B50101")
        )
        embed.set_thumbnail(url=after.avatar.url if after.avatar else after.default_avatar.url)
        await log_channel.send(embed=embed)

    for role in lost_roles:
        embed = discord.Embed(
            title="➖ Role Removed",
            description=(
                f"**Member:** {after.mention} (`{after.id}`)\n"
                f"**Role:** {role.mention}"
            ),
            color=discord.Color.from_str("#B50101")
        )
        embed.set_thumbnail(url=after.avatar.url if after.avatar else after.default_avatar.url)
        await log_channel.send(embed=embed)


@bot.event
async def on_guild_channel_create(channel):
    log = get_user_log_channel(channel.guild)
    if log:
        await log.send(f"📁 Channel created: {channel.mention} ({channel.name})")

@bot.event
async def on_guild_channel_delete(channel):
    log = get_user_log_channel(channel.guild)
    if log:
        await log.send(f"🗑️ Channel deleted: `{channel.name}`")

@bot.event
async def on_guild_channel_update(before, after):
    log = get_user_log_channel(after.guild)
    if log and before.name != after.name:
        await log.send(f"🔧 Channel renamed: `{before.name}` → `{after.name}`")


@bot.command(name="rank")
async def rank(ctx, member: discord.Member = None):
    if member is None:
        member = ctx.author

    user_id = str(member.id)
    if user_id not in user_data:
        await ctx.send("❌ No data for this user yet.")
        return

    xp = user_data[user_id]["xp"]
    level = user_data[user_id]["level"]
    xp_needed = get_xp_for_level(level)
    progress_bar = get_progress_bar(xp, xp_needed)

    embed = discord.Embed(
        title=f"{member.display_name}'s Rank",
        description=(
            f"🏅 Level: `{level}`\n"
            f"✨ XP: `{xp} / {xp_needed}` to next level\n"
            f"{progress_bar}"
        ),
        color=discord.Color.from_str("#B50101")
    )
    await ctx.send(embed=embed)

def get_progress_bar(current_xp, next_level_xp, length=30):
    progress = min(current_xp / next_level_xp, 1.0)
    filled_length = int(length * progress)
    bar = '█' * filled_length + '░' * (length - filled_length)
    return bar



from discord.ui import View, Button
from discord import Embed, Interaction

class LeaderboardView(View):
    def __init__(self, ctx, pages):
        super().__init__(timeout=60)
        self.ctx = ctx
        self.pages = pages
        self.current_page = 0

    async def update_page(self, interaction: Interaction):
        await interaction.response.edit_message(embed=self.pages[self.current_page], view=self)

    @discord.ui.button(label="⬅ Previous", style=discord.ButtonStyle.red)
    async def previous(self, interaction: Interaction, button: Button):
        if self.current_page > 0:
            self.current_page -= 1
            await self.update_page(interaction)

    @discord.ui.button(label="Next ➡", style=discord.ButtonStyle.red)
    async def next(self, interaction: Interaction, button: Button):
        if self.current_page < len(self.pages) - 1:
            self.current_page += 1
            await self.update_page(interaction)


@bot.command(name="leaderboard")
async def leaderboard(ctx):
    # Sort users by XP in descending order
    sorted_users = sorted(user_data.items(), key=lambda x: x[1]["xp"], reverse=True)
    per_page = 10
    total_pages = (len(sorted_users) - 1) // per_page + 1
    pages = []

    def create_progress_bar(current, needed, length=20):
        filled = int(length * current // needed)
        return "█" * filled + "░" * (length - filled)

    for page_num in range(total_pages):
        start = page_num * per_page
        end = start + per_page
        description = ""
        position = start + 1

        for user_id, data in sorted_users[start:end]:
            member = ctx.guild.get_member(int(user_id))
            if not member:
                continue  # Skip users who left

            level = data["level"]
            xp = data["xp"]
            needed = get_xp_for_level(level)
            bar = create_progress_bar(xp, needed)
            name = member.display_name

            description += (
                f"**#{position} 📊 {name}**\n"
                f"🏅 Level: {level}\n"
                f"✨ XP: {xp} / {needed} to next level\n"
                f"{bar}\n\n"
            )
            position += 1

        embed = Embed(
            title=f"🏆 XP Leaderboard — Page {page_num + 1}/{total_pages}",
            description=description if description else "No users to show.",
            color=discord.Color.from_rgb(181, 1, 1)  # Red left line: #B50101
        )
        pages.append(embed)

    if pages:
        view = LeaderboardView(ctx, pages)
        await ctx.send(embed=pages[0], view=view)
    else:
        await ctx.send("❌ No users to display on the leaderboard.")


@bot.command(name="addxp")
@commands.has_permissions(administrator=True)
async def addxp(ctx, member: discord.Member, amount: int):
    user_id = str(member.id)

    # Make sure user exists in data
    if user_id not in user_data:
        user_data[user_id] = {"xp": 0, "level": 1}

    # Add XP
    user_data[user_id]["xp"] += amount

    # Re-check level
    await check_level_up(member, ctx.channel)

    await ctx.send(f"✅ Added {amount} XP to {member.display_name}.")


@bot.command(name="timeout")
@commands.has_any_role("𝐁𝐥𝐚𝐝𝐞’𝐬 𝐁𝐥𝐞𝐬𝐬𝐢𝐧𝐠", "𝐖𝐢𝐞𝐥𝐝𝐞𝐫 𝐨𝐟 𝐀𝐚𝐭𝐫𝐨𝐱")
async def timeout(ctx, member: discord.Member, minutes: int, *, reason=None):
    try:
        duration = timedelta(minutes=minutes)
        await member.timeout(duration, reason=reason)

        embed = discord.Embed(
            title=f"⛔ {member.display_name} Timed Out",
            description=(
                f"**Duration:** {minutes} minute(s)\n"
                f"**Reason:** {reason or 'No reason provided.'}"
            ),
            color=discord.Color.from_str("#B50101")
        )
        embed.set_footer(text=f"Issued by {ctx.author.display_name}", icon_url=ctx.author.avatar.url)

        await ctx.send(embed=embed)

    except Exception as e:
        await ctx.send(f"⚠️ Failed to timeout {member.mention}: {e}")


from datetime import timedelta

warnings = {}

@bot.command(name="warn")
@commands.has_any_role("𝐖𝐢𝐞𝐥𝐝𝐞𝐫 𝐨𝐟 𝐀𝐚𝐭𝐫𝐨𝐱", "𝐁𝐥𝐚𝐝𝐞’𝐬 𝐁𝐥𝐞𝐬𝐬𝐢𝐧𝐠")
async def warn(ctx, member: discord.Member, *, reason=None):
    if member.bot:
        await ctx.send("❌ You can't warn bots.")
        return

    user_id = str(member.id)
    guild_id = str(ctx.guild.id)

    if guild_id not in warnings:
        warnings[guild_id] = {}
    if user_id not in warnings[guild_id]:
        warnings[guild_id][user_id] = []

    warnings[guild_id][user_id].append({
        "moderator": ctx.author.id,
        "reason": reason or "No reason provided."
    })

    total_warnings = len(warnings[guild_id][user_id])

    # Styled message in the channel
    user_embed = discord.Embed(
        title="⚠️ Member Warned",
        description=(
            f"**Member:** {member.mention}\n"
            f"**Reason:** {reason or 'No reason provided.'}\n"
            f"**Total Warnings:** `{total_warnings}`"
        ),
        color=discord.Color.from_str("#B50101")
    )
    await ctx.send(embed=user_embed)

    # Logging to user-logs
    log_channel = discord.utils.get(ctx.guild.text_channels, name="user-logs")
    if log_channel:
        log_embed = discord.Embed(
            title="⚠️ Warning Issued",
            description=(
                f"**Member:** {member.mention} (`{member.id}`)\n"
                f"**Moderator:** {ctx.author.mention} (`{ctx.author.id}`)\n"
                f"**Reason:** {reason or 'No reason provided.'}\n"
                f"**Total Warnings:** `{total_warnings}`"
            ),
            color=discord.Color.from_str("#B50101")
        )
        log_embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
        log_embed.set_footer(text="Moderation Action: Warning")
        await log_channel.send(embed=log_embed)

    # Timeout on 3rd warning
    if total_warnings == 3:
        try:
            duration = timedelta(hours=1)
            await member.timeout(duration, reason="3rd warning issued")
            timeout_embed = discord.Embed(
                title="⏳ Auto Timeout (3 Warnings)",
                description=(
                    f"**Member:** {member.mention} (`{member.id}`)\n"
                    f"**Duration:** 1 hour\n"
                    f"**Reason:** Reached 3 warnings"
                ),
                color=discord.Color.from_str("#B50101")
            )
            timeout_embed.set_footer(text="Automatic Moderation")
            timeout_embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
            await ctx.send(embed=timeout_embed)
            if log_channel:
                await log_channel.send(embed=timeout_embed)
        except Exception as e:
            await ctx.send(f"⚠️ Failed to timeout {member.mention}: {e}")




@bot.command(name="resetxp")
async def resetxp(ctx, member: discord.Member):
    allowed_roles = ["𝐖𝐢𝐞𝐥𝐝𝐞𝐫 𝐨𝐟 𝐀𝐚𝐭𝐫𝐨𝐱", "𝐁𝐥𝐚𝐝𝐞’𝐬 𝐁𝐥𝐞𝐬𝐬𝐢𝐧𝐠"]
    if not any(role.name in allowed_roles for role in ctx.author.roles):
        await ctx.send("❌ You don’t have permission to use this command.")
        return

    user_id = str(member.id)
    user_data[user_id] = {"xp": 0, "level": 1}
    save_data()

    # Remove level roles
    level_role_ids = [
        1391777513167913071,  # Lv. 1 Minion
        1392262293659586591,  # Lv. 5 Cannon Minion
        1399782322735153162,  # Lv. 10 Jungle Creep
        1399782301201731727,  # Lv. 20 Scuttle Crab
        1399782368138760223,  # Lv. 30 Dragon Caller
        1399782380213895229,  # Lv. 40 Elder Soul
        1399782584459984947,  # Lv. 50 Baron Slayer
        1399782682002456677   # Lv. 60+ Nexus Destroyer
    ]
    for role_id in level_role_ids:
        role = ctx.guild.get_role(role_id)
        if role in member.roles:
            await member.remove_roles(role)

    await ctx.send(f"🔄 Reset XP and level for **{member.display_name}** to Level 1 and removed all level roles.")

@bot.command(name="removexp")
async def removexp(ctx, member: discord.Member, xp_amount: int):
    allowed_roles = ["𝐖𝐢𝐞𝐥𝐝𝐞𝐫 𝐨𝐟 𝐀𝐚𝐭𝐫𝐨𝐱", "𝐁𝐥𝐚𝐝𝐞’𝐬 𝐁𝐥𝐞𝐬𝐬𝐢𝐧𝐠"]
    if not any(role.name in allowed_roles for role in ctx.author.roles):
        await ctx.send("❌ You don’t have permission to use this command.")
        return

    user_id = str(member.id)
    if user_id not in user_data:
        user_data[user_id] = {"xp": 0, "level": 1}

    user_data[user_id]["xp"] = max(0, user_data[user_id]["xp"] - xp_amount)
    save_data()
    await ctx.send(f"➖ Removed **{xp_amount} XP** from **{member.display_name}**.")

@bot.command(name="resetxpall")
@commands.has_permissions(administrator=True)
async def reset_all_xp(ctx):
    for member in ctx.guild.members:
        if not member.bot:
            user_id = str(member.id)
            user_data[user_id] = {"xp": 0, "level": 1}
    save_data()
    await ctx.send("✅ XP and levels have been reset for all members.")

@bot.command(name="setxp")
async def setxp(ctx, member: discord.Member, xp_amount: int):
    allowed_roles = ["𝐖𝐢𝐞𝐥𝐝𝐞𝐫 𝐨𝐟 𝐀𝐚𝐭𝐫𝐨𝐱", "𝐁𝐥𝐚𝐝𝐞’𝐬 𝐁𝐥𝐞𝐬𝐬𝐢𝐧𝐠"]
    if not any(role.name in allowed_roles for role in ctx.author.roles):
        await ctx.send("❌ You don’t have permission to use this command.")
        return

    user_id = str(member.id)
    user_data[user_id] = {"xp": max(0, xp_amount), "level": 1}

    # Recalculate level
    xp = user_data[user_id]["xp"]
    level = 1
    while xp >= get_xp_for_level(level):
        xp -= get_xp_for_level(level)
        level += 1
    user_data[user_id]["level"] = level
    save_data()

    await assign_level_roles(member, level)
    await ctx.send(f"✅ Set **{member.display_name}**'s XP to {xp_amount} → now **Level {level}**.")

@bot.command(name="setlevel")
async def setlevel(ctx, member: discord.Member, level: int):
    try:
        allowed_roles = ["𝐖𝐢𝐞𝐥𝐝𝐞𝐫 𝐨𝐟 𝐀𝐚𝐭𝐫𝐨𝐱", "𝐁𝐥𝐚𝐝𝐞’𝐬 𝐁𝐥𝐞𝐬𝐬𝐢𝐧𝐠"]
        if not any(role.name in allowed_roles for role in ctx.author.roles):
            await ctx.send("❌ You don’t have permission to use this command.")
            return

        level = max(1, level)
        user_id = str(member.id)
        user_data[user_id] = {
            "xp": sum(get_xp_for_level(lvl) for lvl in range(1, level)),
            "level": level
        }
        save_data()

        await assign_level_roles(member, level)
        await ctx.send(f"🔧 Set **{member.display_name}** to **Level {level}**.")
    except Exception as e:
        await ctx.send(f"⚠️ Error: {e}")


@tasks.loop(minutes=10)
async def auto_save_data():
    save_data()
    print("💾 XP data auto-saved.")

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")
    auto_save_data.start()


@bot.event
async def on_member_remove(member):
    channel = discord.utils.get(member.guild.text_channels, name="user-logs")
    if not channel:
        return

    embed = discord.Embed(
        title="📤 Member Left",
        description=(
            f"{member.mention} (`{member.id}`) has left the server."
        ),
        color=discord.Color.from_str("#B50101")
    )

    embed.set_thumbnail(url=member.avatar.url if member.avatar else member.default_avatar.url)
    embed.set_footer(text=f"Joined on: {member.joined_at.strftime('%Y-%m-%d %H:%M:%S')}" if member.joined_at else "Join date unavailable")

    await channel.send(embed=embed)


@bot.event
async def on_member_ban(guild, user):
    channel = discord.utils.get(guild.text_channels, name="user-logs")
    if not channel:
        return

    embed = discord.Embed(
        title="🔨 Member Banned",
        description=(
            f"**User:** `{user}` (`{user.id}`)\n"
        ),
        color=discord.Color.from_str("#B50101")
    )
    embed.set_thumbnail(url=user.avatar.url if hasattr(user, "avatar") and user.avatar else user.default_avatar.url)
    await channel.send(embed=embed)


@bot.event
async def on_member_unban(guild, user):
    channel = discord.utils.get(guild.text_channels, name="user-logs")
    if not channel:
        return

    embed = discord.Embed(
        title="♻️ Member Unbanned",
        description=(
            f"**User:** `{user}` (`{user.id}`)"
        ),
        color=discord.Color.from_str("#B50101")
    )
    embed.set_thumbnail(url=user.avatar.url if hasattr(user, "avatar") and user.avatar else user.default_avatar.url)
    await channel.send(embed=embed)


@bot.event
async def on_message_delete(message):
    if message.author.bot:
        return

    channel = discord.utils.get(message.guild.text_channels, name="user-logs")
    if not channel:
        return

    embed = discord.Embed(
        title="🗑️ Message Deleted",
        description=(
            f"**Author:** {message.author.mention} (`{message.author.id}`)\n"
            f"**Channel:** {message.channel.mention}\n"
            f"**Content:**\n{message.content or '*[No text content]*'}"
        ),
        color=discord.Color.from_str("#B50101")
    )
    embed.set_footer(text=f"Message ID: {message.id}")
    await channel.send(embed=embed)


@bot.event
async def on_message_edit(before, after):
    if before.author.bot or before.content == after.content:
        return

    channel = discord.utils.get(before.guild.text_channels, name="user-logs")
    if not channel:
        return

    embed = discord.Embed(
        title="✏️ Message Edited",
        description=(
            f"**Author:** {before.author.mention} (`{before.author.id}`)\n"
            f"**Channel:** {before.channel.mention}\n"
            f"**Before:**\n{before.content or '*[No text content]*'}\n"
            f"**After:**\n{after.content or '*[No text content]*'}"
        ),
        color=discord.Color.from_str("#B50101")
    )
    embed.set_footer(text=f"Message ID: {before.id}")
    await channel.send(embed=embed)


@bot.event
async def on_guild_channel_update(before, after):
    log_channel = discord.utils.get(after.guild.text_channels, name="server-logs")
    if not log_channel:
        return

    # Get who updated the channel
    entry = None
    async for log in after.guild.audit_logs(limit=5, action=discord.AuditLogAction.channel_update):
        if log.target.id == after.id:
            entry = log
            break

    changes = []
    if before.name != after.name:
        changes.append(f"**Name:** `{before.name}` → `{after.name}`")
    if hasattr(before, "topic") and before.topic != after.topic:
        changes.append(f"**Topic:** `{before.topic}` → `{after.topic}`")
    if before.category != after.category:
        changes.append(f"**Category:** `{before.category}` → `{after.category}`")

    if changes:
        embed = discord.Embed(
            title="✏️ Channel Updated",
            description="\n".join(changes),
            color=discord.Color.from_str("#B50101")
        )
        embed.add_field(name="Channel", value=after.mention)
        if entry:
            embed.set_footer(text=f"Changed by {entry.user} ({entry.user.id})")
        await log_channel.send(embed=embed)

@bot.event
async def on_guild_role_update(before, after):
    log_channel = discord.utils.get(after.guild.text_channels, name="server-logs")
    if not log_channel:
        return

    entry = None
    async for log in after.guild.audit_logs(limit=5, action=discord.AuditLogAction.role_update):
        if log.target.id == after.id:
            entry = log
            break

    changes = []
    if before.name != after.name:
        changes.append(f"**Name:** `{before.name}` → `{after.name}`")
    if before.color != after.color:
        changes.append(f"**Color:** `{before.color}` → `{after.color}`")
    if before.permissions.value != after.permissions.value:
        changes.append("**Permissions changed**")

    if changes:
        embed = discord.Embed(
            title="🛡️ Role Updated",
            description="\n".join(changes),
            color=discord.Color.from_str("#B50101")
        )
        embed.add_field(name="Role", value=after.mention)
        if entry:
            embed.set_footer(text=f"Changed by {entry.user} ({entry.user.id})")
        await log_channel.send(embed=embed)

@bot.event
async def on_guild_channel_create(channel):
    log_channel = discord.utils.get(channel.guild.text_channels, name="server-logs")
    if not log_channel:
        return

    entry = None
    async for log in channel.guild.audit_logs(limit=5, action=discord.AuditLogAction.channel_create):
        if log.target.id == channel.id:
            entry = log
            break

    embed = discord.Embed(
        title="📁 Channel Created",
        description=f"**Name:** `{channel.name}`\n**Mention:** {channel.mention}",
        color=discord.Color.from_str("#B50101")
    )
    if entry:
        embed.set_footer(text=f"Created by {entry.user} ({entry.user.id})")
    await log_channel.send(embed=embed)

@bot.event
async def on_guild_channel_delete(channel):
    log_channel = discord.utils.get(channel.guild.text_channels, name="server-logs")
    if not log_channel:
        return

    entry = None
    async for log in channel.guild.audit_logs(limit=5, action=discord.AuditLogAction.channel_delete):
        if log.target.id == channel.id:
            entry = log
            break

    embed = discord.Embed(
        title="🗑️ Channel Deleted",
        description=f"**Name:** `{channel.name}`",
        color=discord.Color.from_str("#B50101")
    )
    if entry:
        embed.set_footer(text=f"Deleted by {entry.user} ({entry.user.id})")
    await log_channel.send(embed=embed)

@bot.event
async def on_guild_role_create(role):
    log_channel = discord.utils.get(role.guild.text_channels, name="server-logs")
    if not log_channel:
        return

    entry = None
    async for log in role.guild.audit_logs(limit=5, action=discord.AuditLogAction.role_create):
        if log.target.id == role.id:
            entry = log
            break

    embed = discord.Embed(
        title="🆕 Role Created",
        description=f"**Role:** {role.mention}",
        color=discord.Color.from_str("#B50101")
    )
    if entry:
        embed.set_footer(text=f"Created by {entry.user} ({entry.user.id})")
    await log_channel.send(embed=embed)

@bot.event
async def on_guild_role_delete(role):
    log_channel = discord.utils.get(role.guild.text_channels, name="server-logs")
    if not log_channel:
        return

    entry = None
    async for log in role.guild.audit_logs(limit=5, action=discord.AuditLogAction.role_delete):
        if log.target.id == role.id:
            entry = log
            break

    embed = discord.Embed(
        title="❌ Role Deleted",
        description=f"**Role:** `{role.name}`",
        color=discord.Color.from_str("#B50101")
    )
    if entry:
        embed.set_footer(text=f"Deleted by {entry.user} ({entry.user.id})")
    await log_channel.send(embed=embed)


# --- Start bot
bot.run(os.getenv("DISCORD_TOKEN"))


