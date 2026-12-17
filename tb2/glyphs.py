"""Temporary compatibility alias for historical research tools."""
import sys
from research.tb2_format.legacy import glyphs as _legacy

sys.modules[__name__] = _legacy
