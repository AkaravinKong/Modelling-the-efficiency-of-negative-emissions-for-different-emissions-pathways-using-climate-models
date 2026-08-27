# Modelling the efficiency of negative emissions across emissions pathways

Code for the MSc research paper *Modelling the efficiency of negative emissions for
different emissions pathways using climate models* (Imperial College London, Department of
Civil and Environmental Engineering, 2025–26).

The study measures the **perturbation airborne fraction (PAF)** — the share of removed
carbon that stays out of the atmosphere — across 16,302 MAGICC 7.6.0a3 simulations, varying
the removal method, deployment mode, deployment rate and start year against six SSP
emissions pathways, then repeating a reduced grid over 100 parameter sets from the IPCC
Sixth Assessment Report.

---

## What is here

```
run/          notebooks that drive MAGICC and write the result cache (built for Google Colab)
analysis/     notebooks that read the cache and produce every figure in the paper
params/       the 100 AR6 parameter-set identifiers and values used by the ensemble
```

| Folder | File | Purpose |
|---|---|---|
| `run/` | `Fossil&AFOLU_CDR_default.ipynb` | best-estimate runs, fossil and AFOLU channels |
| | `MC_ocean_cdr_7_6_colab.ipynb` | ensemble runs, ocean channel |
| | `monte_fossil_AFOLU_76.ipynb` | ensemble runs, fossil and AFOLU channels |
| | `Default_rerun_v2_colab.ipynb` | rebuilds the best-estimate cache in the v2 format |
| | `Default_LARGE_sizes_colab.ipynb` | the 10 and 20 GtC yr⁻¹ extension |
| `analysis/` | `paf_common.py` | **shared definitions — PAF, compensating flux, colours, figure saving.** Both analysis notebooks import from it so the two halves of the study cannot drift apart |
| | `Default_present.ipynb` | best-estimate figures (13 sections, Figures 1–19 and the appendix C/E set) |
| | `monte_present.ipynb` | ensemble figures (7 sections) |

The analysis/ notebooks are stored with their outputs, so every figure and printed table behind the paper can be read here without running anything. The run/ notebooks are stored as code only; they were executed on Colab against a cache that is not distributed.

---

## Reproducing the results

The two stages are independent. Stage 1 is expensive and was run on Colab; stage 2 runs in
seconds on a laptop once the cache exists.

### Stage 1 — generate the cache

1. Obtain MAGICC 7.6.0a3 (see **Not included** below) and make it available to the notebook.
2. Run the `run/` notebooks. Each writes pickled result masters into a cache directory:
   - `CACHE/Default/{fossil,afolu,ocean}_cdr_default_master_v2.pkl`
   - `CACHE/Default/{...}_cdr_default_master_LARGE.pkl`
   - `CACHE/Monte 100/baseline_76.pkl` and `cdr_{channel}_{mode}_{rate}_{start}.pkl`

The full cache is about 234 MB. It is **not** in this repository — see below.

### Stage 2 — produce the figures

1. Place the cache so that `paf_common.py` can find it. The paths it expects are set at the
   top of that file:
   ```python
   CACHE = os.path.join(V76, 'RUN on colab', 'CACHE')
   MC_PARAMS = os.path.join(V76, '..', 'Working File', 'marine_cdr', 'mc100_params.json')
   MAGCFG_DEFAULT = os.path.join(V76, 'OpenSoruce', 'run', 'MAGCFG_DEFAULTALL.CFG')
   ```
   Adjust them to your layout, or reproduce that layout.
2. Run `analysis/Default_present.ipynb`, then `analysis/monte_present.ipynb`.

Figures are written to `figures/<notebook>/<section>/`. Section names map to the paper:
`03_ssp_headline` → Figure 2, `04_dim_type` → Figures 3–6, `08_heatmap` → Figures 16–17,
`09_warming` → Figure 19, and so on. The `a1` section holds the poster figures, which are
not part of the paper.

---

## Not included, and why

**MAGICC 7.6.0a3.** Distributed by its developers under their own licence terms, which do
not permit redistribution here. Obtain it from the developers or from
[Zenodo record 17054564](https://doi.org/10.5281/zenodo.17054564). The paper inspects the
Fortran source directly, so a source build is needed to follow the equations quoted in the
appendices; the configuration file `MAGCFG_DEFAULTALL.CFG` ships with it.

**The result cache (~234 MB).** Regenerable from `run/`. Left out to keep the repository
small and because pickled objects are not a safe distribution format — `pickle.load`
executes code, so a reader should regenerate rather than trust a downloaded binary.

**The AR6 probabilistic distribution.** The 600-member parameter distribution was produced
by Zebedee Nicholls, Malte Meinshausen and Jared Lewis for the IPCC Sixth Assessment Report
and is licensed CC BY-NC 4.0. `params/mc100_params.json` holds only the 100 members this
study drew, for reproducibility of the sampling; the full distribution is not redistributed.

---

## Environment

Python 3.10 or later with `numpy`, `matplotlib`, `pandas` and `pymagicc`. The `run/`
notebooks were written for Google Colab and install what they need in their first cell.

---

## Citation and licence

If you use this code, please cite the paper. The code in this repository is released for
inspection and reuse; MAGICC itself and the AR6 parameter distribution carry their own
licence terms, described above.

**Author** Akaravin Kongvinyu · **Supervisor** Dr Yiannis Moustakis
