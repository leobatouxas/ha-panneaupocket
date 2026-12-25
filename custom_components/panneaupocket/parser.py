"""Lecture des pages publiques de PanneauPocket.

Le site n'a pas d'API documentée : tout ce qui dépend de son HTML est ici.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape
from html.parser import HTMLParser
import re
from urllib.parse import urljoin, urlsplit

from .const import BASE_URL

VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "wbr"}
KEEP_TAGS = {"p", "br", "strong", "em", "u", "ul", "ol", "li", "a"}
RENAME_TAGS = {
    "b": "strong", "i": "em", "div": "p",
    "h1": "strong", "h2": "strong", "h3": "strong", "h4": "strong",
}  # fmt: skip
SKIP_TAGS = {"script", "style", "iframe", "object", "svg", "template"}
LINK_SCHEMES = {"http", "https", "mailto", "tel"}

_CITY_LINK = re.compile(r"/ville/(\d+)-([a-z0-9-]+)", re.IGNORECASE)
_CITY_ID = re.compile(r"/(?:ville|embeded)/(\d+)")
_SIGN_ID = re.compile(r"[?&]panneau=(\d+)")
_DATE = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
_INVISIBLE = re.compile("[\ufeff\u200b\u2060]")


class ParseError(Exception):
    """La page reçue n'est pas une page de commune reconnue."""


@dataclass
class Page:
    """Contenu d'une page de commune."""

    city: dict
    signs: list[dict]


@dataclass
class Node:
    """Élément HTML minimal."""

    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list[Node | str] = field(default_factory=list)

    @property
    def classes(self) -> list[str]:
        """Classes CSS de l'élément."""
        return self.attrs.get("class", "").split()

    def iter(self):
        """Parcourt l'élément et ses descendants."""
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.iter()

    def find(self, cls: str) -> Node | None:
        """Premier descendant qui porte cette classe."""
        return next((n for n in self.iter() if cls in n.classes), None)

    def text(self) -> str:
        """Texte brut, espaces normalisés."""
        parts: list[str] = []

        def walk(node: Node) -> None:
            for child in node.children:
                if isinstance(child, str):
                    parts.append(child)
                else:
                    walk(child)
                    if child.tag in ("p", "br", "li", "div"):
                        parts.append(" ")

        walk(self)
        return clean_text("".join(parts))


class _TreeBuilder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self._stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: v or "" for k, v in attrs})
        self._stack[-1].children.append(node)
        if tag not in VOID_TAGS:
            self._stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self._stack[-1].children.append(Node(tag, {k: v or "" for k, v in attrs}))

    def handle_endtag(self, tag):
        for index in range(len(self._stack) - 1, 0, -1):
            if self._stack[index].tag == tag:
                del self._stack[index:]
                return

    def handle_data(self, data):
        self._stack[-1].children.append(data)


def clean_text(value: str) -> str:
    """Retire les caractères invisibles et normalise les espaces."""
    return re.sub(r"\s+", " ", _INVISIBLE.sub("", value)).strip()


def city_id_from_input(value: str) -> str | None:
    """Identifiant de commune dans une adresse, ou identifiant seul."""
    value = value.strip()
    if value.isdigit():
        return value
    if urlsplit(value).hostname != urlsplit(BASE_URL).hostname:
        return None
    match = _CITY_ID.search(value)
    return match[1] if match else None


def city_url_from_page(html: str, city_id: str) -> str | None:
    """Adresse complète de la commune, telle que la donne la page intégrée."""
    for match in _CITY_LINK.finditer(html):
        if match[1] == city_id:
            return f"{BASE_URL}/ville/{match[1]}-{match[2]}"
    return None


def _sanitize(node: Node) -> str:
    """HTML réduit à une liste blanche, sans attribut ni couleur d'origine.

    Le contenu vient d'un tiers et finit dans l'interface de Home Assistant.
    """
    out: list[str] = []
    for child in node.children:
        if isinstance(child, str):
            out.append(escape(_INVISIBLE.sub("", child), quote=False))
            continue
        if child.tag in SKIP_TAGS or child.tag == "img":
            continue
        tag = RENAME_TAGS.get(child.tag, child.tag)
        if tag == "br":
            out.append("<br>")
            continue
        inner = _sanitize(child)
        if tag not in KEEP_TAGS:
            out.append(inner)
        elif not re.sub(r"<[^>]*>|\s", "", inner):
            out.append(" " if tag != "p" else "")
        elif tag == "a":
            href = child.attrs.get("href", "").strip()
            if urlsplit(href).scheme.lower() in LINK_SCHEMES:
                out.append(
                    f'<a href="{escape(href)}" target="_blank" rel="noreferrer noopener">{inner}</a>'
                )
            else:
                out.append(inner)
        else:
            out.append(f"<{tag}>{inner}</{tag}>")
    return "".join(out)


def _media_key(url: str) -> str:
    """Nom de fichier stable, sans l'empreinte de cache qui suit."""
    parts = [p for p in urlsplit(url).path.split("/") if p]
    return next((p for p in reversed(parts) if "." in p), parts[-1] if parts else url)


def _extract_media(content: Node) -> list[dict]:
    """Sépare les affiches et PDF joints du texte, et les retire du contenu."""
    media: list[dict] = []
    kept: list[Node | str] = []
    for child in content.children:
        if isinstance(child, Node) and child.tag in ("a", "img"):
            image = next((n for n in child.iter() if n.tag == "img"), None)
            if image is not None and image.attrs.get("src"):
                preview = urljoin(BASE_URL, image.attrs["src"])
                link = urljoin(BASE_URL, child.attrs.get("href") or preview)
                pdf = "/pdf/" in link or "/sign_pdf/" in preview
                media.append(
                    {
                        "key": _media_key(preview),
                        "type": "pdf" if pdf else "image",
                        "image": preview,
                        "link": link,
                    }
                )
                continue
        kept.append(child)
    content.children = kept
    return media


def _parse_sign(item: Node, city_url: str) -> dict | None:
    copy = next((n.attrs["data-copy"] for n in item.iter() if "data-copy" in n.attrs), "")
    match = _SIGN_ID.search(copy)
    title, content = item.find("title"), item.find("content")
    if not match or title is None or content is None:
        return None

    date_node = item.find("date")
    date_text = date_node.text() if date_node else ""
    date = _DATE.search(date_text)
    icon = item.find("sign-type-icon")
    kind = _media_key(icon.attrs.get("src", "")).split(".")[0] if icon else "info"

    media = _extract_media(content)
    return {
        "id": match[1],
        "title": title.text() or "Sans titre",
        "html": _sanitize(content).strip(),
        "text": content.text(),
        "date": f"{date[3]}-{date[2]}-{date[1]}" if date else None,
        "modified": "modifi" in date_text.lower(),
        "kind": kind,
        "media": media,
        "url": f"{city_url}?panneau={match[1]}",
    }


def parse_city_page(html: str, city_url: str) -> Page:
    """Extrait la commune et ses panneaux d'une page /ville/."""
    builder = _TreeBuilder()
    builder.feed(html)
    builder.close()

    page = builder.root.find("page-city")
    if page is None:
        raise ParseError("page de commune non reconnue")

    header = page.find("frame-city-info")
    title = header.find("title").text() if header and header.find("title") else ""
    name, _, postcode = title.rpartition(" - ")
    logo = None
    if header and (image := header.find("image")):
        style = " ".join(n.attrs.get("style", "") for n in image.iter())
        if found := re.search(r"url\(['\"]?(https://[^)'\"]+)", style):
            logo = found[1]

    items = [n for n in page.iter() if "sign-carousel--item" in n.classes]
    signs = [sign for item in items if (sign := _parse_sign(item, city_url))]
    if items and not signs:
        raise ParseError("panneaux présents mais illisibles")

    return Page(
        city={"name": name or title, "postcode": postcode, "logo": logo, "url": city_url},
        signs=signs,
    )
