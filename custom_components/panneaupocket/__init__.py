"""PanneauPocket pour Home Assistant."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.typing import ConfigType

from .const import CARD_FILE, DOMAIN, MEDIA_DIR, MEDIA_URL, SIGNAL_UPDATED, STATIC_URL, VERSION
from .coordinator import PanneauPocketConfigEntry, PanneauPocketCoordinator
from .websocket import async_register_websocket

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.EVENT, Platform.SENSOR]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Expose la carte, les copies locales et la commande WebSocket."""
    media_root = Path(hass.config.path(MEDIA_DIR))
    await hass.async_add_executor_job(
        lambda: media_root.mkdir(parents=True, exist_ok=True)
    )
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(MEDIA_URL, str(media_root), True),
            StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "frontend"), True),
        ]
    )
    if "frontend" in hass.config.components:
        add_extra_js_url(hass, f"{STATIC_URL}/{CARD_FILE}?v={VERSION}")
    async_register_websocket(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: PanneauPocketConfigEntry) -> bool:
    """Démarre la relève d'une commune."""
    coordinator = PanneauPocketCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    @callback
    def notify_cards() -> None:
        async_dispatcher_send(hass, SIGNAL_UPDATED)

    entry.async_on_unload(coordinator.async_add_listener(notify_cards))
    # L'entrée n'est « chargée » qu'une fois cette fonction terminée.
    entry.async_on_unload(entry.async_on_state_change(notify_cards))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PanneauPocketConfigEntry) -> bool:
    """Arrête la relève. L'archive reste sur le disque."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
