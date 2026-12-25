"""Base commune des entités."""

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PanneauPocketCoordinator


def sign_attributes(sign: dict) -> dict:
    """Résumé d'un panneau, assez court pour un attribut."""
    text = sign["text"]
    image = next((m.get("local") or m["image"] for m in sign["media"]), None)
    return {
        "sign_id": sign["id"],
        "title": sign["title"],
        "summary": f"{text[:237]}…" if len(text) > 238 else text,
        "date": sign["date"],
        "kind": sign["kind"],
        "image": image,
        "url": sign["url"],
    }


class PanneauPocketEntity(CoordinatorEntity[PanneauPocketCoordinator]):
    """Entité rattachée à une commune."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: PanneauPocketCoordinator, key: str) -> None:
        """Rattache l'entité à sa commune."""
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.city_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.city_id)},
            name=coordinator.config_entry.title,
            manufacturer="PanneauPocket",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=coordinator.city["url"],
        )
