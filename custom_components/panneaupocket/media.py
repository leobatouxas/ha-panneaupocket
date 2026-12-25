"""Copie locale des affiches et PDF, pour les relire après leur retrait."""

from __future__ import annotations

import asyncio
import hashlib
from io import BytesIO
import logging
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp
from PIL import Image, ImageOps

from .const import MEDIA_URL

_LOGGER = logging.getLogger(__name__)

MAX_BYTES = 20 * 1024 * 1024
MAX_SIZE = (1600, 2400)
TIMEOUT = aiohttp.ClientTimeout(total=45)


def _allowed(url: str) -> bool:
    parts = urlsplit(str(url))
    host = parts.hostname or ""
    return parts.scheme == "https" and (
        host == "app.panneaupocket.com"
        or (host.startswith("panneau-pocket.s3.") and host.endswith(".cloud.ovh.net"))
    )


def _save_image(raw: bytes, target: Path) -> None:
    """Réduit et réencode : les originaux sont des PNG de 1 à 2 Mo."""
    with Image.open(BytesIO(raw)) as source:
        image = ImageOps.exif_transpose(source)
        image.thumbnail(MAX_SIZE)
        if image.mode in ("RGBA", "LA", "P"):
            image = image.convert("RGBA")
            background = Image.new("RGB", image.size, "white")
            background.paste(image, mask=image.getchannel("A"))
            image = background
        buffer = BytesIO()
        image.convert("RGB").save(buffer, "JPEG", quality=84, progressive=True)
    _write(buffer.getvalue(), target)


def _write(raw: bytes, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".part")
    partial.write_bytes(raw)
    partial.replace(target)


async def _download(session: aiohttp.ClientSession, url: str) -> bytes:
    if not _allowed(url):
        raise ValueError(f"adresse refusée : {url}")
    async with session.get(url, timeout=TIMEOUT) as response:
        response.raise_for_status()
        if not _allowed(response.url):
            raise ValueError(f"redirection refusée : {response.url}")
        raw = bytearray()
        async for chunk in response.content.iter_chunked(65536):
            raw += chunk
            if len(raw) > MAX_BYTES:
                raise ValueError("fichier trop volumineux")
        return bytes(raw)


async def async_store_media(
    session: aiohttp.ClientSession, root: Path, city_id: str, media: dict
) -> bool:
    """Copie un média. Renvoie True si quelque chose a été ajouté."""
    name = hashlib.sha256(media["key"].encode()).hexdigest()[:24]
    changed = False
    wanted = [("local", media["image"], f"{name}.jpg")]
    if media["type"] == "pdf":
        wanted.append(("local_link", media["link"], f"{name}.pdf"))

    for field, url, filename in wanted:
        if media.get(field):
            continue
        target = root / city_id / filename
        try:
            raw = await _download(session, url)
            if field == "local":
                await asyncio.to_thread(_save_image, raw, target)
            elif raw.startswith(b"%PDF"):
                await asyncio.to_thread(_write, raw, target)
            else:
                raise ValueError("le fichier n'est pas un PDF")
        except (aiohttp.ClientError, TimeoutError, ValueError, OSError, Image.DecompressionBombError) as err:
            _LOGGER.warning("Copie impossible de %s : %s", url, err)
            continue
        media[field] = f"{MEDIA_URL}/{city_id}/{filename}"
        changed = True
    return changed
