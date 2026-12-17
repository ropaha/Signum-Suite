"""Temporary compatibility alias for historical research tools."""
import sys
from research.tb2_format.legacy import variable_search as _legacy

sys.modules[__name__] = _legacy
