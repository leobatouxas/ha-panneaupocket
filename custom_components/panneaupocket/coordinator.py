"""Relève périodique d'une commune et archive de ses panneaux."""

from __future__ import annotations

import logging
from pathlib import Path

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    BASE_URL,
    CONF_CITY_ID,
    CONF_URL,
    EVENT_NEW,
    EVENT_UPDATED,
    MEDIA_DIR,
    SCAN_INTERVAL,
    STORAGE_PREFIX,
    STORAGE_VERSION,
)
from .media import async_store_media
from .parser import Page, ParseError, city_url_from_page, parse_city_page

_LOGGER = logging.getLogger(__name__)
TIMEOUT = aiohttp.ClientTimeout(total=30)
MAX_MEDIA_TRIES = 5

type PanneauPocketConfigEntry = ConfigEntry[PanneauPocketCoordinator]


async def async_fetch(session: aiohttp.ClientSession, url: str) -> str:
    """Télécharge une page."""
    async with session.get(url, timeout=TIMEOUT) as response:
        response.raise_for_status()
        return await response.text()


async def async_resolve_city(session: aiohttp.ClientSession, city_id: str) -> Page:
    """Trouve l'adresse complète d'une commune à partir de son identifiant."""
    html = await async_fetch(session, f"{BASE_URL}/embeded/{city_id}")
    if not (url := city_url_from_page(html, city_id)):
        raise ParseError("commune introuvable")
    return parse_city_page(await async_fetch(session, url), url)


def _fingerprint(sign: dict) -> tuple:
    return (sign["title"], sign["html"], tuple(m["key"] for m in sign["media"]))


def sort_signs(signs: list[dict]) -> list[dict]:
    """Du plus récent au plus ancien, puis dans l'ordre du site."""
    ordered = sorted(signs, key=lambda s: s.get("position", 0))
    return sorted(ordered, key=lambda s: s["date"] or "", reverse=True)


class PanneauPocketCoordinator(DataUpdateCoordinator[list[dict]]):
    """Garde tous les panneaux vus, même après leur retrait du site."""

    config_entry: PanneauPocketConfigEntry

    def __init__(self, hass: HomeAssistant, entry: PanneauPocketConfigEntry) -> None:
        """Prépare la relève."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"PanneauPocket {entry.title}",
            update_interval=SCAN_INTERVAL,
        )
        self.city_id: str = entry.data[CONF_CITY_ID]
        self.city: dict = {"name": entry.title, "url": entry.data[CONF_URL]}
        self.pending_events: list[tuple[str, dict]] = []
        self._signs: dict[str, dict] = {}
        self._store: Store[dict] = Store(
            hass, STORAGE_VERSION, f"{STORAGE_PREFIX}{self.city_id}"
        )
        self._session = async_get_clientsession(hass)
        self._media_root = Path(hass.config.path(MEDIA_DIR))
        self._media_tries: dict[str, int] = {}

    async def _async_setup(self) -> None:
        if stored := await self._store.async_load():
            self.city = stored["city"]
            self._signs = stored["signs"]

    async def _async_update_data(self) -> list[dict]:
        try:
            html = await async_fetch(self._session, self.config_entry.data[CONF_URL])
            page = await self.hass.async_add_executor_job(
                parse_city_page, html, self.config_entry.data[CONF_URL]
            )
        except (aiohttp.ClientError, TimeoutError) as err:
            raise UpdateFailed(f"PanneauPocket injoignable : {err}") from err
        except ParseError as err:
            raise UpdateFailed(f"Page PanneauPocket illisible : {err}") from err

        first_run = not self._signs
        changed = self._merge(page)
        if first_run:
            # Tout serait « nouveau » : on remplit l'archive sans rien annoncer.
            changed = []

        # Une nouveauté attend son affiche, pour que la notification l'ait.
        for _, sign in changed:
            await self._async_store_sign_media(sign)
        self.pending_events.extend(changed)

        await self._async_save()
        self.config_entry.async_create_background_task(
            self.hass, self._async_fill_media(), "panneaupocket_media"
        )
        return sort_signs(list(self._signs.values()))

    def _merge(self, page: Page) -> list[tuple[str, dict]]:
        """Reporte la page dans l'archive et liste ce qui a changé."""
        now = dt_util.utcnow().isoformat()
        if page.city["logo"] == self.city.get("logo") and "logo_local" in self.city:
            page.city["logo_local"] = self.city["logo_local"]
        self.city = page.city
        changed: list[tuple[str, dict]] = []
        seen = set()

        for position, sign in enumerate(page.signs):
            seen.add(sign["id"])
            old = self._signs.get(sign["id"])
            event = None
            if old is None:
                event = EVENT_NEW
            elif _fingerprint(old) != _fingerprint(sign):
                event = EVENT_UPDATED

            if old:
                copies = {m["key"]: m for m in old["media"]}
                for media in sign["media"]:
                    for key in ("local", "local_link"):
                        if value := copies.get(media["key"], {}).get(key):
                            media[key] = value
            sign |= {
                "position": position,
                "first_seen": old["first_seen"] if old else now,
                "active": True,
                "removed_at": None,
            }
            self._signs[sign["id"]] = sign
            if event:
                changed.append((event, sign))

        for sign_id, sign in self._signs.items():
            if sign_id not in seen and sign["active"]:
                sign["active"] = False
                sign["removed_at"] = now

        changed.reverse()  # le plus récent est annoncé en dernier
        return changed

    async def _async_store_sign_media(self, sign: dict) -> bool:
        changed = False
        for media in sign["media"]:
            complete = media.get("local") and (
                media["type"] != "pdf" or media.get("local_link")
            )
            tries = self._media_tries.get(media["key"], 0)
            if complete or tries >= MAX_MEDIA_TRIES:
                continue
            self._media_tries[media["key"]] = tries + 1
            changed |= await async_store_media(
                self._session, self._media_root, self.city_id, media
            )
        return changed

    async def _async_fill_media(self) -> None:
        """Copie en arrière-plan ce qui manque encore."""
        changed = False
        for sign in list(self._signs.values()):
            changed |= await self._async_store_sign_media(sign)
        changed |= await self._async_store_logo()
        if changed:
            await self._async_save()
            self.async_update_listeners()

    async def _async_store_logo(self) -> bool:
        if not (logo := self.city.get("logo")) or self.city.get("logo_local"):
            return False
        media = {"key": logo, "type": "image", "image": logo}
        if not await async_store_media(
            self._session, self._media_root, self.city_id, media
        ):
            return False
        self.city["logo_local"] = media["local"]
        return True

    async def _async_save(self) -> None:
        await self._store.async_save({"city": self.city, "signs": self._signs})

    def as_dict(self) -> dict:
        """Données envoyées à la carte."""
        return {
            "city_id": self.city_id,
            "city": self.city,
            "ok": self.last_update_success,
            "signs": self.data or [],
        }
