
import asyncio
import logging
import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("CleanupBot")

def get_token():
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        token = input("Enter Discord bot token: ").strip()
    if not token:
        print("No bot token provided. Exiting...")
        raise SystemExit(0)
    return token

def ask_confirmation(message):
    while True:
        answer = input(f"{message} (y/n/quit): ").strip().lower()
        if answer in ("y", "yes", "yh", "yuh"):
            return True
        if answer in ("n", "no", "nah", "nuh", "nope"):
            return False
        if answer in ("q", "c" "cancel", "quit", "exit"):
            return None
        print("Please enter y, n, or q.")

def select_cleanup_scope():
    print("\nDiscord Command Cleanup")
    print("-" * 25)
    clear_guild = ask_confirmation(
        "Delete LOCAL (guild) slash commands?"
    )
    if clear_guild is None:
        print("Cleanup cancelled.")
        return None
    clear_global = ask_confirmation(
        "Delete GLOBAL slash commands?"
    )
    if clear_global is None:
        print("Cleanup cancelled.")
        return None
    if not clear_guild and not clear_global:
        print("Nothing selected. Exiting...")
        return None
    print("\nCleanup summary:")
    print(f"Local commands: {'DELETE' if clear_guild else 'KEEP'}")
    print(f"Global commands: {'DELETE' if clear_global else 'KEEP'}")

    if clear_guild and clear_global:
        print("\nWARNING: Both local and global commands will be deleted.")
    elif clear_global:
        print("\nWARNING: Global commands will be deleted across servers.")
    else:
        print("\nOnly local guild commands will be deleted.")
    if not ask_confirmation("Proceed with cleanup?"):
        print("Cleanup cancelled.")
        return None
    return clear_guild, clear_global


class CleanupBot(commands.Bot):
    def __init__(self, clear_guild=True, clear_global=False):
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=discord.Intents.default(),
        )
        self.clear_guild = clear_guild
        self.clear_global = clear_global
        self.cleanup_completed = False
    async def setup_hook(self):
        logger.info("Bot initialized. Connecting to Discord...")
    async def on_ready(self):
        if self.cleanup_completed:
            return
        self.cleanup_completed = True
        logger.info("Logged in as %s (ID: %s)", self.user, self.user.id)
        logger.info("Connected to %d server(s).", len(self.guilds))

        logger.info("Removing locally registered prefix commands...")
        prefix_commands = list(self.commands)
        for command in prefix_commands:
            try:
                self.remove_command(command.name)
                logger.info("Removed prefix command: %s", command.name)
            except Exception:
                logger.exception(
                    "Failed to remove prefix command: %s",
                    command.name,
                )
        successful = 0
        failed = 0
        if self.clear_guild:
            logger.info("Clearing guild slash commands...")
            for guild in self.guilds:
                try:
                    self.tree.clear_commands(guild=guild)
                    await self.tree.sync(guild=guild)
                    successful += 1
                    logger.info(
                        "Cleared guild commands: %s (ID: %s)",
                        guild.name,
                        guild.id,
                    )
                except discord.HTTPException as error:
                    failed += 1
                    logger.error(
                        "Failed to clear commands in %s: %s",
                        guild.name,
                        error,
                    )
                except Exception:
                    failed += 1
                    logger.exception(
                        "Unexpected error in guild: %s",
                        guild.name,
                    )
        else:
            logger.info("Guild slash commands left untouched.")
        if self.clear_global:
            logger.warning("Clearing GLOBAL slash commands...")
            try:
                self.tree.clear_commands(guild=None)
                await self.tree.sync()
                logger.info("Successfully cleared global slash commands.")
            except discord.HTTPException as error:
                logger.error(
                    "Failed to clear global commands: %s",
                    error,
                )
            except Exception:
                logger.exception("Unexpected error clearing global commands.")
        else:
            logger.info("Global slash commands left untouched.")
        logger.info("=" * 45)
        logger.info("CLEANUP COMPLETED")
        if self.clear_guild:
            logger.info("Guilds processed successfully: %d", successful)
            logger.info("Guilds failed: %d", failed)
        logger.info("Local prefix commands removed: %d", len(prefix_commands))
        logger.info("Guild cleanup enabled: %s", self.clear_guild)
        logger.info("Global cleanup enabled: %s", self.clear_global)
        logger.info("=" * 45)
        await self.close()

async def main():
    try:
        token = get_token()
        selection = select_cleanup_scope()
        if selection is None:
            return
        clear_guild, clear_global = selection
        bot = CleanupBot(
            clear_guild=clear_guild,
            clear_global=clear_global,
        )
        async with bot:
            await bot.start(token)
    except discord.LoginFailure:
        logger.error("Invalid Discord bot token.")
    except discord.PrivilegedIntentsRequired:
        logger.error("Discord requires additional privileged intents.")
    except KeyboardInterrupt:
        logger.info("Shutdown requested.")
    except Exception:
        logger.exception("An unexpected error occurred.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass