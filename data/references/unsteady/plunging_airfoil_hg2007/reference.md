# Plunging airfoil — Heathcote & Gursul (2007) rigid-foil thrust — reference data

**Case:** `plunging_airfoil_hg2007` — a rigid NACA-0012 in pure plunge (heave), amplitude
h0/c = 0.175, Strouhal St = 2 f h0 / U, Re ≈ 1e4 (laminar 2-D solve).
**Tier:** unsteady machinery (Stage-11 moving-body validation → **Stage-13** transition +
unsteady-airfoil validation is its proper ladder home).

## Source

Heathcote, S. & Gursul, I. (2007), "Flexible Flapping Airfoil Propulsion at Low Reynolds
Numbers," *AIAA Journal* 45(5):1066–1079. https://doi.org/10.2514/1.25431

The values come from **Samuel Heathcote's PhD thesis** (University of Bath, open access; whether the paper
above prints the same figure is not checked): `https://purehost.bath.ac.uk/ws/files/188126105/Samuel_Francis_Heathcote_thesis.pdf`, **Fig 6.7**
(p. 154), series "2D, Inflexible, Re=10,000". §6.3.7 describes the model: NACA 0012, 400 mm span, "with
end plates at both ends". The plunge amplitude is 17.5 mm on a 100 mm chord, so h = a/c = 0.175.

## Normalization convention (CONFIRMED)

Thesis Eqn 2.1: **C_T = T̄ / (½ ρ U∞² c)** — freestream velocity and chord (exactly the
convention this case assumed). St = 2 f h0 / U∞ (h0 the amplitude). **There is no
normalization mismatch.** Thrust is ~Re-independent over 10 000 ≤ Re ≤ 30 000 (thesis).

## `thrust.csv` — mean thrust coefficient vs Strouhal (ADR-054)

Columns: `strouhal` (St = 2 f h0 / U), `thrust_coefficient` (C_T = −C_D, freestream-normalized).

| St  | C_T   | `u95_input` | read between the markers (St, C_T) |
|-----|-------|-------------|------------------------------------|
| 0.2 | 0.168 | 11 %        | (0.170, 0.102) and (0.247, 0.273), both partly hidden |
| 0.3 | 0.424 | 6 %         | (0.286, 0.359), partly hidden, and (0.328, 0.551) |
| 0.4 | 0.856 | 5 %         | (0.371, 0.720) and (0.420, 0.948) |

- The markers are in `fig67_digitization.csv`, read by `scripts/stage24_digitize_hg_fig67.py`. The values are
  linear interpolations in C_T, rounded to three decimals. A unit test derives them again from that file.
- `u95_input` combines the reading, the axis, the Strouhal reading and the choice of interpolation with the
  5 % of the strain gauge (thesis §2.2.2). It is reported and never added to the 15 % band.
- Fig 2.10 gives the propulsive efficiency of the same model at the same St. It is not used yet.

## Superseded readings (history, not to be used)

This reference was read wrongly twice. Both sets are kept here because recorded runs were scored against them.

| Stage | C_T at St 0.2 / 0.3 / 0.4 | What went wrong |
|---|---|---|
| 11 | 0.04 / 0.11 / 0.21 | digitized values of unclear origin, probably confused with the efficiency |
| 12 to 24 | 0.20 / 0.22 / 0.30 | Fig 2.9 read as thrust against St. It plots thrust against the **reduced frequency k_G**, at one constant St of 0.19 (§2.2.3) |

The change from drag to thrust at St ≈ 0.17, which this file used to quote, belongs to the teardrop foil of
chapter 5. The conclusion that "the solver, not the reference, over-predicts" was wrong. The full Stage-12 text is
in the git history of this file.

## Cross-references (CFD reproductions, same regime + normalization)

- Camacho, Neves, Silva & Barata (2020), *Energies* 13(8):1861 (open access) — rigid plunging
  NACA-0012, explicit C_T = −mean(C_D) normalization; fitted Ct(St) gives ≈0.56–0.67 at St=0.4.
  https://doi.org/10.3390/en13081861
- Young & Lai (2004), *AIAA J* 42(10):2042 — the NS curve overplotted in Heathcote Fig 2.9 (against k_G).

## Tracking

Git-tracked scalar table (~100 bytes; forward-regime tier convention). A future *large* raw HG
dataset (full force histories / PIV) would move to DVC under `-r aero-nfs`.

## License

Experimental data published in Heathcote & Gursul (2007) / Heathcote PhD thesis; cited under
fair use. Digitized/estimated points carry no additional dataset license.
