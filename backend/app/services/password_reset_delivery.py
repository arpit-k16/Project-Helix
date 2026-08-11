from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class PasswordResetDeliveryService:
    async def send_password_reset(self, *, email: str, token: str) -> None:
        token_fingerprint = f"{token[:4]}...{token[-4:]}"
        logger.info(
            "password_reset_requested",
            extra={"email": email, "reset_token_fingerprint": token_fingerprint},
        )
