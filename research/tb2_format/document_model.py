"""Format-independent research model; no dependency on production parsers."""
from dataclasses import dataclass
from enum import Enum


class GlyphState(str, Enum):
    UNCHECKED = "unchecked"
    DIRECT = "direct"
    FALLBACK = "fallback"
    SPACE = "space"
    MISSING = "missing"
    UNKNOWN = "unknown"


class GlyphKind(str, Enum):
    ORDINARY = "ordinary"
    EDITED = "edited"
    BALKEN = "balken"


class ParseStatus(str, Enum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    UNSUPPORTED = "unsupported"
    INVALID = "invalid"


@dataclass(frozen=True)
class Glyph:
    code: int
    offset: int
    size: int
    kind: GlyphKind = GlyphKind.ORDINARY
    state: GlyphState = GlyphState.UNCHECKED
    resolved_code: int | None = None
    plus_y: int | None = None
    width: int | None = None
    options: int | None = None

    def __post_init__(self):
        if not 0 <= self.code <= 255:
            raise ValueError("invalid original character byte")
        if self.resolved_code is not None and not 0 <= self.resolved_code <= 255:
            raise ValueError("invalid resolved character byte")
        if self.offset < 0 or self.size <= 0:
            raise ValueError("invalid glyph span")


@dataclass(frozen=True)
class TextLine:
    font: str
    offset: int
    glyphs: tuple[Glyph, ...] = ()
    height: float | None = None
    length: float | None = None
    gap: float | None = None

    @property
    def original_codes(self) -> bytes:
        return bytes(g.code for g in self.glyphs)


@dataclass(frozen=True)
class TextGroup:
    offset: int | None
    lines: tuple[TextLine, ...] = ()
    transform: tuple[float, ...] | None = None


@dataclass(frozen=True)
class Diagnostic:
    code: str
    message: str
    offset: int | None = None


@dataclass(frozen=True)
class Document:
    format_id: str
    status: ParseStatus
    groups: tuple[TextGroup, ...] = ()
    diagnostics: tuple[Diagnostic, ...] = ()
    expected_glyphs: int | None = None
    text_end: int | None = None

    @property
    def lines(self) -> tuple[TextLine, ...]:
        return tuple(line for group in self.groups for line in group.lines)

    @property
    def glyphs(self) -> tuple[Glyph, ...]:
        return tuple(g for line in self.lines for g in line.glyphs)

    @property
    def stored_count(self) -> int:
        return sum(len(line.glyphs) for line in self.lines)

    def count_state(self, state: GlyphState) -> int:
        return sum(g.state == state for g in self.glyphs)
