import platform
import struct

from tb2.build_identity import python_identity


def test_python_identity():
    assert python_identity() == f"Python: {platform.python_version()} ({struct.calcsize('P') * 8}-bit)"
