

"""Surface DIC, pH and temperature ~100 km west of Thorsminde from Copernicus.

  DIC : NWSHELF_ANALYSISFORECAST_BGC_004_002   (Jul 2024 onwards)
  pH  : same product, and optionally the long reanalysis
        NWSHELF_MULTIYEAR_BGC_004_011           (1993 onwards)

Setup (once):
    pip install copernicusmarine
    copernicusmarine login        # skip if you already logged in on this PC
Run:
    python dic_thorsminde.py      (or press Run in Spyder)
Dataset IDs are detected automatically; if detection fails, run
    copernicusmarine describe --product-id <PRODUCT>
and paste the ID into DATASET_IDS below.
"""
import os
import sys

import copernicusmarine as cm
import pandas as pd

# --- Copernicus Marine login: fill in once ----------------------------------
# Don't share or upload the script with your password filled in.
USERNAME = ""
PASSWORD = ""

if USERNAME and PASSWORD:
    # Environment variables are read by every toolbox call in this run...
    os.environ["COPERNICUSMARINE_SERVICE_USERNAME"] = USERNAME
    os.environ["COPERNICUSMARINE_SERVICE_PASSWORD"] = PASSWORD
    # ...and login() also saves a credentials file, so later runs need nothing.
    if not cm.login(username=USERNAME, password=PASSWORD, force_overwrite=True):
        sys.exit("Copernicus login failed: check USERNAME / PASSWORD.")


LAT, LON = 56.373, 6.657  # The point used for wind data
RHO = 1025.0              # kg/m3, used to convert mmol/m3 -> umol/kg

FORECAST = "NWSHELF_ANALYSISFORECAST_BGC_004_002"
REANALYSIS = "NWSHELF_MULTIYEAR_BGC_004_011"
INCLUDE_REANALYSIS_PH = True  # also fetch 1993-present pH from the reanalysis

# Optional manual overrides: {(product, variable): dataset_id}
DATASET_IDS = {}

# Variable short names / standard names to look for
VARS = {
    "dissic": {"names": {"dissic"},
               "std": "mole_concentration_of_dissolved_inorganic_carbon_in_sea_water",
               "id_hint": "dic"},
    "ph": {"names": {"ph"},
           "std": "sea_water_ph_reported_on_total_scale",
           "id_hint": "ph"},
    "thetao": {"names": {"thetao"},
               "std": "sea_water_potential_temperature",
               "id_hint": "t"},
}

# Temperature lives in the physics products
FORECAST_PHY = "NWSHELF_ANALYSISFORECAST_PHY_004_013"
REANALYSIS_PHY = "NWSHELF_MULTIYEAR_PHY_004_009"
INCLUDE_REANALYSIS_T = True  # also fetch 1993-present temperature


def find_dataset(product, var):
    """Return (dataset_id, variable_name_in_file) for var in product."""
    if (product, var) in DATASET_IDS:
        return DATASET_IDS[(product, var)], var
    spec = VARS[var]
    cat = cm.describe(product_id=product)
    hits = []
    for prod in cat.products:
        for d in prod.datasets:
            found = None
            try:
                for ver in d.versions:
                    for p in ver.parts:
                        for s in p.services:
                            for v in s.variables:
                                if (v.short_name in spec["names"]
                                        or getattr(v, "standard_name", None) == spec["std"]):
                                    found = v.short_name
            except AttributeError:
                pass
            # fall back to dataset-name hint, e.g. "...bgc-ph_anfc..."
            if found is None and f"-{spec['id_hint']}_" in d.dataset_id.lower():
                found = var
            if found:
                hits.append((d.dataset_id, found))
    if not hits:
        sys.exit(f"No '{var}' dataset found in {product}; run "
                 f"'copernicusmarine describe --product-id {product}' and set DATASET_IDS.")
    # Prefer daily, 3D datasets
    hits.sort(key=lambda h: ("P1D" not in h[0], "3D" not in h[0]))
    print(f"[{product}] '{var}' datasets found: {[h[0] for h in hits]}")
    return hits[0]


def point_series(product, var):
    ds_id, vname = find_dataset(product, var)
    print(f"Using {ds_id} (variable '{vname}')")
    ds = cm.open_dataset(
        dataset_id=ds_id,
        variables=[vname],
        minimum_longitude=LON - 0.15, maximum_longitude=LON + 0.15,
        minimum_latitude=LAT - 0.10, maximum_latitude=LAT + 0.10,
        minimum_depth=0, maximum_depth=5,
    )
    da = ds[vname].sel(latitude=LAT, longitude=LON, method="nearest")
    if "depth" in da.dims:
        da = da.isel(depth=0)
    da = da.load()
    units = da.attrs.get("units", "")
    print(f"  grid point {float(da.latitude):.3f}N {float(da.longitude):.3f}E, "
          f"units in file: '{units}'")
    s = da.to_series()
    s.index = pd.to_datetime(s.index)
    # Analysis-forecast products include several days of forecast after today:
    # keep only past days (analysis/hindcast), drop the forecast part.
    cutoff = pd.Timestamp.today().normalize() - pd.Timedelta(days=1)
    n_fc = int((s.index > cutoff).sum())
    if n_fc:
        print(f"  dropping {n_fc} forecast time steps after {cutoff:%Y-%m-%d}")
    s = s[s.index <= cutoff]
    return s, units


def dic_to_umol_kg(s, units):
    u = units.lower().replace(" ", "").replace("^", "")
    if u in ("mmolm-3", "mmol/m3", "mmolm**-3"):
        return s * 1000.0 / RHO, "umol/kg"
    if u in ("molm-3", "mol/m3", "molm**-3"):
        return s * 1e6 / RHO, "umol/kg"
    return s, units or "file units"


def summarise(s, label, fmt):
    monthly = s.groupby([s.index.year, s.index.month]).agg(["mean", "min", "max"])
    monthly.index.names = ["year", "month"]
    with pd.option_context("display.float_format", fmt.format,
                           "display.max_rows", 500):
        print(f"\nMonthly surface {label}:")
        print(monthly)
    print(f"Whole record: mean {fmt.format(s.mean())}, min {fmt.format(s.min())}, "
          f"max {fmt.format(s.max())}  ({s.index.min():%Y-%m-%d} to {s.index.max():%Y-%m-%d})")


# --- DIC (forecast product) ------------------------------------------------
dic, dic_units = point_series(FORECAST, "dissic")
dic, dic_lab = dic_to_umol_kg(dic, dic_units)
summarise(dic, f"DIC ({dic_lab})", "{:.0f}")

# --- pH (forecast product, same period as DIC) -----------------------------
ph, _ = point_series(FORECAST, "ph")
summarise(ph, "pH (total scale), forecast product", "{:.3f}")

# --- Temperature (forecast physics product) --------------------------------
temp, _ = point_series(FORECAST_PHY, "thetao")
temp = temp.resample("1D").mean()  # in case the dataset is hourly
summarise(temp, "temperature (degC), forecast product", "{:.1f}")

dic_col = f"dic_{dic_lab.replace('/', '_per_')}"
out = pd.DataFrame({dic_col: dic.resample("1D").mean(),
                    "ph_total": ph.resample("1D").mean(),
                    "temp_degC": temp})  # all on the same daily grid
out.index.name = "time"
out.to_csv("dic_ph_eins_south_daily.csv")
print("\nSaved dic_ph_eins_south_daily.csv")

# --- Temperature (reanalysis, long record) ---------------------------------
if INCLUDE_REANALYSIS_T:
    t_re, _ = point_series(REANALYSIS_PHY, "thetao")
    t_re = t_re.resample("1D").mean()
    clim = t_re.groupby(t_re.index.month).agg(["mean", "min", "max"])
    clim.index.name = "month"
    with pd.option_context("display.float_format", "{:.1f}".format):
        print(f"\nSurface temperature monthly climatology, reanalysis "
              f"{t_re.index.min():%Y}-{t_re.index.max():%Y} (degC):")
        print(clim)
    print(f"Annual mean: {t_re.mean():.1f} degC "
          f"(DHI HDUKNS3D 2013-2022 gave 12.0 degC)")
    sub = t_re["2013":"2022"]
    if len(sub):
        print(f"Reanalysis 2013-2022 mean, same period as DHI: {sub.mean():.1f} degC")
    t_re.rename("temp_degC").to_csv("temp_eins_south_reanalysis.csv", header=True)
    print("Saved temp_eins_south_reanalysis.csv")

# --- pH (reanalysis, long record) ------------------------------------------
if INCLUDE_REANALYSIS_PH:
    ph_re, _ = point_series(REANALYSIS, "ph")
    clim = ph_re.groupby(ph_re.index.month).agg(["mean", "min", "max"])
    clim.index.name = "month"
    with pd.option_context("display.float_format", "{:.3f}".format):
        print(f"\npH monthly climatology, reanalysis "
              f"{ph_re.index.min():%Y}-{ph_re.index.max():%Y}:")
        print(clim)
    annual = ph_re.groupby(ph_re.index.year).mean()
    with pd.option_context("display.float_format", "{:.3f}".format):
        print("\npH annual means (reanalysis):")
        print(annual.to_string())
    ph_re.rename("ph_total").to_csv("ph_eins_south_reanalysis.csv", header=True)
    print("Saved ph_eins_south_reanalysis.csv")


# --- Average over the longest period common to DIC, pH and temperature -------
def common_period_average(df):
    """Mean of each column over the days where every column has data."""
    both = df.dropna()
    if both.empty:
        sys.exit("No overlapping days between DIC, pH and temperature.")
    start, end = both.index.min(), both.index.max()
    # Trim to whole years (counted back from the end) so no season is overweighted
    n_years = int((end - start).days // 365.25)
    if n_years >= 1:
        start = end - pd.DateOffset(years=n_years) + pd.Timedelta(days=1)
        both = both.loc[start:end]
    full = df.loc[start:end]
    print(f"\n=== Common period: {start:%Y-%m-%d} to {end:%Y-%m-%d} "
          f"({len(both)} days with all three; {len(full)} days in span) ===")
    if len(both) < 365:
        print("Note: shorter than a full year, so the mean is weighted by season.")
    res = pd.DataFrame({"mean": both.mean(), "min": both.min(),
                        "max": both.max(), "std": both.std()})
    with pd.option_context("display.float_format", "{:.3f}".format):
        print(res)
    return res


avg = common_period_average(out)
avg.to_csv("common_period_average.csv")
print("Saved common_period_average.csv")
