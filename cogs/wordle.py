
import discord
from discord.ext import commands, tasks
import aiohttp
import datetime
from zoneinfo import ZoneInfo


class Wordle(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.daily_wordle.start()

    def cog_unload(self):
        self.daily_wordle.cancel()

    async def get_answer(self):
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://wordlelist.com/current.txt"
            ) as response:
                response.raise_for_status()
                answer = (await response.text()).strip()

            async with session.get(
                "https://wordlelist.com/meta.json"
            ) as response:
                response.raise_for_status()
                metadata = await response.json()

        today = datetime.datetime.now(
            ZoneInfo("America/New_York")
        ).date().isoformat()

        if metadata.get("wordle_date") != today:
            raise ValueError("Wordle answer isn't updated yet!")

        if len(answer) != 5 or not answer.isalpha():
            raise ValueError("Invalid Wordle answer!")

        return answer.upper()

    @tasks.loop(
        time=datetime.time(
            hour=16,
            minute=0,
            tzinfo=ZoneInfo("America/New_York")
        )
    )
    async def daily_wordle(self):
        CHANNEL_ID = 123456789012345678  # Replace with your channel ID

        channel = self.bot.get_channel(CHANNEL_ID)

        if channel is None:
            return

        try:
            answer = await self.get_answer()

            await channel.send(
                f"@everyone Do your daily Wordle!\n"
                f"Today's Wordle is... ||{answer}||",
                allowed_mentions=discord.AllowedMentions(
                    everyone=True
                )
            )

        except Exception as e:
            print(f"[Wordle] Error: {e}")

    @daily_wordle.before_loop
    async def before_daily_wordle(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Wordle(bot))
