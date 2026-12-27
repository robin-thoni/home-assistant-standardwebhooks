"""Services."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import secrets
import time

import voluptuous as vol

from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    callback,
    SupportsResponse,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    _LOGGER,
    DOMAIN,
    SERVICE_SEND_WEBHOOK,
)


def _validate_webhook_id(value: str) -> str:
    """Validate the message ID used in Standard Webhooks signatures."""
    if not value or "." in value:
        raise vol.Invalid("webhook_id must be non-empty and must not contain '.'")
    return value


async def send_webhook(hass: HomeAssistant, service: ServiceCall) -> None:
    """Sign and send one Standard Webhooks request."""
    secret = service.data["secret"]
    encoded_secret = secret.removeprefix("whsec_")
    try:
        key = base64.b64decode(encoded_secret, validate=True)
    except (binascii.Error, ValueError) as err:
        raise HomeAssistantError("secret must be a valid base64-encoded key") from err

    body = json.dumps(service.data["body"], separators=(",", ":"), ensure_ascii=False)
    webhook_id = service.data.get("webhook_id") or f"msg_{secrets.token_urlsafe(24)}"
    timestamp = str(int(time.time()))
    signed_content = f"{webhook_id}.{timestamp}.{body}".encode("utf-8")
    digest = hmac.new(key, signed_content, hashlib.sha256).digest()
    signature = base64.b64encode(digest).decode("ascii")

    headers = {
        "Content-Type": "application/json",
        "webhook-id": webhook_id,
        "webhook-timestamp": timestamp,
        "webhook-signature": f"v1,{signature}",
    }

    session = async_get_clientsession(hass)
    try:
        _LOGGER.debug(f"Webhook: {body} {headers}")
        async with session.post(service.data["url"], data=body, headers=headers) as response:
            if not 200 <= response.status < 300:
                raise HomeAssistantError(
                    f"Webhook delivery failed with HTTP status {response.status}"
                )
    except HomeAssistantError:
        raise
    except Exception as err:
        raise HomeAssistantError(f"Webhook delivery failed: {err}") from err


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the services for the Standard Webhooks component."""

    async def async_handle_send_webhook(call: ServiceCall) -> None:
        await send_webhook(hass, call)

    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_SEND_WEBHOOK,
        async_handle_send_webhook,
        schema=vol.Schema(
            {
                vol.Required("url"): cv.url,
                vol.Required("secret"): cv.string,
                vol.Required("body"): vol.Any(
                    dict, list, str, int, float, bool, type(None)
                ),
                vol.Optional("webhook_id"): _validate_webhook_id,
            }
        ),
    )
