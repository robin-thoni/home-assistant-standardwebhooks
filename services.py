"""Services."""

from __future__ import annotations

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

import yaml

from .const import (
    _LOGGER,
    DOMAIN,
    SERVICE_DUMMY,
)

def dummy(service: ServiceCall) -> None:
    _LOGGER.debug("Dummy service called with data: %s", service.data)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the services for the Standard Webhooks component."""
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_DUMMY,
        dummy,
        schema=vol.Schema(
            {
            }
        ),
    )
