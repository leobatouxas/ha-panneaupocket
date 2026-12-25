"""Événement déclenché à chaque nouveau panneau."""

import asyncio

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.start import async_at_started

from .const import EVENT_NEW, EVENT_UPDATED
from .coordinator import PanneauPocketConfigEntry
from .entity import PanneauPocketEntity, sign_attributes

PARALLEL_UPDATES = 0
# Les automatisations s'arment pendant le démarrage : on leur laisse le temps.
STARTUP_DELAY = 10
# Deux événements dans la même milliseconde auraient le même état.
EVENT_SPACING = 0.1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PanneauPocketConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Ajoute l'événement."""
    async_add_entities([SignEvent(entry.runtime_data, "sign")])


class SignEvent(PanneauPocketEntity, EventEntity):
    """Nouveau panneau, ou panneau modifié par la mairie."""

    _attr_event_types = [EVENT_NEW, EVENT_UPDATED]
    _ready = False
    _draining = False

    async def async_added_to_hass(self) -> None:
        """Attend la fin du démarrage avant d'annoncer quoi que ce soit."""
        await super().async_added_to_hass()

        async def started(hass: HomeAssistant) -> None:
            self._ready = True
            self._schedule_drain(STARTUP_DELAY)

        self.async_on_remove(async_at_started(self.hass, started))

    @callback
    def _handle_coordinator_update(self) -> None:
        self._schedule_drain(0)
        super()._handle_coordinator_update()

    @callback
    def _schedule_drain(self, delay: float) -> None:
        if self._ready and not self._draining and self.coordinator.pending_events:
            self._draining = True
            self.coordinator.config_entry.async_create_background_task(
                self.hass, self._async_drain(delay), "panneaupocket_events"
            )

    async def _async_drain(self, delay: float) -> None:
        try:
            await asyncio.sleep(delay)
            while self.coordinator.pending_events:
                kind, sign = self.coordinator.pending_events.pop(0)
                self._trigger_event(kind, sign_attributes(sign))
                self.async_write_ha_state()
                await asyncio.sleep(EVENT_SPACING)
        finally:
            self._draining = False
