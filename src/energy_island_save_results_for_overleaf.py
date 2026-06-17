# -*- coding: utf-8 -*-
"""
Created on Fri Mar 27 15:10:58 2026

@author: FEGU
"""


import pypsa
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import math
import os
import re
import seaborn as sns
from datetime import timedelta
from matplotlib.ticker import MaxNLocator
import matplotlib.dates as mdates  # <- import this
from matplotlib.patches import Patch
import re
import numpy as np
import matplotlib.pyplot as plt
import warnings
import matplotlib.ticker as mtick


#from netCDF4 import Dataset
from energy_island_functions import *
#from energy_island_functions_03_26 import duration_curve_plot_comp

import energy_island_parameters as p # Allows easy import of data and parameters
import pypsatopo # Topolygy representation of the PyPSA network 


configs = ['DNK', 'Perfect', 'DNK_no_mpl', 'DNK_weather_year', 'DNK_no_ramp_lim']


'''   ---   File to load from   ---   '''
base_dir = Path.cwd()


file_paths = {
    "DNK": base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc",
    "Perfect": base_dir / "outputs" / "sensitivity_analysis" / "Perfect_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc",
    "DNK_no_mpl": base_dir / "outputs" / "sensitivity_analysis" / "DNK_no_mpl_mpl_0_r_02_r_2_sens_E_DOC_EC_1.nc",
    "DNK_weather_year": base_dir / "outputs" / "sensitivity_analysis" / "DNK_weather_year_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc",
    "DNK_no_ramp_lim": base_dir / "outputs" / "sensitivity_analysis" / "DNK_no_ramp_lim_mpl_50_r_0_r_0_sens_E_DOC_EC_1.nc"
    }




''' Input and output calculations in best unit '''
#inputs
CEPCI_2012=584.6
CEPCI_2013=567.3
CEPCI_2020=596.2

def prepare_cost_simple(): 
    year = 2030
    url = f"https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_{year}.csv"
    costs = pd.read_csv(url)
    costs = pd.read_csv(url, index_col=[0, 1])


    
    # Add costom costs
    cost_custom =cc.CO2_liquefaction_cost(year)
    costs = pd.concat([costs,cost_custom])
   
    
    costs.loc[costs.unit.str.contains("/kW"), "value"] *= 1e3
    costs.unit = costs.unit.str.replace("/kW", "/MW")
    #costs = costs.set_index(["technology", "parameter"])
    
    return costs

costs = prepare_cost_simple()


lhv_MeOH = 5.54     # MWh/tonne ref: https://platformduurzamebiobrandstoffen.nl/wp-content/uploads/2017/09/2017_F3_Methanol-as-a-renewable-fuel.pdf 
lhv_H2 = 33.3 # MWh/tonne ref: https://nap.nationalacademies.org/read/10922/chapter/21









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

    # dict
    if isinstance(data, dict):
        return _from_series(pd.Series(data))

    # Series
    if isinstance(data, pd.Series):
        return _from_series(data)

    # DataFrame
    if isinstance(data, pd.DataFrame):
        if value_column is None:
            raise ValueError(
                "value_column must be provided when data is a DataFrame."
            )
        if value_column not in data.columns:
            raise KeyError(
                f"value_column must be one of {list(data.columns)}, "
                f"got {value_column!r}"
            )

        return _from_series(data[value_column])

    raise TypeError(
        "data must be a pandas DataFrame, Series, or dict."
    )







all_rows = []   # <-- empty list to collect all rows

for country in configs:
    file_path = file_paths[country]     
    n = pypsa.Network(file_path)


    all_rows.extend([
        {"name": f"{country}_p_nom_MeOH_tCO2_h_input", "value":n.links.p_nom_opt['MeOH_plant']*(-n.links.efficiency3['MeOH_plant']), "unit": "tCO$_2$/h"},
        {"name": f"{country}_p_nom_MeOH_MW_e_input", "value":n.links.p_nom_opt['MeOH_plant']*(-n.links.efficiency2['MeOH_plant']), "unit": "MWh$_e$"},
        {"name": f"{country}_p_nom_MeOH_MW_H2_input", "value":n.links.p_nom_opt['MeOH_plant'], "unit": "MW$_{H2}$"},
        {"name": f"{country}_p_nom_MeOH_MW_MeOH_output", "value":n.links.p_nom_opt['MeOH_plant']*(n.links.efficiency['MeOH_plant']), "unit": "MW$_{MeOH}$"},
        
        
        
        {"name": f"{country}_p_nom_electrolysis_MW_e_input", "value":n.links.p_nom_opt['H2_electrolysis'], "unit": "MW$_e$"},
        {"name": f"{country}_p_nom_electrolysis_MW_H2_output", "value":n.links.p_nom_opt['H2_electrolysis']*n.links.efficiency['H2_electrolysis'], "unit": "MW$_{H2}$"},
        
        
        {"name": f"{country}_p_nom_DOC_EC_MW_e_input", "value":n.links.p_nom_opt['DOC_EC'], "unit": "MW$_{e}$"},
        {"name": f"{country}_p_nom_DOC_EC_m3_acid_h_output", "value":n.links.p_nom_opt['DOC_EC']*n.links.efficiency['DOC_EC'], "unit": "m$^3_{acid}$/h"},
        {"name": f"{country}_p_nom_DOC_vacuum_MW_e_input", "value":n.links.p_nom_opt['DOC_vacuum']*(-n.links.efficiency3['DOC_vacuum']), "unit": "MW$_{e}$"},
        {"name": f"{country}_p_nom_DOC_vacuum_acid_base_m3_h_input", "value": n.links.p_nom_opt['DOC_vacuum']*(-n.links.efficiency2['DOC_vacuum']), "unit": "m$^3_{acid}$/h"},
        {"name": f"{country}_p_nom_DOC_vacuum_tCO2_h_input", "value": n.links.p_nom_opt['DOC_vacuum'], "unit": "tCO$_2$/h"},
        
        {"name": f"{country}_p_nom_CO2_liquefaction_tCO2_h_input", "value":n.links.p_nom_opt['CO2_liquefaction'], "unit": "tCO$_2$/h"},
        {"name": f"{country}_p_nom_CO2_liquefaction_MW_e_input", "value":n.links.p_nom_opt['CO2_liquefaction']*(-n.links.efficiency2['CO2_liquefaction']), "unit": "MW$_e$"},
        
        
        
        {"name": f"{country}_e_nom_Acid_base_m3", "value":n.stores.e_nom_opt['Acid_Base_store'], "unit": "m$^3$"},
        {"name": f"{country}_e_nom_CO2_stored_tCO2", "value":n.stores.e_nom_opt['CO2_stored'], "unit": "tCO$_2$"},
        {"name": f"{country}_e_nom_H2_tank_MWh", "value":n.stores.e_nom_opt['H2_tank'], "unit": "MWh$_{H2}$"},
        {"name": f"{country}_e_nom_MeOH_store_MWh", "value":n.stores.e_nom_opt['MeOH_store'], "unit": "MWh$_{MeOH}$"},
        {"name": f"{country}_e_nom_battery_MWh", "value":n.stores.e_nom_opt['battery'], "unit": "MWh$_{e}$"},
        
        
        
        
        
        
        
        
        
        
        
        {"name": f"{country}_MeOH_cost_EUR_kg", "value":((n.statistics.capex(aggregate_groups='sum').sum()+n.statistics.opex(aggregate_groups='sum').sum())/(n.loads_t.p_set['MeOH_demand'].sum()/lhv_MeOH))/1000, "unit": "€/kg"},
        {"name": f"{country}_MeOH_cost_EUR_MWh", "value":(n.statistics.capex(aggregate_groups='sum').sum()+n.statistics.opex(aggregate_groups='sum').sum())/n.loads_t.p_set['MeOH_demand'].sum(), "unit": "€/MWh"},
        
    
    
    
    
    
    
    
    
    
    
    
        {"name": f"{country}_inv_cost_offshore_wind", "value":costs.at[("offwind","investment"), "value"] , "unit": "€/MW$_e$"},
        {"name": f"{country}_inv_cost_liquefaction", "value":costs.at[("Liquefaction biogas plant retrofit","investment"), "value"] , "unit": "€/tCO$_2$/h"},
        {"name": f"{country}_inv_cost_CO2_tank", "value":costs.at[("CO2 storage tank","investment"), "value"]*(CEPCI_2020/CEPCI_2013) , "unit": "€/tCO$_2$"},
        {"name": f"{country}_inv_cost_AEC_electrolysis", "value":costs.at[("electrolysis","investment"), "value"] , "unit": "€/MW$_e$"},
        {"name": f"{country}_inv_cost_H2_tank", "value":costs.at[("hydrogen storage tank type 1","investment"), "value"] , "unit": "€/MWh$_{H2}$"},
        {"name": f"{country}_inv_cost_H2_compressor", "value":costs.at[("hydrogen storage compressor","investment"), "value"] , "unit": "€/MW$_{H2}$"},
        {"name": f"{country}_inv_cost_methanolisation", "value":costs.at[("methanolisation", "investment"), "value"] , "unit": "€/MW$_{H2}$"},
        {"name": f"{country}_inv_cost_methanolisation", "value":costs.at[("methanolisation", "investment"), "value"] , "unit": "€/MW$_{MeOH}$"},
        {"name": f"{country}_inv_cost_methanol_tank", "value":costs.at[("General liquid hydrocarbon storage (product)", "investment"), "value"]*(CEPCI_2020/CEPCI_2012) , "unit": "€/m$^3_{MeOH}$"},
        {"name": f"{country}_inv_cost_batteries", "value":costs.at[("battery storage", "investment"), "value"] , "unit": "€/MWh$_{e}$"},
        {"name": f"{country}_inv_cost_charger_discharger", "value":costs.at[("battery inverter", "investment"), "value"] , "unit": "€/MW$_{e}$"},
        
        
        {"name": f"{country}_FOM_offshore_wind", "value":costs.at[("offwind","FOM"), "value"] , "unit": "\%/year"},
        {"name": f"{country}_FOM_AEC_electrolysis", "value":costs.at[("electrolysis","FOM"), "value"] , "unit": "\%/year"},
        {"name": f"{country}_FOM_H2_tank", "value":costs.at[("hydrogen storage tank type 1","FOM"), "value"] , "unit": "\%/year"},
        {"name": f"{country}_FOM_H2_compressor", "value":costs.at[("hydrogen storage compressor","FOM"), "value"] , "unit": "\%/year"},
        {"name": f"{country}_FOM_methanolisation", "value":costs.at[("methanolisation", "FOM"), "value"] , "unit": "\%/year"},
        {"name": f"{country}_FOM_methanol_tank", "value":costs.at[("General liquid hydrocarbon storage (product)", "FOM"), "value"] , "unit": "\%/year"},
        {"name": f"{country}_FOM_charger_discharger", "value":costs.at[("battery inverter", "FOM"), "value"] , "unit": "\%/year"},
        
        {"name": f"{country}_Life_offshore_wind", "value":costs.at[("offwind","lifetime"), "value"] , "unit": "years"},
        {"name": f"{country}_Life_AEC_electrolysis", "value":costs.at[("electrolysis","lifetime"), "value"] , "unit": "years"},
        {"name": f"{country}_Life_H2_tank", "value":costs.at[("hydrogen storage tank type 1","lifetime"), "value"] , "unit": "years"},
        {"name": f"{country}_Life_H2_compressor", "value":costs.at[("hydrogen storage compressor","lifetime"), "value"] , "unit": "years"},
        {"name": f"{country}_Life_methanolisation", "value":costs.at[("methanolisation", "lifetime"), "value"] , "unit": "years"},
        {"name": f"{country}_Life_methanol_tank", "value":costs.at[("General liquid hydrocarbon storage (product)", "lifetime"), "value"] , "unit": "years"},
        {"name": f"{country}_Life_batteries", "value":costs.at[("battery storage", "lifetime"), "value"] , "unit": "years"},
        {"name": f"{country}_Life_charger_discharger", "value":costs.at[("battery inverter", "lifetime"), "value"] , "unit": "years"},
        
        
        {"name": f"{country}_VOM_offshore_wind", "value":costs.at[("offwind","VOM"), "value"] , "unit": "€/MWH$_e$"},
        {"name": f"{country}_VOM_AEC_electrolysis", "value":n.links.marginal_cost['H2_electrolysis'], "unit": "€/MWH$_e$"},
        
        
        {"name": f"{country}_efficiency_electrolysis", "value":n.links.efficiency['H2_electrolysis']  , "unit": "MWh$_{H2}$/MWh$_e$"},
        {"name": f"{country}_MWh_e_per_MWh_H2_compressor", "value":costs.at[("hydrogen storage compressor","compression-electricity-input"), "value"] , "unit": "MWh$_e$/MWh$_{H2}$"},
        {"name": f"{country}_e_input_methanolisation", "value":costs.at[("methanolisation", "electricity-input"), "value"] , "unit": "MWh$_e$/MWh$_{MeOH}$"},
        {"name": f"{country}_CO2_input_methanolisation", "value":costs.at[("methanolisation", "carbondioxide-input"), "value"] , "unit": "tCO$_2$/MWh$_{MeOH}$"},
        {"name": f"{country}_H2_input_methanolisation", "value":costs.at[("methanolisation", "hydrogen-input"), "value"] , "unit": "MWh$_{H2}$/MWh$_{MeOH}$"},
        {"name": f"{country}_roundtrip_charger_discharger", "value":costs.at[("battery inverter", "efficiency"), "value"]*costs.at[("battery inverter", "efficiency"), "value"] , "unit": ""},
        
        

        
        
       
        
    ])




collected_df = pd.DataFrame(all_rows)


collected_df_NU = (
    collected_df
    .drop(columns=["unit"])
    .assign(name=lambda d: d["name"] + "_NU")
)


#import pandas as pd
#from pathlib import Path






def df_to_datax(df: pd.DataFrame, filename="data.tex"):
    """
    Convert a DataFrame with columns [name, value, unit] into a Datax-compatible data file.
    Values and units are written EXACTLY as given (no formatting),
    except values whose name contains 'inv_cost', which have no decimals.
    """

    lines = [
        "% Auto-generated Datax variable file",
        "% Do not edit manually.",
        ""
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


        # Build LaTeX value
        if unit and not pd.isna(unit):
            full = f"{value} {unit}"
        else:
            full = value

        line = f"\\pgfkeyssetvalue{{/datax/{tag}}}{{{full}}}"
        lines.append(line)

    Path(filename).write_text("\n".join(lines), encoding="utf-8")
    return "\n".join(lines)



df_to_datax(collected_df)



df_to_datax(collected_df_NU, filename = "data_NU.tex")
