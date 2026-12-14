# Evidence log

## Initial observations

In the supplied SignumNext executable, ASCII strings were observed at file offsets:

- 0x116d798: TBLVersion1013_DontLoadFNTBlockMatrix
- 0x1283fbb: TBLGetZiTextShown
- 0x12842aa: TBLGetZiBi_BData
- 0x1283f43: TBLGetZiFontID

These are string locations, not confirmed function addresses or file format definitions.

One supplied modern TB2 starts with bytes 14 11 CD AB, followed by 05 00 00 00 and ASCII 11.48. Two observed 106-byte glyph sequences use marker 0x80 at glyph offset +1 and trailer 81 00 00 at +7. This agrees with the existing marker fix. Generality across historical versions remains unverified.

Next: inventory candidate markers across the archive; identify loader cross-references; verify record lengths and boundaries using historical samples. No format claims based solely on names.
