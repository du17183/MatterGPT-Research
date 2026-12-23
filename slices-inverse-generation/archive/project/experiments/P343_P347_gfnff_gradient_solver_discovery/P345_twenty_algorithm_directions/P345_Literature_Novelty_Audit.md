# 文献去重

查证 2026-12-08。数值方法先例与本地 P6、D01、P314–P337、P339、P341 对照并列。文献不是原创性的证明。

- N01 P6 joint reuses factorization but does not remove a native FD axis by the physical identity。 [Higham](https://doi.org/10.1137/0914050) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7)
- N02 P337 D02 preserves F summation order, not contrast of losses。 [Gill](https://doi.org/10.1137/0904025) · [Higham](https://doi.org/10.1137/0914050)
- N03 P340 diagnosed curvature, no prospective secant replay。 [Byrd](https://doi.org/10.1137/0916069) · [NW](https://doi.org/10.1007/978-0-387-40065-5)
- N04 state-dependent bounds; no zero-column deletion D08。 [Byrd](https://doi.org/10.1137/0916069) · [Gill](https://doi.org/10.1137/0904025)
- N05 different from P337 D05, which evaluates exact axis probes in a batch。 [Spall](https://doi.org/10.1109/9.119632) · [Gill](https://doi.org/10.1137/0904025)
- N06 uses explicit roundoff/truncation model, distinct from P344 fixed absolute/relative FD。 [Gill](https://doi.org/10.1137/0904025) · [SciPy](https://github.com/scipy/scipy/blob/v1.15.3/scipy/optimize/_numdiff.py)
- N07 P337 D02 affects scalar objective, this tests derivative reductions。 [Higham](https://doi.org/10.1137/0914050) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7)
- N08 not ordinary AD/P6; applies to held active branches only。 [Squire](https://doi.org/10.1137/S003614459631241X) · [Gill](https://doi.org/10.1137/0904025)
- N09 not P7 whole-request fallback or P6 all-gradient。 [SciPy](https://github.com/scipy/scipy/blob/v1.15.3/scipy/optimize/_numdiff.py) · [SLICES](https://www.nature.com/articles/s41467-023-42870-7)
- N10 diagnostic of stop uncertainty, no solver tolerance relaxation。 [Gill](https://doi.org/10.1137/0904025) · [Byrd](https://doi.org/10.1137/0916069)
- N11 reduces work inside F rather than replaying cached geometry。 [NW](https://doi.org/10.1007/978-0-387-40065-5) · [Byrd](https://doi.org/10.1137/0916069)
- N12 D04 removed pairs over bounded stencil; this predicts trajectory branch events。 [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [NW](https://doi.org/10.1007/978-0-387-40065-5)
- N13 P6 diagonal omits off-block couplings。 [NW](https://doi.org/10.1007/978-0-387-40065-5) · [Byrd](https://doi.org/10.1137/0916069)
- N14 changes curvature admission, not settings or history reuse。 [Byrd](https://doi.org/10.1137/0916069) · [NW](https://doi.org/10.1007/978-0-387-40065-5)
- N15 changes proposed α rather than FD interval or tolerance。 [NW](https://doi.org/10.1007/978-0-387-40065-5) · [Byrd](https://doi.org/10.1137/0916069)
- N16 changes f-origin, not P6's x scaling。 [Higham](https://doi.org/10.1137/0914050) · [Byrd](https://doi.org/10.1137/0916069)
- N17 line-search work class, not cached trials D06。 [NW](https://doi.org/10.1007/978-0-387-40065-5) · [Byrd](https://doi.org/10.1137/0916069)
- N18 P337 zero column only; distinct strict support test for simultaneous probes。 [CM](https://doi.org/10.1137/0604041) · [SciPy](https://github.com/scipy/scipy/blob/v1.15.3/scipy/optimize/_numdiff.py)
- N19 P6 used real GN diagonal scaling without dyadic representation requirement。 [Higham](https://doi.org/10.1137/0914050) · [Byrd](https://doi.org/10.1137/0916069)
- N20 not historical dense-path algebra or OAM translational D20。 [SLICES](https://www.nature.com/articles/s41467-023-42870-7) · [Byrd](https://doi.org/10.1137/0916069)
