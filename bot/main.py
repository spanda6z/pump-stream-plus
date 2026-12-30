"""Pump Stream bot entry point."""

import asyncio
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from loguru import logger

from bot.config import get_settings
from bot.db.base import init_db, async_session_maker
from bot.handlers import setup_routers
from bot.middlewares.db import DbSessionMiddleware
from bot.services.seed import seed_initial_data


def setup_logging(level: str = "INFO") -> None:
    logger.remove()
    logger.add(
        sys.stderr,
        level=level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    )


async def on_startup(bot: Bot) -> None:
    logger.info("Initialising database…")
    await init_db()
    async with async_session_maker() as session:
        await seed_initial_data(session)
    me = await bot.get_me()
    logger.info(f"Bot started as @{me.username} (id={me.id})")


async def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # middlewares
    dp.update.middleware(DbSessionMiddleware())

    # routers
    dp.include_router(setup_routers())

    dp.startup.register(on_startup)

    if settings.is_webhook:
        # Webhook mode (for production reverse-proxy setups)
        from aiohttp import web
        from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

        app = web.Application()
        webhook_handler = SimpleRequestHandler(
            dispatcher=dp,
            bot=bot,
            secret_token=settings.webhook_secret or None,
        )
        webhook_handler.register(app, path=settings.webhook_path)
        setup_application(app, dp, bot=bot)

        await bot.set_webhook(
            url=f"{settings.webhook_host.rstrip('/')}{settings.webhook_path}",
            secret_token=settings.webhook_secret or None,
            drop_pending_updates=True,
        )
        logger.info(f"Webhook set to {settings.webhook_host}{settings.webhook_path}")
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, host="0.0.0.0", port=8080)
        await site.start()
        logger.info("Webhook server running on :8080")
        await asyncio.Event().wait()
    else:
        # Polling (default for development / simple VPS)
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("Starting polling…")
        await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")
