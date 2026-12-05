# CORSIKA showers

Showers simulated with CORSIKA, vertical protons at sea level, SIBYLL, thinning THIN 1e-6 1e4 0 and
THINH 10. 10., muons above 0.1 GeV.  See steering card at corsika_steering.txt.

showers/
  README.md              (this file)
  corsika_steering.txt   notes on CORSIKA steering
  corsika_showers.ipynb  sanity check plots
  python/                python utilities for processing CORSIKA showers
  datasets/              file listings for specific data sets
  data/                  (not in git) imported CORSIKA showers
  tables/                (not in git) processed data

In data, there is one HDF5 file per CORSIKA shower containing:

  events      one row:  primary_id, primary_energy_GeV, zenith_deg, azimuth_deg,
              first_int_height_km, n_muons
  grid        muon counts on a 20 m grid (100 x 100 cells, +-1 km):  one row per
              occupied cell, with ix, iy, count, density_per_m2, mean_energy_GeV, n_stored
  grid_fine   the same on an 81 x 81 grid of 0.988 m cells inside +-40 m around the core
              (its muons are also counted in grid)
  attributes  bin edges and cell widths of both grids, the CORSIKA file name

Thinned showers:  count and density are sums of thinning weights;  n_stored is the
number of muons CORSIKA actually stored in the cell (small n_stored means a noisy cell).
python/read_muons_h5.py prints the contents of one file.

The combine.py utility produces tables with one row per shower:
energy and geometry, muon number, the muons in 28 rings about the core (RING_EDGES in combine.py:  a 0-2 m
disk, then 10 log rings per decade to 1000 m;  fine cells inside +-40 m, coarse cells outside, each cell shared
among the rings by area):  the density `rho_k` (muons/m^2, the thinning-weight sum over the ring's area) and the
number of muons stored `n_stored_k`, and the median number of stored muons per fine cell (`fine_nstored_median`).
The showers are vertical, so the rings lose nothing;  they average out the counting noise of single cells.

datasets:  thinh_complete (9,175 showers, about 100 per energy step, 1e14 to 3.3e19 eV;  lighter thinning:
           THINH 10. 10. added to the card), from Daniel's corsika-spreadthinh.tgz;  the archive's five steps
           above 3.3e19 eV left out (see the listing).  Earlier sets, retired:
           finecore_complete (crayfis_finecore_complete.tgz, 9,360 showers, the card above without THINH:  about
           a third as many stored muons per fine cell, so noisier near the core) and finecore_thinh
           (crayfis_finecore_thinh.tgz, 922 showers, all in thinh_complete).  data/ keeps them for now.

make tables: python/combine.py on datasets/X.txt to make tables/X.feather.

