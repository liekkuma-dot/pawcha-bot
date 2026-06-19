import os
import asyncio
import discord
from datetime import timedelta

IS_SECONDARY = os.getenv("NODE_ENV") == "production"
DEDUP_DELAY = 2.5


async def should_skip(channel: discord.abc.Messageable, bot_id: int) -> bool:
    """
    Production instance (secondary) waits and defers to the local instance (primary).
    Returns True if the response should be skipped.
    Returns False if the response should proceed.
    """
    if not IS_SECONDARY:
        return False

    await asyncio.sleep(DEDUP_DELAY)

    cutoff = discord.utils.utcnow() - timedelta(seconds=DEDUP_DELAY + 1)
    try:
        async for msg in channel.history(limit=20, after=cutoff):
            if msg.author.id == bot_id:
                return True
    except (discord.Forbidden, discord.HTTPException):
        pass

    return False
