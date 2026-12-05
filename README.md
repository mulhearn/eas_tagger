# eas_tagger

How often a network of smartphones, tagged by a few small scintillator detectors, records an extensive air
shower:  the rate of showers whose muon density reaches a detectable level, and how well taggers pick them out of
the background.  The write-up is `docs/tagger.tex` (`docs/tagger.pdf`, tracked).

## Layout

| Path | What |
|---|---|
| `analysis/` | The analysis:  `model.yaml` (every parameter), `model.py` (reads it), the notebooks, `crdb_spectrum.py`.  Figures go to `analysis/pdf/`, LaTeX tables to `analysis/tex/`, both made by `make` and tracked, so the write-up builds without the showers. |
| `showers/` | The CORSIKA showers:  `datasets/` (the file listings), `python/combine.py` (the shower tables), `corsika_steering.txt`, the sanity notebook.  Details:  `showers/README.md`. |
| `docs/` | The write-up and its fixed figures (`docs/figs/`). |
| `agents/` | Speculative work by Michael's agents (`agents/README.md`). |
| `install/` | The conda environment, `crayfis.yml`, and how to build it. |

## Notebooks

Run by `make` in this order (alphabetical), each from its own directory:

| Notebook | What it does |
|---|---|
| `analysis/aaa_muons.ipynb` | The muon model, fit to the CORSIKA showers:  the muon number N(E) = beta (E / epsilon)^eta, its fluctuations (sigma_a, sigma_b), and the stretched exponential lateral profile (lambda, xi);  the detectable area against the model;  writes `muons.yaml`, which `model.py` reads, so it runs first. |
| `analysis/corsika_rate.ipynb` | The detectable shower rate from the CORSIKA showers' detectable areas, against the analytic model;  the contributing energies. |
| `analysis/full_analytic.ipynb` | The analytic model:  spectrum against the measured data (`crdb_spectrum.yaml`), muon number against CORSIKA, the stretched exponential lateral profile, the detectable radius and rate;  writes `tex/model.tex`. |
| `analysis/shower_toy.ipynb` | The parameterized Monte Carlo ("the toy") of the detectable rate:  detectable area per energy, contributing energies and rate, against the analytic model |
| `analysis/tagging_analytic.ipynb` | Tagging with exact binomial probabilities:  phones alone, taggers, phones read out at the tags, and the significance;  writes `tex/tagging_summary_50.tex`. |
| `analysis/zzz_compare.ipynb` | Presentation only, run last:  comparisons across the notebooks above, from what they write to `analysis/results/` (not in git);  draws the contributing energies (CORSIKA, the parameterized Monte Carlo, the analytic model). |
| `showers/corsika_showers.ipynb` | Sanity checks of the shower table (no saved figures). |

## Building

With the `crayfis` environment active (`conda activate crayfis`), from the repo root:

    make tables     # the shower table, showers/tables/thinh_complete.feather, from the CORSIKA files (needs showers/data/)
    make            # every notebook, then docs/tagger.pdf
    make doc        # docs/tagger.pdf alone, from the figures and tables in git
    make crdb       # refresh analysis/crdb_spectrum.yaml from CRDB (needs the network;  the file is tracked)
    make clean-nb   # clear notebook outputs before a commit

`make` needs neither the network nor the CORSIKA files, only `showers/tables/thinh_complete.feather`;  `make doc`
needs only LaTeX.

## Inputs

- **Showers:**  CORSIKA, vertical protons at sea level, SIBYLL, thinning THIN 1e-6 1e4 0 with THINH 10. 10.,
  muons above 0.1 GeV;  the set `thinh_complete`, 9,175 showers, about 100 per energy step from 1e14 to
  3.3e19 eV, from Daniel's archive `corsika-spreadthinh.tgz`;  its five steps above 3.3e19 eV are left out (few
  showers, and muon numbers that stop rising:  a question for Daniel).  Not in git (`showers/data/`).  Its listing,
  `showers/datasets/thinh_complete.txt`, says which files.
- **Measured spectrum:**  all-particle spectra from the Cosmic-Ray Database (CRDB, lpsc.in2p3.fr/crdb), nine
  experiments from 1e14 to 1e20 eV;  `crdb_spectrum.py` lists them and the papers CRDB asks to be cited.  The model
  spectrum itself is the power law in `model.yaml`;  the data are for comparison.
- **Everything else:**  `analysis/model.yaml`, one place, with units and comments.

## Where the numbers come from

| Number | Notebook |
|---|---|
| N(E) fit (beta, eta) | `aaa_muons` |
| Detectable rate, CORSIKA | `corsika_rate` |
| Detectable rate, analytic (closed form and numerical) | `full_analytic` |
| Detectable rate, parameterized MC | `shower_toy` |
| Tags, combinatoric tags, phones at the tags, significance | `tagging_analytic` (`tex/tagging_summary_50.tex`) |
