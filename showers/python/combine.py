#!/usr/bin/env python3
"""
Configurable combination of HDF5 files containing CORSIKA-simulated showers.
"""
import argparse
import glob
import sys
import h5py
import pandas as pd
import numpy as np
import os

def determine_inputs(args):
    """Parse command line options to determine HDF5 input files."""
    patterns = list(args.patterns)

    if args.list:
        with open(args.list) as f:
            patterns += [line.strip() for line in f if line.strip() and not line.startswith("#")]

    if args.dir:
        patterns.append(f"{args.dir}/*.h5")

    if not patterns:
        sys.exit("ERROR:  No input files were specified. Use a glob pattern, --list, or --dir.")

    files = set()
    for file in patterns:
        matches = glob.glob(file)
        if not matches:
            sys.exit(f"ERROR:  requested file does not exist: {file}")
        files.update(matches)

    return sorted(files)

def dump_event(hf):
    """Print the event contents an open h5py.File."""
    events = pd.DataFrame(hf["events"][:])
    print(f"--- events ({len(events)} rows) ---")
    print(events.to_string())

def dump_grid(hf, n=None):
    """Print the grid contents an open h5py.File."""
    grid = pd.DataFrame(hf["grid"][:])
    if n is not None:
        print(f"--- grid ({len(grid)} rows, showing first {n}) ---")
        print(grid.head(n).to_string())
    else:
        print(f"--- grid ({len(grid)} rows) ---")
        print(grid.to_string())

def dump_grid_summary(summary):
    print("--- grid summary ---")
    for k, v in summary.items():
        print(f"{k:>20s}  {v:.6g}")

def event_record(hf):
    """Flatten the single event row of an open h5py.File."""
    ev = hf["events"][0]
    return {
        "event": int(ev["event"]),
        "primary_id": int(ev["primary_id"]),
        "E_GeV": float(ev["primary_energy_GeV"]),
        "zenith_deg": float(ev["zenith_deg"]),
        "azimuth_deg": float(ev["azimuth_deg"]),
        "first_int_height_km": float(ev["first_int_height_km"]),
        "n_muons": int(ev["n_muons"]),
    }


# rings about the core:  a 0-2 m disk, then 10 log rings per decade to the grid's edge (+-1000 m)
RING_EDGES = np.concatenate([[0.0], 2 * 10**(np.arange(28) / 10)])
RING_EDGES[-1] = 1000.0                       # 2 10^2.7 = 1002:  the grid ends at +-1000 m
SUB = 0.25                                    # m, the largest sub-cell
_share = {}                                   # (edges, keep) -> share of each cell's count in each ring

def shares(edges, keep):
    """Share of each cell (ix, iy) of a grid with these edges in each ring, for the cells keep(x0, x1, y0, y1):
    the cell split evenly into sub-cells (SUB m or finer), each sub-cell in the ring holding its centre."""
    key = (tuple(edges), keep.__name__)
    if key not in _share:
        d = edges[1] - edges[0]
        s = int(np.ceil(d / SUB))             # s x s sub-cells per cell
        u = (np.arange(s) + 0.5) / s * d      # sub-cell centres, from the cell's low edge
        n = len(edges) - 1
        out = np.zeros((n, n, len(RING_EDGES) - 1))
        for ix in range(n):
            for iy in range(n):
                x0, y0 = edges[ix], edges[iy]
                if not keep(x0, x0 + d, y0, y0 + d):
                    continue
                r = np.hypot(*np.meshgrid(x0 + u, y0 + u)).ravel()
                k = np.searchsorted(RING_EDGES, r, side="right") - 1
                k = k[k < len(RING_EDGES) - 1]
                out[ix, iy] = np.bincount(k, minlength=len(RING_EDGES) - 1) / s**2
        _share[key] = out
    return _share[key]

def inside(x0, x1, y0, y1):
    """Every fine cell."""
    return True

def outside(x0, x1, y0, y1):
    """A coarse cell outside the fine region (+-40 m)."""
    return not (x0 >= -40 - 1e-6 and x1 <= 40 + 1e-6 and y0 >= -40 - 1e-6 and y1 <= 40 + 1e-6)

def analyze_grid(hf):
    """Muons in rings about the core (RING_EDGES), and a thinning diagnostic, for the single shower in an open
    h5py.File.  Fine cells inside the fine region (+-40 m), coarse cells outside it.

    rho_<k>:  the muon density in ring k (muons / m^2):  the thinning-weight sum over the ring's area.
    n_stored_<k>:  the number of muons CORSIKA stored in ring k (the weight sum is rho_<k> times the ring's area).
    fine_nstored_median:  the median number of stored muons per fine cell, empty cells included."""
    if "grid_fine" not in hf:
        sys.exit(f"ERROR:  no fine grid (grid_fine) in {hf.filename}")
    coarse_edges = np.asarray(hf.attrs["bin_edges_m"], dtype=float)
    fine_edges = np.asarray(hf.attrs["fine_bin_edges_m"], dtype=float)
    assert np.isclose(fine_edges[0], -40) and np.isclose(fine_edges[-1], 40)
    fine = hf["grid_fine"][:]

    # each cell's count and stored muons shared out over the rings;  the fine grid's muons are in the coarse grid
    # too, so the coarse cells under the fine region are left out
    muons = np.zeros(len(RING_EDGES) - 1)
    stored = np.zeros(len(RING_EDGES) - 1)
    for grid, edges, keep in ((fine, fine_edges, inside), (hf["grid"][:], coarse_edges, outside)):
        sh = shares(edges, keep)[grid["ix"], grid["iy"]]
        muons += np.sum(grid["count"].astype(float)[:, None] * sh, axis=0)
        stored += np.sum(grid["n_stored"].astype(float)[:, None] * sh, axis=0)
    area = np.pi * (RING_EDGES[1:]**2 - RING_EDGES[:-1]**2)

    # the fine grid lists occupied cells only:  the empty ones count as zero stored muons
    n_cells = (len(fine_edges) - 1)**2
    n_stored = np.concatenate([fine["n_stored"], np.zeros(n_cells - len(fine))])

    out = {}
    for k in range(len(area)):
        out[f"rho_{k}"] = float(muons[k] / area[k])
    for k in range(len(area)):
        out[f"n_stored_{k}"] = float(stored[k])
    out["fine_nstored_median"] = float(np.median(n_stored))
    return out

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("patterns", nargs="*", help="glob pattern(s) or explicit file paths, e.g. corsika_h5/*.h5")
    parser.add_argument("--list", help="text file with one path/pattern per line")
    parser.add_argument("--dir", help="shorthand for DIR/*.h5")
    parser.add_argument("-o", "--output", default="events.feather", help="output Feather file (default: events.feather)")
    parser.add_argument("--dump_event", action="store_true", help="dump event tree contents to screen")
    parser.add_argument("--dump_grid",  action="store_true", help="dump grid content to screen")
    parser.add_argument("--save_event",  action="store_true", help="save event tree contents in output")
    parser.add_argument("--dump_grid_summary", action="store_true", help="dump grid summary to screen")
    parser.add_argument("--save_grid_summary", action="store_true", help="save grid summary in output")
    parser.add_argument("-n", "--max_files", type=int, default=None, help="process at most this many files per subdirectory")

    args = parser.parse_args()

    files = determine_inputs(args)

    if args.max_files is not None:
        per_dir = {}
        kept = []
        for f in files:
            d = os.path.dirname(os.path.abspath(f))
            per_dir[d] = per_dir.get(d, 0) + 1
            if per_dir[d] <= args.max_files:
                kept.append(f)
        print(f"INFO: limiting to {args.max_files} files per directory: "
              f"kept {len(kept)} of {len(files)} across {len(per_dir)} directories.")
        files = kept

    print(f"INFO: processing {len(files)} files.")

    any_save  = args.save_event or args.save_grid_summary
    need_grid = args.save_grid_summary or args.dump_grid_summary

    records = []
    for ifile, file in enumerate(files):
        print(f"INFO: processing file:  {file}")
        with h5py.File(file, "r") as hf:
            n_ev = hf["events"].shape[0]
            if n_ev != 1:
                print(f"WARNING: {file} has {n_ev} events; combine.py assumes one per file")
            if args.dump_event:
                dump_event(hf)
            if args.dump_grid:
                dump_grid(hf)
            if need_grid:
                summary = analyze_grid(hf)
                if args.dump_grid_summary:
                    dump_grid_summary(summary)
            if not any_save:
                continue
            rec = {"file_index": ifile, "file": file}
            if args.save_event:
                rec.update(event_record(hf))
            if args.save_grid_summary:
                rec.update(summary)
            records.append(rec)

    if any_save:
        df = pd.DataFrame(records)
        df.to_feather(args.output)
        print(f"{len(df)} records written to {args.output}")

if __name__ == "__main__":
    main()
