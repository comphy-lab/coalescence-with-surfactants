# Published data

Reduced data behind the manuscript figures as submitted, produced by the repository's
earlier scripts. These files are kept unchanged so that the rerun in `../rerun/` can be
compared with them. The runs that produced them carry no run manifest, so their exact
solver commit and numerical options are not recorded.

| Path | Contents | Figure |
|---|---|---|
| `lowPe/min_h_values_<k>.txt` | neck height `Min_h` and position `Min_x` at every output (step 0.1). `k` = 1–4: theta = 10 deg, t to 1000; `k` = 5–8: theta = 20 deg, t to 250. Within each group (beta, Pe) = (0.8, 1), (0.8, 10), (0.5, 1), (0.5, 10). | low-Pe scalings |
| `xf_vs_Pe.csv` | `Ma` (= beta), `Pe`, `x_f` | maximum excursion |
| `chi_max.csv` | `beta`, `Pe`, `chiMax` | stress cancellation (b) |
| `chi-beta0.1/`, `chi-beta0.5/` | `chi(t)`, signed and unsigned stress integrals for each Pe | stress cancellation (a) |
| `travelling/` | three full profiles (`x, h, p, Gamma`) and the neck history of the purely advective beta = 0.5 run | travelling wave |
| `collapse/theta<deg>_t<time>.csv` | `x, h` on abs(x) <= 0.12, beta = 0.1, Pe = 1, at the outputs nearest the plotted times | self-similar collapse |
| `clean/similarity_master.csv` | clean similarity profile `xi, H` written by the earlier similarity script (c = 0.272) | — |

`collapse/` is a windowed extract of two folders of full profiles that are no longer in
the tree; the full profiles remain in the repository history.
