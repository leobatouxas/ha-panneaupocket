"""Ajout d'une commune par l'interface."""

from __future__ import annotations

from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_CITY_ID, CONF_URL, DOMAIN
from .coordinator import async_resolve_city
from .parser import ParseError, city_id_from_input


class PanneauPocketConfigFlow(ConfigFlow, domain=DOMAIN):
    """Demande l'adresse de la commune."""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Vérifie l'adresse et crée l'entrée."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not (city_id := city_id_from_input(user_input[CONF_URL])):
                errors[CONF_URL] = "invalid_url"
            else:
                await self.async_set_unique_id(city_id)
                self._abort_if_unique_id_configured()
                try:
                    page = await async_resolve_city(
                        async_get_clientsession(self.hass), city_id
                    )
                except (aiohttp.ClientError, TimeoutError):
                    errors["base"] = "cannot_connect"
                except ParseError:
                    errors[CONF_URL] = "not_found"
                else:
                    return self.async_create_entry(
                        title=page.city["name"],
                        data={CONF_CITY_ID: city_id, CONF_URL: page.city["url"]},
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Required(CONF_URL): str}), user_input
            ),
            errors=errors,
        )
