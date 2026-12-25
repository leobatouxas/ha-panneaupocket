"""Dernier panneau publié."""

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PanneauPocketConfigEntry
from .entity import PanneauPocketEntity, sign_attributes

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PanneauPocketConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Ajoute le capteur."""
    async_add_entities([LatestSignSensor(entry.runtime_data, "latest")])


class LatestSignSensor(PanneauPocketEntity, SensorEntity):
    """Titre du panneau affiché le plus récent."""

    @property
    def _latest(self) -> dict | None:
        return next((s for s in self.coordinator.data if s["active"]), None)

    @property
    def native_value(self) -> str | None:
        """Titre, limité aux 255 caractères d'un état."""
        return self._latest["title"][:255] if self._latest else None

    @property
    def extra_state_attributes(self) -> dict | None:
        """Résumé du panneau."""
        return sign_attributes(self._latest) if self._latest else None
