"""Flux des panneaux vers la carte.

Les panneaux passent par WebSocket et non par des attributs d'entité : ils
dépassent la limite de 16 Ko de l'historique.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SIGNAL_UPDATED


@callback
def async_register_websocket(hass: HomeAssistant) -> None:
    """Déclare la commande."""
    websocket_api.async_register_command(hass, ws_subscribe)


@websocket_api.websocket_command(
    {vol.Required("type"): "panneaupocket/subscribe", vol.Optional("city_id"): str}
)
@callback
def ws_subscribe(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Envoie les communes, puis à chaque relève."""
    city_id = msg.get("city_id")

    @callback
    def send() -> None:
        # La liste est relue à chaque envoi : une commune peut être ajoutée,
        # rechargée ou finir de démarrer après l'abonnement de la carte.
        cities = [
            entry.runtime_data.as_dict()
            for entry in hass.config_entries.async_entries(DOMAIN)
            if entry.state is ConfigEntryState.LOADED
            and city_id in (None, entry.runtime_data.city_id)
        ]
        connection.send_message(
            websocket_api.event_message(msg["id"], {"cities": cities})
        )

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(
        hass, SIGNAL_UPDATED, send
    )
    connection.send_result(msg["id"])
    send()
