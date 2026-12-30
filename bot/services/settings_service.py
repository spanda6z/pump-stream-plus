"""Bot settings stored in database (overridable defaults)."""

from typing import Optional
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.config import get_settings
from bot.db.models import BotSetting
from bot.services.validation import is_valid_solana_address, is_valid_telegram_username


class SettingsService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self._defaults = get_settings()

    async def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        result = await self.session.execute(
            select(BotSetting).where(BotSetting.key == key)
        )
        row = result.scalar_one_or_none()
        if row and row.value is not None:
            return row.value
        mapping = {
            "support_username": self._defaults.support_username,
            "payment_wallet": self._defaults.payment_wallet,
            "bot_name": self._defaults.bot_name,
            "invoice_prefix": self._defaults.invoice_prefix,
        }
        return mapping.get(key, default)

    async def set(self, key: str, value: str) -> None:
        result = await self.session.execute(
            select(BotSetting).where(BotSetting.key == key)
        )
        row = result.scalar_one_or_none()
        if row:
            row.value = value
        else:
            self.session.add(BotSetting(key=key, value=value))
        await self.session.flush()

    async def get_support_username(self) -> str:
        username = (await self.get("support_username")) or self._defaults.support_username
        return username if is_valid_telegram_username(username) else "PumpStreamSupport"

    async def get_payment_wallet(self) -> str:
        wallet = (await self.get("payment_wallet")) or self._defaults.payment_wallet
        return wallet if is_valid_solana_address(wallet) else ""

    async def get_invoice_prefix(self) -> str:
        prefix = ((await self.get("invoice_prefix")) or "PS").strip().upper()
        return prefix if re.fullmatch(r"[A-Z0-9]{1,16}", prefix) else "PS"
