import discord
from discord.ext import commands, tasks
import aiohttp
import datetime
from zoneinfo import ZoneInfo


class Wordle(commands.Cog):

    # -----------------------------
    # Configuration
    # -----------------------------

    CHANNEL_ID = 1582547647191978105
    TIMEZONE = ZoneInfo("America/New_York")

    ANSWER_URL = "https://wordlelist.com/current.txt"
    METADATA_URL = "https://wordlelist.com/meta.json"

    # -----------------------------
    # Initialization
    # -----------------------------

    def __init__(self, bot):
        self.bot = bot
        self.daily_wordle.start()
        print("[Wordle] Daily scheduler started!")

    def cog_unload(self):
        self.daily_wordle.cancel()

    # -----------------------------
    # Fetch Today's Wordle Answer
    # -----------------------------

    async def get_answer(self):

        timeout = aiohttp.ClientTimeout(total=15)

        async with aiohttp.ClientSession(
            timeout=timeout
        ) as session:

            # Get today's answer
            async with session.get(
                self.ANSWER_URL
            ) as response:

                response.raise_for_status()

                answer = (
                    await response.text()
                ).strip()

            # Get metadata
            async with session.get(
                self.METADATA_URL
            ) as response:

                response.raise_for_status()

                metadata = await response.json()

        # Get today's date in Eastern Time
        today = datetime.datetime.now(
            self.TIMEZONE
        ).date().isoformat()

        # Verify the answer is current
        if metadata.get("wordle_date") != today:

            raise ValueError(
                "Wordle answer hasn't updated for today!"
            )

        # Validate the answer
        if len(answer) != 5 or not (
            answer.isascii() and answer.isalpha()
        ):

            raise ValueError(
                "Invalid Wordle answer received!"
            )

        return answer.upper()

    # -----------------------------
    # Find Announcement Channel
    # -----------------------------

    async def get_wordle_channel(self):

        channel = self.bot.get_channel(
            self.CHANNEL_ID
        )

        if channel is None:

            try:
                channel = await self.bot.fetch_channel(
                    self.CHANNEL_ID
                )

            except discord.HTTPException as e:

                print(
                    f"[Wordle] Channel lookup failed: {e}"
                )

                return None

        return channel

    # -----------------------------
    # Send Wordle Announcement
    # -----------------------------

    async def send_wordle(self):

        channel = await self.get_wordle_channel()

        if channel is None:

            print(
                "[Wordle] Announcement channel unavailable!"
            )

            return False

        answer = await self.get_answer()

        await channel.send(
            f"@everyone 🟩 **DAILY WORDLE!** 🟩\n\n"
            f"Today's Wordle answer is...\n"
            f"||**{answer}**||\n\n"
            f"Come back tomorrow for another Wordle!",
            allowed_mentions=discord.AllowedMentions(
                everyone=True,
                users=False,
                roles=False
            )
        )

        print(
            "[Wordle] Daily announcement sent successfully!"
        )

        return True

    # -----------------------------
    # Automatic Daily Announcement
    # -----------------------------

    @tasks.loop(
        time=datetime.time(
            hour=16,
            minute=0,
            tzinfo=ZoneInfo("America/New_York")
        )
    )
    async def daily_wordle(self):

        print(
            "[Wordle] Running scheduled announcement..."
        )

        try:

            await self.send_wordle()

        except Exception as e:

            print(
                f"[Wordle] Scheduled announcement failed: "
                f"{type(e).__name__}: {e}"
            )

    # -----------------------------
    # Wait Until Booper Is Ready
    # -----------------------------

    @daily_wordle.before_loop
    async def before_daily_wordle(self):

        await self.bot.wait_until_ready()

        print(
            "[Wordle] Booper is ready! Scheduler active."
        )

    # -----------------------------
    # Manual Wordle Test Command
    # -----------------------------

    @commands.command(name="wordletest")
    @commands.is_owner()
    async def wordle_test(self, ctx):

        await ctx.send(
            "🟨 Testing Wordle system..."
        )

        try:

            answer = await self.get_answer()

            embed = discord.Embed(
                title="🟩 Wordle System Test",
                description=(
                    "✅ Successfully retrieved today's Wordle!\n\n"
                    f"**Answer:** ||{answer}||\n\n"
                    "The Wordle API is responding correctly."
                ),
                color=discord.Color.green()
            )

            embed.add_field(
                name="Announcement Time",
                value="4:00 PM Eastern",
                inline=False
            )

            embed.add_field(
                name="Target Channel",
                value=f"<#{self.CHANNEL_ID}>",
                inline=False
            )

            channel = await self.get_wordle_channel()

            if channel is None:
                embed.add_field(
                    name="Channel Check",
                    value="❌ Channel unavailable",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Channel Check",
                    value="✅ Channel found",
                    inline=False
                )

            await ctx.send(embed=embed)

            print(
                "[Wordle] Manual test completed successfully!"
            )

        except Exception as e:

            await ctx.send(
                "❌ Wordle test failed!\n"
                "Check Booper's logs for details."
            )

            print(
                f"[Wordle] Manual test failed: "
                f"{type(e).__name__}: {e}"
            )


# -----------------------------
# Cog Setup
# -----------------------------

async def setup(bot):
    await bot.add_cog(Wordle(bot))