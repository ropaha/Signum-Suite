"""Binary numeric representations used in Signum documents."""


def real48(raw):
    """Decode a six-byte Pascal Real48 value."""
    if len(raw) != 6:
        raise ValueError("Real48 requires six bytes")
    if not raw[0]:
        return 0.0
    mantissa = int.from_bytes(raw[1:], "little")
    return (-1 if mantissa >> 39 else 1) * (1 + (mantissa & ((1 << 39)-1)) / 2**39) * 2.0**(raw[0]-129)
