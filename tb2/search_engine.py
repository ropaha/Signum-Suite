"""Temporary compatibility alias for historical research tools."""
import sys
from research.tb2_format.legacy import search_engine as _legacy

sys.modules[__name__] = _legacy
