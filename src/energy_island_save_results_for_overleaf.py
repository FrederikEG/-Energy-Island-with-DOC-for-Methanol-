# -*- coding: utf-8 -*-
"""
Created on Fri Mar 27 15:10:58 2026

@author: FEGU

Collects KPIs from the solved PyPSA networks and writes them to Datax files
(data.tex / data_NU.tex) for Overleaf.

Importing this module (e.g. `from energy_island_save_results_for_overleaf
import df_to_datax`) only defines functions; nothing is loaded or written.
The networks are read only when the file is run directly, or when
`main()` / `collect_all_kpis()` is called explicitly.
"""

import warnings
from pathlib import Path

import pandas as pd
import pypsa

from energy_island_functions import *  # provides tech_DOC, cc, ...


# ---------------------------------------------------------------------------
#   Constants
# ---------------------------------------------------------------------------

CONFIGS = ['DNK', 'Perfect', 'DNK_no_mpl', 'DNK_weather_year', 'DNK_no_ramp_lim']

CEPCI_2012 = 584.6
CEPCI_2013 = 567.3
CEPCI_2020 = 596.2

lhv_MeOH = 5.54  # MWh/tonne ref: https://platformduurzamebiobrandstoffen.nl/wp-content/uploads/2017/09/2017_F3_Methanol-as-a-renewable-fuel.pdf
lhv_H2 = 33.3    # MWh/tonne ref: https://nap.nationalacademies.org/read/10922/chapter/21


def get_file_paths(base_dir=None):
    """Paths to the solved networks, one per configuration."""
    base_dir = Path.cwd() if base_dir is None else Path(base_dir)
    sens = base_dir / "outputs" / "sensitivity_analysis"
    return {
        "DNK": sens / "DNK_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc",
        "Perfect": sens / "Perfect_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc",
        "DNK_no_mpl": sens / "DNK_no_mpl_mpl_0_r_02_r_2_sens_E_DOC_EC_1.nc",
        "DNK_weather_year": sens / "DNK_weather_year_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc",
        "DNK_no_ramp_lim": sens / "DNK_no_ramp_lim_mpl_50_r_0_r_0_sens_E_DOC_EC_1.nc",
    }


# ---------------------------------------------------------------------------
#   Cost data
# ---------------------------------------------------------------------------

def prepare_cost_simple(year=2030):
    url = f"https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_{year}.csv"
    costs = pd.read_csv(url, index_col=[0, 1])

    # Add custom costs
    cost_custom = cc.CO2_liquefaction_cost(year)
    costs = pd.concat([costs, cost_custom])

    costs.loc[costs.unit.str.contains("/kW"), "value"] *= 1e3
    costs.unit = costs.unit.str.replace("/kW", "/MW")
    return costs


# ---------------------------------------------------------------------------
#   KPI helpers
# ---------------------------------------------------------------------------

def technology_kpi_df(data, value_column=None, unit="", name_prefix=""):
    """
    Convert technology-indexed data (DataFrame, Series, or dict)
    into a KPI DataFrame with columns: name, value, unit.
    """

    def _from_series(series):
        return pd.DataFrame({
            "name": name_prefix + series.index.astype(str),
            "value": series.values,
            "unit": unit,
        })

    if isinstance(data, dict):
        return _from_series(pd.Series(data))

    if isinstance(data, pd.Series):
        return _from_series(data)

    if isinstance(data, pd.DataFrame):
        if value_column is None:
            raise ValueError("value_column must be provided when data is a DataFrame.")
        if value_column not in data.columns:
            raise KeyError(
                f"value_column must be one of {list(data.columns)}, got {value_column!r}"
            )
        return _from_series(data[value_column])

    raise TypeError("data must be a pandas DataFrame, Series, or dict.")


def build_doc_kpis(USD_to_EUR=0.91):
    """DOC energy and cost KPIs (independent of the networks)."""
    DOC, DOC_E, DOC_cost = tech_DOC(USD_to_EUR=USD_to_EUR)

    DOC_E_df = technology_kpi_df(data=DOC_E, unit='MWh$_e$/tCO$_2$')
    DOC_E_df.loc[DOC_E_df["name"].isin(["E_EC_acid", "E_pump_MPED"]), "unit"] = "MWh$_e$/m$^{3}$"

    DOC_cost_df = technology_kpi_df(data=DOC_cost, unit='€/tCO$_2$/h')
    DOC_cost_df.loc[DOC_cost_df["name"].isin(["cost_pump_ED", "cost_ED"]), "unit"] = "€/m$^{3}$/h"

    return DOC_cost_df, DOC_E_df


def network_kpi_rows(n, country, costs):
    """All KPI rows for one solved network."""
    L = n.links
    S = n.stores
    c = lambda tech, par: costs.at[(tech, par), "value"]

    total_cost = (n.statistics.capex(aggregate_groups='sum').sum()
                  + n.statistics.opex(aggregate_groups='sum').sum())
    meoh_demand = n.loads_t.p_set['MeOH_demand'].sum()

    return [
        {"name": f"{country}_p_nom_MeOH_tCO2_h_input", "value": L.p_nom_opt['MeOH_plant'] * (-L.efficiency3['MeOH_plant']), "unit": "tCO$_2$/h"},
        {"name": f"{country}_p_nom_MeOH_MW_e_input", "value": L.p_nom_opt['MeOH_plant'] * (-L.efficiency2['MeOH_plant']), "unit": "MWh$_e$"},
        {"name": f"{country}_p_nom_MeOH_MW_H2_input", "value": L.p_nom_opt['MeOH_plant'], "unit": "MW$_{H2}$"},
        {"name": f"{country}_p_nom_MeOH_MW_MeOH_output", "value": L.p_nom_opt['MeOH_plant'] * L.efficiency['MeOH_plant'], "unit": "MW$_{MeOH}$"},

        {"name": f"{country}_p_nom_electrolysis_MW_e_input", "value": L.p_nom_opt['H2_electrolysis'], "unit": "MW$_e$"},
        {"name": f"{country}_p_nom_electrolysis_MW_H2_output", "value": L.p_nom_opt['H2_electrolysis'] * L.efficiency['H2_electrolysis'], "unit": "MW$_{H2}$"},

        {"name": f"{country}_p_nom_DOC_EC_MW_e_input", "value": L.p_nom_opt['DOC_EC'], "unit": "MW$_{e}$"},
        {"name": f"{country}_p_nom_DOC_EC_m3_acid_h_output", "value": L.p_nom_opt['DOC_EC'] * L.efficiency['DOC_EC'], "unit": "m$^3_{acid}$/h"},
        {"name": f"{country}_p_nom_DOC_vacuum_MW_e_input", "value": L.p_nom_opt['DOC_vacuum'] * (-L.efficiency3['DOC_vacuum']), "unit": "MW$_{e}$"},
        {"name": f"{country}_p_nom_DOC_vacuum_acid_base_m3_h_input", "value": L.p_nom_opt['DOC_vacuum'] * (-L.efficiency2['DOC_vacuum']), "unit": "m$^3_{acid}$/h"},
        {"name": f"{country}_p_nom_DOC_vacuum_tCO2_h_input", "value": L.p_nom_opt['DOC_vacuum'], "unit": "tCO$_2$/h"},

        {"name": f"{country}_p_nom_CO2_liquefaction_tCO2_h_input", "value": L.p_nom_opt['CO2_liquefaction'], "unit": "tCO$_2$/h"},
        {"name": f"{country}_p_nom_CO2_liquefaction_MW_e_input", "value": L.p_nom_opt['CO2_liquefaction'] * (-L.efficiency2['CO2_liquefaction']), "unit": "MW$_e$"},

        {"name": f"{country}_e_nom_Acid_base_m3", "value": S.e_nom_opt['Acid_Base_store'], "unit": "m$^3$"},
        {"name": f"{country}_e_nom_CO2_stored_tCO2", "value": S.e_nom_opt['CO2_stored'], "unit": "tCO$_2$"},
        {"name": f"{country}_e_nom_H2_tank_MWh", "value": S.e_nom_opt['H2_tank'], "unit": "MWh$_{H2}$"},
        {"name": f"{country}_e_nom_MeOH_store_MWh", "value": S.e_nom_opt['MeOH_store'], "unit": "MWh$_{MeOH}$"},
        {"name": f"{country}_e_nom_battery_MWh", "value": S.e_nom_opt['battery'], "unit": "MWh$_{e}$"},

        {"name": f"{country}_MeOH_cost_EUR_kg", "value": (total_cost / (meoh_demand / lhv_MeOH)) / 1000, "unit": "€/kg"},
        {"name": f"{country}_MeOH_cost_EUR_MWh", "value": total_cost / meoh_demand, "unit": "€/MWh"},

        {"name": f"{country}_inv_cost_offshore_wind", "value": c("offwind", "investment"), "unit": "€/MW$_e$"},
        {"name": f"{country}_inv_cost_liquefaction", "value": c("Liquefaction biogas plant retrofit", "investment"), "unit": "€/tCO$_2$/h"},
        {"name": f"{country}_inv_cost_CO2_tank", "value": c("CO2 storage tank", "investment") * (CEPCI_2020 / CEPCI_2013), "unit": "€/tCO$_2$"},
        {"name": f"{country}_inv_cost_AEC_electrolysis", "value": c("electrolysis", "investment"), "unit": "€/MW$_e$"},
        {"name": f"{country}_inv_cost_H2_tank", "value": c("hydrogen storage tank type 1", "investment"), "unit": "€/MWh$_{H2}$"},
        {"name": f"{country}_inv_cost_H2_compressor", "value": c("hydrogen storage compressor", "investment"), "unit": "€/MW$_{H2}$"},
        {"name": f"{country}_inv_cost_methanolisation", "value": c("methanolisation", "investment"), "unit": "€/MW$_{H2}$"},
        # NOTE: same key as the line above in the original script -> the later one wins in LaTeX
        {"name": f"{country}_inv_cost_methanolisation", "value": c("methanolisation", "investment"), "unit": "€/MW$_{MeOH}$"},
        {"name": f"{country}_inv_cost_methanol_tank", "value": c("General liquid hydrocarbon storage (product)", "investment") * (CEPCI_2020 / CEPCI_2012), "unit": "€/m$^3_{MeOH}$"},
        {"name": f"{country}_inv_cost_batteries", "value": c("battery storage", "investment"), "unit": "€/MWh$_{e}$"},
        {"name": f"{country}_inv_cost_charger_discharger", "value": c("battery inverter", "investment"), "unit": "€/MW$_{e}$"},

        {"name": f"{country}_FOM_offshore_wind", "value": c("offwind", "FOM"), "unit": "\\%/year"},
        {"name": f"{country}_FOM_AEC_electrolysis", "value": c("electrolysis", "FOM"), "unit": "\\%/year"},
        {"name": f"{country}_FOM_H2_tank", "value": c("hydrogen storage tank type 1", "FOM"), "unit": "\\%/year"},
        {"name": f"{country}_FOM_H2_compressor", "value": c("hydrogen storage compressor", "FOM"), "unit": "\\%/year"},
        {"name": f"{country}_FOM_methanolisation", "value": c("methanolisation", "FOM"), "unit": "\\%/year"},
        {"name": f"{country}_FOM_methanol_tank", "value": c("General liquid hydrocarbon storage (product)", "FOM"), "unit": "\\%/year"},
        {"name": f"{country}_FOM_charger_discharger", "value": c("battery inverter", "FOM"), "unit": "\\%/year"},
        {"name": f"{country}_FOM_CO2_liquefaction", "value": c("Liquefaction biogas plant retrofit", "FOM"), "unit": "\\%/year"},
        {"name": f"{country}_FOM_CO2_tank", "value": c("CO2 storage tank", "FOM"), "unit": "\\%/year"},

        {"name": f"{country}_Life_offshore_wind", "value": c("offwind", "lifetime"), "unit": "years"},
        {"name": f"{country}_Life_AEC_electrolysis", "value": c("electrolysis", "lifetime"), "unit": "years"},
        {"name": f"{country}_Life_H2_tank", "value": c("hydrogen storage tank type 1", "lifetime"), "unit": "years"},
        {"name": f"{country}_Life_H2_compressor", "value": c("hydrogen storage compressor", "lifetime"), "unit": "years"},
        {"name": f"{country}_Life_methanolisation", "value": c("methanolisation", "lifetime"), "unit": "years"},
        {"name": f"{country}_Life_methanol_tank", "value": c("General liquid hydrocarbon storage (product)", "lifetime"), "unit": "years"},
        {"name": f"{country}_Life_batteries", "value": c("battery storage", "lifetime"), "unit": "years"},
        {"name": f"{country}_Life_charger_discharger", "value": c("battery inverter", "lifetime"), "unit": "years"},
        {"name": f"{country}_Life_CO2_tank", "value": c("CO2 storage tank", "lifetime"), "unit": "years"},

        {"name": f"{country}_VOM_offshore_wind", "value": c("offwind", "VOM"), "unit": "€/MWH$_e$"},
        {"name": f"{country}_VOM_AEC_electrolysis", "value": L.marginal_cost['H2_electrolysis'], "unit": "€/MWH$_e$"},

        {"name": f"{country}_efficiency_electrolysis", "value": L.efficiency['H2_electrolysis'], "unit": "MWh$_{H2}$/MWh$_e$"},
        {"name": f"{country}_MWh_e_per_MWh_H2_compressor", "value": c("hydrogen storage compressor", "compression-electricity-input"), "unit": "MWh$_e$/MWh$_{H2}$"},
        {"name": f"{country}_e_input_methanolisation", "value": c("methanolisation", "electricity-input"), "unit": "MWh$_e$/MWh$_{MeOH}$"},
        {"name": f"{country}_CO2_input_methanolisation", "value": c("methanolisation", "carbondioxide-input"), "unit": "tCO$_2$/MWh$_{MeOH}$"},
        {"name": f"{country}_H2_input_methanolisation", "value": c("methanolisation", "hydrogen-input"), "unit": "MWh$_{H2}$/MWh$_{MeOH}$"},
        {"name": f"{country}_roundtrip_charger_discharger", "value": c("battery inverter", "efficiency") ** 2, "unit": ""},
        {"name": f"{country}_e_input_CO2liquefaction", "value": c("Liquefaction biogas plant retrofit", "electricity-input"), "unit": "MWh$_{e}$/tCO$_2$"},
    ]


def collect_all_kpis(configs=CONFIGS, file_paths=None, costs=None, skip_missing=True):
    """
    Load each network one at a time and collect its KPIs.
    Missing files are skipped with a warning (or raise if skip_missing=False).
    """
    file_paths = get_file_paths() if file_paths is None else file_paths
    costs = prepare_cost_simple() if costs is None else costs

    all_rows = []
    for country in configs:
        file_path = Path(file_paths[country])
        if not file_path.exists():
            msg = f"Network for '{country}' not found, skipping: {file_path}"
            if skip_missing:
                warnings.warn(msg)
                continue
            raise FileNotFoundError(msg)

        n = pypsa.Network(file_path)
        all_rows.extend(network_kpi_rows(n, country, costs))
        del n  # free memory before loading the next network

    collected_df = pd.DataFrame(all_rows, columns=["name", "value", "unit"])

    DOC_cost_df, DOC_E_df = build_doc_kpis()
    return pd.concat([collected_df, DOC_cost_df, DOC_E_df], ignore_index=True)


# ---------------------------------------------------------------------------
#   Datax export
# ---------------------------------------------------------------------------

def df_to_datax(df: pd.DataFrame, filename="data.tex"):
    """
    Convert a DataFrame with columns [name, value, unit] into a Datax-compatible data file.
    Values and units are written EXACTLY as given (no formatting),
    except values whose name contains 'inv_cost', which have no decimals.
    """
    lines = [
        "% Auto-generated Datax variable file",
        "% Do not edit manually.",
        "",
    ]

    for _, row in df.iterrows():
        tag = row["name"]
        raw_value = row["value"]
        unit = row.get("unit", "")

        if "inv_cost" in tag:
            value = f"{round(raw_value):,}"
        elif "Life" in tag:
            value = f"{int(round(raw_value)):,}"
        elif "FOM" in tag:
            value = f"{round(raw_value, 1):,.1f}"
        elif "percent" in tag or "pct" in tag:
            value = f"{round(raw_value, 1):,.1f}"
        elif "store_hr" in tag:
            value = f"{int(round(raw_value)):,}"
        elif "e_nom" in tag:
            value = f"{round(raw_value):,}"
        else:
            value = f"{raw_value:,.2f}"

        if unit and not pd.isna(unit):
            full = f"{value} {unit}"
        else:
            full = value

        lines.append(f"\\pgfkeyssetvalue{{/datax/{tag}}}{{{full}}}")

    Path(filename).write_text("\n".join(lines), encoding="utf-8")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
#   Script entry point
# ---------------------------------------------------------------------------

def main(configs=CONFIGS, base_dir=None, skip_missing=True):
    collected_df = collect_all_kpis(
        configs=configs,
        file_paths=get_file_paths(base_dir),
        skip_missing=skip_missing,
    )

    collected_df_NU = (
        collected_df
        .drop(columns=["unit"])
        .assign(name=lambda d: d["name"] + "_NU")
    )

    df_to_datax(collected_df)
    df_to_datax(collected_df_NU, filename="data_NU.tex")
    return collected_df


if __name__ == "__main__":
    main()
