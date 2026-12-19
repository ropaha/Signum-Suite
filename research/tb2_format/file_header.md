# Sequential file header

Verified on five uploaded samples: magic, two uint32-length strings, two unknown bytes, three Real48 values (width, height, factor). Width/height/factor agree with available LST references for Balken-01 and 2019-02-190. Header end is 51 for version 11.48, 53 for 11.27.1. Remaining prefix not decoded. JPEG SOI/EOI searches are diagnostic candidates only, not a validated image parser. No paths or text exported. Group discovery remains the reference for locating the prefix end.

Discovery baseline: 2158/2158 equal, 2175 groups, 9333 lines, 117899 glyphs. No production changes.
