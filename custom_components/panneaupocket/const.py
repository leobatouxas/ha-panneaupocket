"""Constantes de l'intégration PanneauPocket."""

from datetime import timedelta

DOMAIN = "panneaupocket"
VERSION = "1.0.1"

BASE_URL = "https://app.panneaupocket.com"
SCAN_INTERVAL = timedelta(minutes=30)

CONF_CITY_ID = "city_id"
CONF_URL = "url"

STORAGE_VERSION = 1
STORAGE_PREFIX = f"{DOMAIN}."

MEDIA_DIR = DOMAIN
MEDIA_URL = "/panneaupocket_media"
STATIC_URL = "/panneaupocket_static"
CARD_FILE = "panneaupocket-card.js"

EVENT_NEW = "new"
EVENT_UPDATED = "updated"

SIGNAL_UPDATED = f"{DOMAIN}_updated"
