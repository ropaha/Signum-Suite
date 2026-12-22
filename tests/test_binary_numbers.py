import pytest
from tb2.binary_numbers import real48
from tb2 import structure_historical, structure_modern
from tb2.document_parser import FORMATS, HISTORICAL_FORMATS
from tb2.reader_0854 import read_085x


def test_shared_real48():
    assert structure_historical.real48 is structure_modern.real48 is real48
    assert real48(bytes(6)) == 0
    assert real48(bytes.fromhex("810000000000")) == 1
    assert real48(bytes.fromhex("810000000080")) == -1
    assert real48(bytes.fromhex("810000000040")) == 1.5
    assert real48(bytes.fromhex("820000000000")) == 2
    with pytest.raises(ValueError):
        real48(bytes(5))


def test_historical_signatures():
    assert len(HISTORICAL_FORMATS) == 9
    for magic, fmt in FORMATS.items():
        if fmt in HISTORICAL_FORMATS:
            assert read_085x(magic).format_id == fmt
        else:
            with pytest.raises(ValueError):
                read_085x(magic)
