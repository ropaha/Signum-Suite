# Matrix profiling

Baseline: 14,578 files, 2,152 ABCD1114, 9,306 lines, 117,710 glyphs, 12 Digi, 22,024 nonidentity, zero V4 differences and errors. The shared line discovery remains heuristic.

Interpret six Real48 fields provisionally as a,b,c,d,x,y with linear matrix [[a,b],[c,d]]. Categories are mutually exclusive; translation is also counted independently. Orthogonality uses normalized column dot product; determinant sign detects reflection only for orthogonal cases. Nonorthogonal does not prove pure shear. Angle atan2(c,a) uses mathematical convention, not confirmed Signum screen orientation. Scale norms describe the matrix only, not ZooX/Y. Tolerance 1e-8. Examples contain numeric transforms and flags only, no text or paths. No production changes.
