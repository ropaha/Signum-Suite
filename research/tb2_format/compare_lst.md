# TB2/LST comparison

Experimental read-only comparator for ABCD1114. Pass explicit pairs because Signum exports may be renamed .txt or .lst. Windows ANSI is assumed. The listing's middle dot is treated as a space (FA). Split plus rows are joined. Compare rounded ZooX/Y within 0.005001. Compare line parameters, raw code, position and width hypotheses, Digi flag (gOptions bit 1), and Digi prefix dimensions/point count. Differences are evidence to investigate, not automatically parser bugs. Text preview is provisional for non-ASCII fonts. Only T/F glyph rows are supported. Reports contain pair numbers and field/index mismatches, no paths or customer text. No production changes.

Example: `python research/tb2_format/compare_lst.py --pair Cortana-01.TB2 Cortana-01.txt --output lst_report.json`
