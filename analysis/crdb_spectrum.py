"""Write crdb_spectrum.yaml:  measured all-particle spectra from the Cosmic-Ray Database (CRDB, lpsc.in2p3.fr/crdb;
energies in GeV, flux in 1 / (GeV m^2 s sr), errors as offsets from the flux).  Per experiment:  E (eV),
E dJ/dE (1 / (m^2 sr s)), and the low and high errors on it, statistical and systematic in quadrature;  upper
limits dropped.  Needs the network:  make crdb (from the repo root), or from analysis/:

    python crdb_spectrum.py crdb_spectrum.yaml

CRDB asks to be cited:  Maurin, Melot, Taillet, A&A 569, A32 (2014);  Maurin, Dembinski, Gonzalez et al., Univ. 6,
102 (2020);  Maurin, Ahlers, Dembinski et al., EPJC 83, 971 (2023).
"""
import csv
import sys
import urllib.request
from datetime import date
from pathlib import Path
import numpy as np

URL = "https://lpsc.in2p3.fr/crdb/rest.php?num=AllParticles&energy_type=ETOT&combo_level=0&format=csv"
EXPERIMENTS = {             # legend label:  CRDB sub-experiment;  all-particle, in our energy range
    "Tibet-III": "Tibet III (2000/11-2004/10) QGSJet01+HD",
    "KASCADE": "KASCADE (1996/10-2002/01) QGSJet01",
    "GAMMA": "GAMMA (2003/01-2007/12) SIBYLL",
    "IceTop-73": "IceTop-73 (2010/06-2011/05)",
    "KASCADE-Grande": "KASCADE-Grande (2003/01-2010/12) QGSJet-II",
    "HiRes/MIA": "HiRes-MIA (1993/08-1996/05)",
    "HiRes-I": "HiRes-I Monocular (1997/06-2005/06)",
    "HiRes-II": "HiRes-II Monocular (1999/12-2004/08)",
    "Auger": "Auger Hybrid (2004/01-2016/12) QGSJet-II-04+EPOS-LHC+SIBYLL2.3",
}

def flow(x):
    """A YAML flow list;  every number with a signed exponent, which YAML 1.1 needs to read it as a float."""
    return "[" + ", ".join(f"{v:.4e}" for v in x) + "]"

text = urllib.request.urlopen(URL, timeout=120).read().decode()
rows = [r for r in csv.reader(line for line in text.splitlines() if not line.startswith("#")) if r]
lines = [f"# measured all-particle spectra (CRDB, fetched {date.today()} by crdb_spectrum.py):  E (eV), "
         "E dJ/dE (1 / (m^2 sr s)), errors"]
for label, name in EXPERIMENTS.items():
    # columns:  E, flux, stat-, stat+, syst-, syst+, upper limit
    d = np.array([[r[3], r[6], r[7], r[8], r[9], r[10], r[15]] for r in rows if r[1] == name], dtype=float)
    assert len(d), f"{name}:  not in CRDB"
    d = d[d[:, 6] == 0]
    E = d[:, 0]
    lines += [f'"{label}":  # {name}',
              f"  E: {flow(E * 1e9)}",
              f"  EdJdE: {flow(E * d[:, 1])}",
              f"  lo: {flow(E * np.hypot(d[:, 2], d[:, 4]))}",
              f"  hi: {flow(E * np.hypot(d[:, 3], d[:, 5]))}"]
    print(f"{label:16s} {len(E):3d} points")
Path(sys.argv[1]).write_text("\n".join(lines) + "\n")
print("wrote", sys.argv[1])
