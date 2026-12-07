# -*- coding: utf-8 -*-
"""
Created on Wed Mar 11 09:22:12 2026

@author: FEGU
"""



# -*- coding: utf-8 -*-
"""
Created on Wed Jun 18 09:19:11 2025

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

from energy_island_save_results_for_overleaf import df_to_datax

import energy_island_parameters as p # Allows easy import of data and parameters
import pypsatopo # Topolygy representation of the PyPSA network 





# Set base font sizes
plt.rcParams.update({
    'font.size': 22,           # base font size for text
    'axes.titlesize': 32,      # axis titles
    'axes.labelsize': 24,      # x/y labels
    'xtick.labelsize': 24,     # x tick labels
    'ytick.labelsize': 24,     # y tick labels
    'legend.fontsize': 22,     # legend text
    'figure.titlesize': 30     # figure title
})

linewidth_set = 4

fsize = (12, 8)



'''   ---   File to load from   ---   '''
base_dir = Path.cwd()

#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_colocation_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc"
file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc"

#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_together_mpl_50_r_02_r_2_sens_cost_DOC_vacuum_0.2.nc"



#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_no_mpl_mpl_0_r_02_r_2_sens_E_DOC_EC_1.nc"
#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_capacity_CO2_stored_1.nc"

#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_capacity_battery_0.8.nc"

#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_cost_DOC_vacuum_1.2.nc"

#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_cost_DOC_vacuum_0.8.nc"

#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_together_mpl_50_r_02_r_2_sens_cost_DOC_vacuum_0.2.nc"

#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_capacity_battery_0.8.nc"




operation_loop_plots = False # Loop through the operation
sankey = False
browser_operation=False


#Of the plant is only driven by curtailed electricity
#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "curtailment_mpl_50_r_50_sens_E_methanolisation_1.nc"


#Loads a network solved for CF_wind=1 at all times. USed to compare the influence of the energy coming form renewable sources.
file_path_perfect = base_dir / "outputs" / "sensitivity_analysis" / "Perfect_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc"


file_path_perfect_draft = base_dir / "outputs" / "sensitivity_analysis" / "Perfect_draft_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc"

print(file_path_perfect.resolve())


'''   ---   File path to save plots   ---   '''

#scenario = "DNK_mpl_50_r_02_r_2_sens_E_DOC_EC_1"

scenario = file_path_base.stem

file_path_plot = base_dir / "outputs" / scenario / "plots" 
os.makedirs(file_path_plot, exist_ok=True)
dpi_custom=300

# Define the two weeks you want to plot (start of the week)
week_starts = [
    pd.Timestamp("2019-07-29 00:00:00"),  # Week 1
    pd.Timestamp("2019-07-01 00:00:00")   # Week 2
]

no_title = True



'''   ---   Load the type of sensitivity and values for the specific simulation   ---   '''
load_sensitivity_analysis = False    # Load and plot sensitivity analysis

#The following extracts what sensitivity analysis that has be run based on the file name

# Extract the filename from the path
filename = os.path.basename(file_path_base)



'''   ---   Network   ---   '''
#Import network from file path
n = pypsa.Network(file_path_base)

n_perfect = pypsa.Network(file_path_perfect)

n_perfect_draft = pypsa.Network(file_path_perfect_draft) 


#Process the optimized results to right format
results = post_proc(n)
results_perfect = post_proc(n_perfect)




""" ---   Other stuff   ---   """



'''   ---   Energy cost of CO2 abatement   ---   '''
# This only look at the CO2 which is used in the production of MeOH and therefore also released when the MeOH is burned. 
# However, it could be CO2 neutral and therfore, this amount of CO2 is abated compared to fossil MeOH if only the releas from combustion is considered 
energy_cost_CO2_abatement = n.generators_t.p['offshorewind'].sum() / results['prod_CO2_tCO2'] # MWh/tCO2


CO2_combustion = results['prod_CO2_tCO2']/results['prod_MeOH_tMeOH']


'''   ---   Curtailment wind   ---   '''   
n.statistics.curtailment()
n.statistics.capacity_factor()
#Curtailment
#curtailment_t = ((p.CF_wind*n.generators.p_nom_opt['offshorewind']) - n.generators_t.p['offshorewind'])
curtailment_t = ((n.generators_t.p_max_pu['offshorewind']*n.generators.p_nom_opt['offshorewind']) - n.generators_t.p['offshorewind'])
curtailment_t.clip(lower=0, inplace=True)
curtailment = curtailment_t.sum()

n.generators.p_nom_opt['offshorewind']



'''   ---   Stores and their sizes   ---   '''

stores = n.stores.drop(['CO2_atmosphere', 'heat_store_waste']) 



links_prod = -n.links_t.p1.sum()


store_hours = {
    'H2_tank'}


'''   ---   How are the batteries used with high wind?   ---   '''

#Identifies when the battery is operating when the wind is high



# Energy consumption and curtailment plot
consumtion_fraction = {
'con_MeOH' : results['p_MeOH_MW_e']/results['maximum_energy_consumption'],
'con_DOC_EC' : n.links_t.p0['DOC_EC']/results['maximum_energy_consumption'],
'con_DOC_vacuum': results['p_DOC_vacuum_CO2_MW_e']/results['maximum_energy_consumption'],
'con_H2_compressor': results['p_H2_compressor_MW_e']/results['maximum_energy_consumption'],
'con_H2_electrolysis': n.links_t.p0['H2_electrolysis']/results['maximum_energy_consumption'],
'con_battery_charger': n.links_t.p0['battery_charger']/results['maximum_energy_consumption'],
}

# Operation of the generators - power curve like plot, but for the actual operation

CF_turbine = n.generators_t.p['offshorewind']/n.generators.p_nom_opt['offshorewind'] 
CF_power_all = results['maximum_energy_consumption']/n.generators.p_nom_opt['offshorewind'] # The wind that can power all links that consums electricity.




'''   ---   New plots that should be moved to the functions scripts when they work   ---   '''


#Installed capacity plots

p_nom_opt_output = {
    key: results[key]
    for key in results
    if key.startswith("p_nom")# or key.startswith("e_nom")
}


p_nom_opt_output_perfect = {
    key: results_perfect[key]
    for key in results_perfect
    if key.startswith("p_nom")# or key.startswith("e_nom")
}


#Installed electric capacity
p_nom_opt_output_e = {
    key: results[key]
    for key in results
    if key.startswith("p_nom") and key.endswith("MW_e")
}


p_nom_opt_output_perfect_e = {
    key: results_perfect[key]
    for key in results_perfect
    if key.startswith("p_nom") and key.endswith("MW_e")
}




'''   ---   Optimal installed capacity   ---   '''


""" IMPORTANT """
# Creating a dictionary
installed_dict = {
  "H2 Electrolysis" : {
      'Value': results["p_nom_H2_electrolysis_MW_e"],
      'Value_perfect' : results_perfect["p_nom_H2_electrolysis_MW_e"], 
      'color': n.carriers.color['H2_electrolysis']},
  "Methanolisation" : {
      'Value': results["p_nom_MeOH_MW_e"],
      'Value_perfect': results_perfect["p_nom_MeOH_MW_e"],
      'color': n.carriers.color['methanolisation']},
  "DOC Vacuum" : {
      'Value': results["p_nom_DOC_vacuum_MW_e"],
      'Value_perfect': results_perfect["p_nom_DOC_vacuum_MW_e"],
      'color': n.carriers.color['DOC_vacuum']},
  "DOC EC" : {
      'Value': results["p_nom_DOC_EC_MW_e"],
      'Value_perfect': results_perfect["p_nom_DOC_EC_MW_e"],
      'color': n.carriers.color['DOC_EC']},
  "H2 Compressor" : {
      'Value': results["p_nom_H2_compressor_MW_e"],
      'Value_perfect': results_perfect["p_nom_H2_compressor_MW_e"],
      'color': n.carriers.color['H2_compressor']},
  "Battery Charger" : {
      'Value': results["p_nom_battery_charger_MW_e"],
      'Value_perfect': results_perfect["p_nom_battery_charger_MW_e"],
      'color': n.carriers.color['battery_charger']},
  "CO2 Liquefaction" : {
      'Value': results["p_nom_CO2_liquefaction_MW_e"],
      'Value_perfect': results_perfect["p_nom_CO2_liquefaction_MW_e"],
      'color': n.carriers.color['CO2_liquefaction']},
  "Electricity supply\nOffshore Wind" : {
      'Value': results["p_nom_wind_MW_e"],
      'Value_perfect': results_perfect["p_nom_wind_MW_e"],
      'color': n.carriers.color['offshorewind']},
  #"Cost of Methanol" : {
   #   'Value': ratios["cost_MeOH"],
    #  'color': n.carriers.color['MeOH']},
}




def installed_capacity_df(installed_dict):
    df = pd.DataFrame.from_dict(installed_dict, orient="index")
    
    df["value"] = df["Value"]
    df["value_perfect"] = df["Value_perfect"].fillna(df["Value"])
    df["difference"] = df["value"] - df["value_perfect"]
    df["relative_increase_pct"] = (
        df["difference"] / df["value_perfect"] * 100
    )
    
    return df[[
        "value",
        "value_perfect",
        "difference",
        "relative_increase_pct",
        "color",
    ]]






def methanol_price_compare(show_plot=False, include_title=False):
    MeOH_fossil_price = load_MeOH_price()
    MeOH_fossil_Europe_2024_price = MeOH_fossil_price.iloc[:,2]['2024-01-01 00:00:00':'2024-12-01 00:00:00'].mean()*p.USD_to_EUR #€/tonne MeOH
    MeOH_fossil_w_100tax = MeOH_fossil_Europe_2024_price + (100*results['prod_CO2_tCO2'])/results['prod_MeOH_tMeOH'] # CO2 tax €/tonne CO2
    MeOH_fossil_w_200tax = MeOH_fossil_Europe_2024_price + (200*results['prod_CO2_tCO2'])/results['prod_MeOH_tMeOH'] # CO2 tax €/tonne CO2
    
    tax_comb_MeOH_w_100tax = (100*results['prod_CO2_tCO2'])/results['prod_MeOH_tMeOH'] # CO2 tax €/tonne CO2
    tax_comb_MeOH_w_200tax = (200*results['prod_CO2_tCO2'])/results['prod_MeOH_tMeOH'] # CO2 tax €/tonne CO2
    
    
    #Store the MeOH price in one dict
    MeOH_price = {
        'MeOH_cost_sim': results['cost_MeOH'],
        'MeOH_cost_sim_perfect': results_perfect['cost_MeOH'],
        'MeOH_fossil_w_200tax': MeOH_fossil_w_200tax,
        'MeOH_fossil_w_100tax': MeOH_fossil_w_100tax,
        'MeOH_fossil_Europe_2024_price': MeOH_fossil_Europe_2024_price,
        }
    
    CO2_tax_calulated = (results['cost_MeOH']-MeOH_fossil_Europe_2024_price)/(results['prod_CO2_tCO2']/results['prod_MeOH_tMeOH'])
    
    
    MeOH_price_gap_sim_fossil = MeOH_price['MeOH_cost_sim']-MeOH_price['MeOH_fossil_Europe_2024_price'] #€/tonne MeOH
    CO2_price_sim_fossil = (MeOH_price['MeOH_cost_sim']-MeOH_price['MeOH_fossil_Europe_2024_price']) * (results['prod_MeOH_tMeOH']/results['prod_CO2_tCO2'])
    CO2_price_perfect_fossil = (MeOH_price['MeOH_cost_sim_perfect']-MeOH_price['MeOH_fossil_Europe_2024_price']) * (results_perfect['prod_MeOH_tMeOH']/results_perfect['prod_CO2_tCO2'])

    MeOH_fossil_w_CO2_price_sim_fossil = MeOH_fossil_Europe_2024_price + (CO2_price_sim_fossil*results['prod_CO2_tCO2'])/results['prod_MeOH_tMeOH'] # CO2 tax €/tonne CO2  
    
    
    # Scalars
    base = MeOH_price['MeOH_fossil_Europe_2024_price']
    with_100 = MeOH_fossil_w_100tax
    with_200 = MeOH_fossil_w_200tax
    with_sim = MeOH_fossil_w_CO2_price_sim_fossil
    
   
    
    # Prepare list (label, value, color)
    scenarios = [
        ('Fossil Price (2024)', base, '#4E79A7'),
        ('+100 €/t CO₂', with_100, '#F28E2B'),
        ('+200 €/t CO₂', with_200, '#E15759'),
        ('CO₂ Price (Sim)', with_sim, '#76B7B2')
    ]
    
    
    # --- Values ---
    # Bar 1: simulation
    base1 = results_perfect['cost_MeOH']
    addition1 = results['cost_MeOH'] - base1
    
    # Bar 2: fossil + tax
    base2 = MeOH_fossil_Europe_2024_price
    tax1 = MeOH_fossil_w_100tax - base2
    tax2 = MeOH_fossil_w_200tax - MeOH_fossil_w_100tax
    
    # --- Bar positions ---
    x = np.arange(2)
    width = 0.6
    
    # --- Plot ---
    plt.figure(figsize=fsize)
    
    # Bar 1: sim
    plt.bar(x[0], base1, width, color='skyblue', label='Constant operation')
    plt.bar(x[0], addition1, width, bottom=base1, color='dodgerblue', label='Energy Island')
    
    # Bar 2: fossil + tax
    plt.bar(x[1], base2, width, color='gray', label='Fossil Base')
    plt.bar(x[1], tax1, width, bottom=base2, color='lightcoral', label='Tax 100 €/tCO2')
    plt.bar(x[1], tax2, width, bottom=base2+tax1, color='red', label='Tax 200 €/tCO2')
    
    # --- X labels ---
    plt.xticks(x, ['e-methanol', 'Fossil + Tax'])
    plt.ylabel('€/kg$_{MeOH}$')
    
    
    plt.gca().yaxis.set_major_formatter(
        mtick.FuncFormatter(lambda t, _: f"{t/1000:.1f}")
    )


    plot_title = 'Methanol Price Comparison'
    if include_title == True:
        plt.title(plot_title)
    
    # Only show each legend once
    handles, labels = plt.gca().get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    plt.legend(by_label.values(), by_label.keys())
    
    plt.tight_layout()
    filename = plot_title.replace(" ", "_") + ".png"
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    
    return MeOH_price




def plot_duration_curve_comp(
    n, 
    color_dict, 
    components='links', 
    exclude=None, 
    file_path_plot=None, 
    dpi_custom=150, 
    include_title=False,
    legend_name_map=p.legend_name_map   # <-- NEW ARGUMENT
):
    """
    Robust duration-curve plotting with optional exclusion of specific columns
    and ability to plot multiple components together, with optional saving 
    of a separate legend figure. Now includes clean pretty-label mapping.
    """

    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    from matplotlib.patches import Patch
    from pathlib import Path
    import re

    # ---------- NEW HELPER ----------
    def pretty_name(name):
        """
        Translate internal PyPSA names into human-readable legend labels.
        Falls back gracefully if no mapping exists.
        """
        if legend_name_map and name in legend_name_map:
            return legend_name_map[name]
        return name.replace("_", " ").replace("-", " ")

    # --------------------------------

    plt.rcParams.update({
        'font.size': 20,
        'axes.titlesize': 32,
        'axes.labelsize': 24,
        'xtick.labelsize': 24,
        'ytick.labelsize': 24,
        'legend.fontsize': 20,
        'figure.titlesize': 30
    })

    exclude = exclude or []
    if isinstance(components, str):
        components = [components]

    plt.figure(figsize=(12, 8))
    skipped = []
    plotted = []

    columns_for_legend = []
    colors_for_legend = []

    CF_all = {}
    for component in components:
        if component == 'links':
            df_time = n.links_t.p0.copy()
            capacities = n.links.p_nom_opt.copy()

        elif component == 'generators':
            df_time = n.generators_t.p.copy()
            capacities = n.generators.p_nom_opt.copy()

        elif component == 'stores':
            df_time = n.stores_t.e.copy()
            capacities = n.stores.e_nom_opt.copy()
            for idx in ['CO2_atmosphere', 'heat_store_waste']:
                if idx in df_time.columns: df_time.drop(idx, axis=1, inplace=True)
                if idx in capacities.index: capacities.drop(idx, axis=0, inplace=True)

        else:
            raise ValueError("component must be one of 'links', 'generators', or 'stores'")

        common_cols = df_time.columns.intersection(capacities.index)

        if exclude:
            common_cols = [c for c in common_cols if c not in exclude]

        valid_caps = capacities.reindex(common_cols)
        zero_or_neg = sorted(valid_caps[~(valid_caps > 0)].index.tolist())
        plot_cols = [c for c in common_cols if c not in zero_or_neg]

        if not plot_cols:
            continue

        CF_component = df_time[plot_cols].divide(valid_caps.reindex(plot_cols), axis=1)
        CF_component.replace([np.inf, -np.inf], np.nan, inplace=True)
        CF_all[component] = CF_component.copy()

        for col in CF_component.columns:
            series_numeric = pd.to_numeric(CF_component[col], errors='coerce').dropna()
            if series_numeric.empty:
                skipped.append(col)
                continue

            sorted_values = series_numeric.sort_values(ascending=False).values
            series = pd.Series(sorted_values)

            color = color_dict.get(col, 'black')
            label = pretty_name(col)  # <-- UPDATED

            try:
                series.plot(label=label, color=color, linewidth=4)
                plotted.append(col)

                # legend collection
                columns_for_legend.append(label)   # <-- UPDATED
                colors_for_legend.append(color)

            except Exception as e:
                skipped.append(col)
                print(f"Failed to plot {col}: {e}")

    # ==========================
    # FINISHING PLOT
    # ==========================

    if plotted:
        plt.xlabel("Cumulative Hours")
        plt.ylabel("Normalized Usage")
        plt.grid(True, linestyle='--', alpha=0.6)
        plt.tight_layout()

        plot_title = f"Duration Curve for {', '.join(components).capitalize()}"

        if include_title:
            plt.title(plot_title)

        plt.tight_layout()

        safe_title = re.sub(r'[<>:"/\\|?*\n]', '_', plot_title)
        filename = safe_title.replace(" ", "_") + ".png"

        if file_path_plot:
            Path(file_path_plot).mkdir(parents=True, exist_ok=True)
            plt.savefig(Path(file_path_plot) / filename, dpi=dpi_custom)
            print(f"Saved duration plot to: {filename}")

        # ------------ SEPARATE LEGEND FIG-------------
        if columns_for_legend:
            legend_handles = [
                Patch(facecolor=c, edgecolor='none', label=l)
                for l, c in zip(columns_for_legend, colors_for_legend)
            ]

            ncols = 3
            rows = (len(legend_handles) + ncols - 1) // ncols
            fig_legend = plt.figure(figsize=(8, max(2, 0.5 * rows)))
            ax_leg = fig_legend.add_subplot(111)
            ax_leg.axis('off')
            ax_leg.legend(handles=legend_handles, loc='center', ncol=ncols, frameon=False)
            fig_legend.tight_layout()

            legend_filename = Path(file_path_plot) / f"{safe_title}_LEGEND.png"
            fig_legend.savefig(legend_filename, dpi=dpi_custom, bbox_inches='tight')
            plt.close(fig_legend)
            print(f"Saved legend figure to: {legend_filename}")

        plt.show()

    else:
        print("No series were plotted after cleaning (all empty or non-numeric).")

    if skipped:
        print(f"Skipped columns (empty after cleaning): {sorted(skipped)}")

    return CF_all





def installed_capacity_plot(show_plot=False, include_title=False):
    # Extract data
    labels = list(installed_dict.keys())
    values = np.array([item['Value'] for item in installed_dict.values()])
    values_perfect = np.array([item.get('Value_perfect', val) for val, item in zip(values, installed_dict.values())])
    colors = [item['color'] for item in installed_dict.values()]
    
    # Calculate difference and relative increase
    diff = values - values_perfect
    relative_increase = (diff / values_perfect) * 100
    
    # X locations
    x = np.arange(len(labels))
    width = 0.6
    
    plt.figure(figsize=fsize)
    
    
    for i, label in enumerate(labels):
        # Striped bar for perfect scenario
        plt.bar(
            x[i],
            values_perfect[i],
            width=width,
            facecolor='white',       # white fill
            edgecolor=colors[i],     # outline color
            linewidth=1.5,
            hatch='//'
        )
        
        # Solid bar for difference (on top)
        top_color = colors[i] if diff[i] >= 0 else 'indianred'
        plt.bar(
            x[i],
            diff[i],
            width=width,
            bottom=values_perfect[i],
            color=top_color
        )
        
        # Labels above the bar
        top_of_bar = values_perfect[i] + max(diff[i], 0)
        y_pos = top_of_bar + 0.02 * max(values)  # slightly above the bar
        labels_text = []
        
        # Only show relative increase
        if relative_increase[i] <= 400:
            #labels_text.append(f"Rel: \n{relative_increase[i]:.1f}%")
            labels_text.append(f"{relative_increase[i]:.1f}%")
        
        if labels_text:
            plt.text(
                x[i],
                y_pos,
                "\n".join(labels_text),
                ha='center',
                va='bottom',
                color='black',
                fontweight='bold'
            )
    # Custom legend
    legend_elements = [
        Patch(facecolor='white', edgecolor='gray', hatch='//', label='Constant Operation'),
        Patch(facecolor='grey', label='Energy Island addition'),
    ]
    plt.legend(handles=legend_elements, loc='upper left',)
    
    
    # Labels and formatting
    plt.xticks(x, labels, rotation=45, ha='right',)
    plt.yticks()  # set font size for y-axis numbers
    plt.ylabel('Installed Capacity [MW$_e$]',)
    """
    if include_title == True:
        plt.title('Installed Capacity: \nEnergy Island vs Constant Operation', )
    plt.tight_layout()
    # Add extra space above the highest bar
    max_bar = max(values_perfect + np.maximum(diff, 0))
    plt.ylim(top=max_bar * 1.2)  # 15% extra space above the highest bar
    title = plt.gca().get_title()
    # Remove characters not allowed in filenames
    safe_title = re.sub(r'[<>:"/\\|?*\n]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    """
    
    
    # Define title separately
    plot_title = 'Installed Capacity: \nEnergy Island vs Constant Operation'
    
    if include_title == True:
        plt.title(plot_title)
    
    plt.tight_layout()
    
    # Add extra space above the highest bar
    max_bar = max(values_perfect + np.maximum(diff, 0))
    plt.ylim(top=max_bar * 1.2)
    
    # Use title ONLY if it exists, otherwise fallback
    if include_title:
        safe_title = re.sub(r'[<>:"/\\|?*\n]', '_', plot_title)
        filename = safe_title.replace(" ", "_") + ".png"
    else:
        filename = "Installed_Capacity__Energy_Island_vs_Constant_Operation.png"  # fallback name
    
    plt.savefig(file_path_plot / filename,
                dpi=dpi_custom,
                bbox_inches='tight')  # <-- also fixes your cropping issue
    
    if show_plot:
        plt.show()
    
    plt.close()


# Stores
#store_acid_sizes = results['e_nom_stores'][["Acid_Base_store"]]

'''   ---   Capacity of the stores in hours   ---   '''

def store_capacity_hours_plot(show_plot=False, include_title=False):
    
    # The capacity of the stores in the number of hours they can supply the methanol production at rated capcacity of the perfect case as this would be 
    # at a rate that proces exactle the amount of the load, so a case where there would be no need for a MeOH storage.
    
    
    # --- Compute key process values --- Perfect case
    MeOH_min_perfect = n_perfect.links_t.p2['MeOH_plant'].min()  # Battery covers min MeOH load
    CO2_hr_cons_perfect = n_perfect.links_t.p3['MeOH_plant'].mean()
    H2_hr_cons_perfect = n_perfect.links.p_nom_opt['MeOH_plant']  # MW_H2
    Acid_Base_cons_perfect = n_perfect.links_t.p2['DOC_vacuum'].mean()
    
    # --- Compute key process values ---
    MeOH_min = n.links_t.p2['MeOH_plant'].min()  # Battery covers min MeOH load
    CO2_hr_cons = n.links_t.p3['MeOH_plant'].mean()
    H2_hr_cons = n.links.p_nom_opt['MeOH_plant']  # MW_H2
    Acid_Base_cons = n.links_t.p2['DOC_vacuum'].mean()
    
    # --- Compute key process values ---
    MeOH_max = n.links_t.p2['MeOH_plant'].max()  # Battery covers max MeOH load
    CO2_hr_cons = n.links_t.p3['MeOH_plant'].max()
    H2_hr_cons = n.links.p_nom_opt['MeOH_plant']  # MW_H2
    Acid_Base_cons = n.links_t.p2['DOC_vacuum'].max()
    
    
    
    
    # --- Text to display above bars (rounded values + units) ---
    store_text = {
        'CO2 Store': f"{int(round(results['e_nom_stores']['CO2_stored']))} [tCO₂]",
        'H2 Store': f"{int(round(results['e_nom_stores']['H2_tank']))} [MWh]",
        'MeOH Store': f"{int(round(results['e_nom_stores']['MeOH_store']))} [MWh]",
        'Acid & Base Store': f"{int(round(results['e_nom_stores']['Acid_Base_store']))} [m³]",
        'Battery': f"{int(round(results['e_nom_stores']['battery']))} [MWh]"
    }
    
    # --- Calculate store hours perfect ---
    store_hr_perfect = {
        'CO2_stored': results['e_nom_stores']['CO2_stored'] / CO2_hr_cons_perfect,
        'H2_tank': results['e_nom_stores']['H2_tank'] / H2_hr_cons_perfect,
        'MeOH_store': results['e_nom_stores']['MeOH_store'] / n.loads_t.p_set.mean().mean(),
        'Acid_Base_store': results['e_nom_stores']['Acid_Base_store'] / Acid_Base_cons_perfect,
        'battery': results['e_nom_stores']['battery'] / MeOH_min_perfect
    }
    
    store_hr = {
        'CO2 Store': results['e_nom_stores']['CO2_stored'] / CO2_hr_cons,
        'H2 Store': results['e_nom_stores']['H2_tank'] / H2_hr_cons,
        'MeOH Store': results['e_nom_stores']['MeOH_store'] / n.loads_t.p_set.mean().mean(),
        'Acid & Base Store': results['e_nom_stores']['Acid_Base_store'] / Acid_Base_cons,
        'Battery': results['e_nom_stores']['battery'] / MeOH_max
    }
    
    
    # --- Bar colors (from color_dict) ---
    #colors = [p.color_dict.get(key, 'gray') for key in store_hr.keys()]
    
    color_dict_store = {
        'CO2 Store': p.color_dict['CO2_stored'],
        'H2 Store': p.color_dict['H2_tank'],
        'MeOH Store': p.color_dict['MeOH_store'],
        'Acid & Base Store': p.color_dict['Acid_Base_store'],
        'Battery': p.color_dict['battery']
    }
    
    colors = [color_dict_store.get(key, 'gray') for key in store_hr.keys()]
    
    # --- Plot ---
    plt.figure(figsize=fsize)
    bars = plt.bar(store_hr.keys(), store_hr.values(), color=colors)
    
    plt.ylabel('Hours')
    #plt.title('Size of stores in hours of supply to downstream process at perfect conditions')
    plot_title = 'Size of stores in hours' 
    if include_title == True:
        plt.title(plot_title)
    plt.xticks(rotation=45, ha='right')
    
    # --- Add custom text slightly above bars ---
    for bar, key in zip(bars, store_hr.keys()):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 5,
            store_text.get(key, ""),
            ha='center', va='bottom'
        )
    
    # --- Extra space above bars ---
    ymax = max(store_hr.values())
    plt.ylim(top=ymax * 1.1)   # 15% extra space
    plt.tight_layout()
    #title = plt.gca().get_title()
    # Remove characters not allowed in filenames
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', plot_title)
    filename = safe_title.replace(" ", "_") + ".png"
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    
    return store_hr



def duration_min_CF_wind(n, color_dict, component='links'):
    """

    Parameters:
        n (pypsa.Network): The PyPSA network object.
        color_dict (dict): Mapping from component names (columns) to matplotlib colors.
        component (str): One of 'links', 'generators', or 'stores'.
    """
    # Select component time series and nominal capacities
    if component == 'links':
        # Power time series / nominal capacity for links
        df_time = n.links_t.p0
        capacities = n.links.p_nom_opt
    elif component == 'generators':
        df_time = n.generators_t.p
        capacities = n.generators.p_nom_opt
    elif component == 'stores':
        df_time = n.stores_t.e.copy()
        capacities = n.stores.e_nom_opt.copy()
        df_time.drop(['CO2_atmosphere', 'heat_store_waste'], axis=1, inplace=True)    # Removes the the natural stores
        capacities.drop(['CO2_atmosphere', 'heat_store_waste'], axis=0, inplace=True) # Removes the the natural stores
    else:
        raise ValueError("component must be one of 'links', 'generators', or 'stores'")
    
    # Normalize time series by nominal capacity (broadcast division)
    CF_component = df_time.divide(capacities, axis=1)
    
    return CF_component



def plot_el_distribution_old(show_plot=False):   
    data_consumption_MW_e = {
           'DOC_vacuum':results['p_DOC_vacuum_CO2_MW_e'],
           'H2_compressor':results['p_H2_compressor_MW_e'],
           'methanolisation':results['p_MeOH_MW_e'],
           'H2_electrolysis': results['p_H2_electrolysis_MW_e'],
           'DOC_EC' :results['p_DOC_EC_CO2_MW_e'],
           'battery_charger' : results['p_battery_charger_MW_e'],
           'CO2_liquefaction': results['p_CO2_liquefaction_MW_e'],
           'curtailment' : curtailment_t,
           'battery_discharger': -results['p_battery_discharger_MW_e']
    }
    
    
    # Convert dict of Series -> DataFrame
    data_consumption_MW_e = pd.DataFrame(data_consumption_MW_e)
    
    # Set threshold
    eps = 1e-3  
    
 
    ymin_e=-10
    ymax_e=150
    # --- Safety: ensure output folder exists (if file_path_plot is a Path) ---
    Path(file_path_plot).mkdir(parents=True, exist_ok=True)
    
    # --- Monthly averages ---
    data_monthly_avg = data_consumption_MW_e.resample('ME').mean()
    CF_wind_monthly_avg = n.generators_t.p_max_pu.resample('ME').mean()
    
    # --- Create figure with two subplots ---
    fig, (ax1, ax2) = plt.subplots(
        2, 1,
        figsize=(12, 8),
        gridspec_kw={'height_ratios': [3, 1]},
        sharex=True
    )
    
    # --- Top: stacked area plot (no legend) ---
    data_monthly_avg.plot.area(
        ax=ax1,
        linewidth=0.01,
        color=p.color_dict  # mapping column -> color or list of colors
    )
    ax1.set_ylabel("Power [MW$_e$]")
    
    # Set y-axis limits
    ax1.set_ylim(ymin_e, ymax_e)
    ax1.set_title("Monthly Average Electricity Distribution")
    
    # --- Collect labels & colors for a separate legend (don't use artists directly) ---
    # If p.color_dict is a dict mapping column -> color:
    columns = list(data_monthly_avg.columns)
    if isinstance(p.color_dict, dict):
        legend_colors = [p.color_dict.get(col, 'grey') for col in columns]
    else:
        # if p.color_dict is a list/sequence, assume same order as columns
        legend_colors = list(p.color_dict)
    
    # Remove legend from the main plot if present
    if ax1.get_legend() is not None:
        ax1.get_legend().remove()
    
    # --- Bottom: wind capacity factor ---
    CF_wind_monthly_avg.plot(
        ax=ax2,
        color='steelblue',
        linewidth=linewidth_set
    )
    
    # REMOVE legend from lower plot (if any)
    if ax2.get_legend() is not None:
        ax2.get_legend().remove()
    
    ax2.set_ylabel("Wind CF")
    ax2.set_xlabel("Month")
    ax2.set_ylim(0, 1)
    ax2.set_title("Monthly Average Wind Capacity Factor")
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    # --- Save main figure (use fig.savefig and bbox_inches) ---
    title = ax1.get_title()
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    if no_title:
        ax1.set_title("")
        ax2.set_title("")
    filename = safe_title.replace(" ", "_") + ".png"
    main_out = Path(file_path_plot) / filename
    fig.savefig(main_out, dpi=dpi_custom, bbox_inches='tight')
    if show_plot == True:
        plt.show()
    plt.close(fig)  # close main figure
    print(f"Saved main figure to: {main_out}")
    
    # --- Build legend handles manually using Patch proxies ---
    legend_handles = [Patch(facecolor=col, edgecolor='none', label=lab) 
                      for lab, col in zip(columns, legend_colors)]
    
    # Optional: if you want a header or grouping, you can insert patches with labels
    
    
    
    # --- Create separate legend figure ---
    ncols = 3  # adjust to layout needs
    cols_for_legend = ncols
    rows = (len(legend_handles) + ncols - 1) // ncols
    
    fig_legend = plt.figure(figsize=(8, max(2, 0.5 * rows)))  # height scales with rows
    ax_leg = fig_legend.add_subplot(111)
    ax_leg.axis('off')  # no axes, only legend
    
    # Put legend in center of the figure
    legend = ax_leg.legend(
        handles=legend_handles,
        labels=columns,
        loc='center',
        ncol=ncols,
        frameon=False
    )
    
    fig_legend.tight_layout()
    legend_filename = Path(file_path_plot) / "Legend_Monthly_Consumption.png"
    fig_legend.savefig(legend_filename, dpi=dpi_custom, bbox_inches='tight')
    if show_plot == True:
        plt.show()
    plt.close(fig_legend)
    print(f"Saved legend figure to: {legend_filename}")
    


    # --- Resample to weekly averages, weeks ending on Sunday ---
    wind_weekly_avg = n.generators_t.p_max_pu.resample(
        pd.offsets.Week(weekday=0),  # 0 = Monday
        label='left',                 # label by start of week
        closed='left'                 # include Monday->Sunday
    ).mean()
    
    # --- Keep only weeks fully in 2019 ---
    wind_weekly_avg_2019 = wind_weekly_avg[wind_weekly_avg.index.year == 2019]
    
    wind_weekly_avg_2019_sorted = wind_weekly_avg_2019.sort_values('offshorewind')
    
    
    for week_start in week_starts:
        week_end = week_start + pd.Timedelta(days=7)
    
        # --- Slice the data for that week ---
        data_week = data_consumption_MW_e.loc[week_start:week_end]
        CF_wind_week = n.generators_t.p_max_pu.loc[week_start:week_end]
    
        # --- Create figure with two subplots ---
        fig, (ax1, ax2) = plt.subplots(
            2, 1,
            figsize=(12, 8),
            gridspec_kw={'height_ratios': [3, 1]},
            sharex=True
        )
    
        # --- Top: stacked area plot ---
        data_week.plot.area(
            ax=ax1,
            linewidth=0.01,
            color=p.color_dict
        )
        ax1.set_ylabel("Power [MW$_e$]")
        # Set y-axis limits
        ax1.set_ylim(ymin_e, ymax_e)
        ax1.set_title(f"Electricity Distribution {week_start.date()} to {week_end.date()}")
        #ax1.legend(loc='upper left')
        # Remove legend from the main plot if present
        if ax1.get_legend() is not None:
            ax1.get_legend().remove()
    
        # --- Bottom: wind capacity factor ---
        CF_wind_week.plot(
            ax=ax2,
            color='steelblue',
            linewidth=linewidth_set
        )
        
        # REMOVE legend from lower plot (if any)
        if ax2.get_legend() is not None:
            ax2.get_legend().remove()
            
        ax2.set_ylabel("Wind CF")
        ax2.set_xlabel("Date")
        ax2.set_ylim(0, 1)
        ax2.set_title("Wind Capacity Factor")
    
        # Rotate x-axis labels
        plt.xticks(rotation=45)
        plt.tight_layout()
    
        # --- Save figure using title from top subplot ---
        title = ax1.get_title()
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
        filename = safe_title.replace(" ", "_") + ".png"
        if no_title:
            ax1.set_title("")
            ax2.set_title("")
        filename = safe_title.replace(" ", "_") + ".png"
    
        plt.savefig(file_path_plot / filename, dpi=dpi_custom)
        if show_plot == True:
            plt.show()
        plt.close(fig)  # Close the figure to free memory
    
    
    
    # Annual distribution
    data_consumption_MW_e_cons_only = data_consumption_MW_e.drop(
        "battery_discharger",
        axis=1,
        errors="ignore"
    )
    
    # --- Resample to yearly totals ---
    data_yearly = data_consumption_MW_e_cons_only.resample('YE').sum()  # sum over the year
    
    # --- Select the year 2019 properly ---
    data_year = data_yearly.loc['2019-01-01':'2019-12-31']
    
    # --- Aggregate total per component/carrier ---
    values = data_year.sum(axis=0)
    values = values.sort_values(ascending=False)
    
    # --- Compute percentages for labels ---
    percentages = values / values.sum() * 100
    labels = [f"{label} ({pct:.1f}%)" for label, pct in zip(values.index, percentages)]
    
    # --- Colors for pie chart ---
    colors = [p.color_dict.get(label, 'gray') for label in values.index]
    
    # --- Plot ---
    plt.figure(figsize=fsize)
    plt.pie(
        values,
        labels=None,  # handled via legend
        colors=colors,
        startangle=90
    )
    
    
    
    plt.title("Annual Electricity Distribution")
    
    
    plt.tight_layout()
    title = plt.gca().get_title()
    # Remove characters not allowed in filenames
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"
    if no_title==True:
        plt.title("")
    #plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    
    
    #Figure with legends
    plt.figure(figsize=fsize)
    
    wedges, _ = plt.pie(
        values,
        labels=None,   # handled via legend
        colors=colors,
        startangle=90
    )
    
    plt.legend(
        wedges,        # <-- this is critical
        labels,        # your category names
        title="Technology (Annual share)",
        loc="center left",
        bbox_to_anchor=(-0.6, 0.5)
    )
    
    
   
    plt.tight_layout()
    filename = "Annual_Electricity_Distribution_w_legend.png"
    plt.savefig(file_path_plot / filename, dpi=dpi_custom, bbox_inches='tight')
    if show_plot == True:
        plt.show()
    plt.close()


def plot_el_distribution(show_plot=False):   
    data_consumption_MW_e = {
           'DOC_vacuum':results['p_DOC_vacuum_CO2_MW_e'],
           'H2_compressor':results['p_H2_compressor_MW_e'],
           'methanolisation':results['p_MeOH_MW_e'],
           'H2_electrolysis': results['p_H2_electrolysis_MW_e'],
           'DOC_EC' :results['p_DOC_EC_CO2_MW_e'],
           'battery_charger' : results['p_battery_charger_MW_e'],
           'CO2_liquefaction': results['p_CO2_liquefaction_MW_e'],
           'curtailment' : curtailment_t,
           'battery_discharger': -results['p_battery_discharger_MW_e']
    }
    
    
    # Convert dict of Series -> DataFrame
    data_consumption_MW_e = pd.DataFrame(data_consumption_MW_e)
    
    
    # Rename columns using pretty_name()
    data_consumption_MW_e.rename(
        columns=lambda c: pretty_name(c, p.legend_name_map),
        inplace=True
    )

    
    # Set threshold
    eps = 1e-3  
    
 
    ymin_e=-10
    ymax_e=150
    # --- Safety: ensure output folder exists (if file_path_plot is a Path) ---
    Path(file_path_plot).mkdir(parents=True, exist_ok=True)
    
    # --- Monthly averages ---
    data_monthly_avg = data_consumption_MW_e.resample('ME').mean()
    CF_wind_monthly_avg = n.generators_t.p_max_pu.resample('ME').mean()
    
    # --- Create figure with two subplots ---
    fig, (ax1, ax2) = plt.subplots(
        2, 1,
        figsize=(12, 8),
        gridspec_kw={'height_ratios': [3, 1]},
        sharex=True
    )
    
    # --- Top: stacked area plot (no legend) ---
    
    color_list = []
    for pretty in data_monthly_avg.columns:
        # reverse-map pretty → original key
        orig = next((k for k, v in p.legend_name_map.items() if v == pretty), pretty)
        color_list.append(p.color_dict.get(orig, 'grey'))
    
    data_monthly_avg.plot.area(
        ax=ax1,
        linewidth=0.01,
        color=color_list
    )

    ax1.set_ylabel("Power [MW$_e$]")
    
    # Set y-axis limits
    ax1.set_ylim(ymin_e, ymax_e)
    ax1.set_title("Monthly Average Electricity Distribution")
    
    # --- Collect labels & colors for a separate legend (don't use artists directly) ---
    # If p.color_dict is a dict mapping column -> color:
    columns = list(data_monthly_avg.columns)
    if isinstance(p.color_dict, dict):
        legend_colors = []
        for pretty in columns:
            # find original key that maps to this pretty label
            orig = next((k for k,v in p.legend_name_map.items() if v == pretty), pretty)
            legend_colors.append(p.color_dict.get(orig, 'grey'))
    else:
        # if p.color_dict is a list/sequence, assume same order as columns
        legend_colors = list(p.color_dict)
    
    # Remove legend from the main plot if present
    if ax1.get_legend() is not None:
        ax1.get_legend().remove()
    
    # --- Bottom: wind capacity factor ---
    CF_wind_monthly_avg.plot(
        ax=ax2,
        color='steelblue',
        linewidth=linewidth_set
    )
    
    # REMOVE legend from lower plot (if any)
    if ax2.get_legend() is not None:
        ax2.get_legend().remove()
    
    ax2.set_ylabel("Wind CF")
    ax2.set_xlabel("")
    ax2.set_ylim(0.5, 1)
    ax2.set_title("Monthly Average Wind Capacity Factor")
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    # --- Save main figure (use fig.savefig and bbox_inches) ---
    title = ax1.get_title()
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    if no_title:
        ax1.set_title("")
        ax2.set_title("")
    filename = safe_title.replace(" ", "_") + ".png"
    main_out = Path(file_path_plot) / filename
    fig.savefig(main_out, dpi=dpi_custom, bbox_inches='tight')
    if show_plot == True:
        plt.show()
    plt.close(fig)  # close main figure
    print(f"Saved main figure to: {main_out}")
    
    # --- Build legend handles manually using Patch proxies ---
    legend_handles = [Patch(facecolor=col, edgecolor='none', label=lab) 
                      for lab, col in zip(columns, legend_colors)]
    
    # Optional: if you want a header or grouping, you can insert patches with labels
    
    
    
    # --- Create separate legend figure ---
    ncols = 3  # adjust to layout needs
    cols_for_legend = ncols
    rows = (len(legend_handles) + ncols - 1) // ncols
    
    fig_legend = plt.figure(figsize=(8, max(2, 0.5 * rows)))  # height scales with rows
    ax_leg = fig_legend.add_subplot(111)
    ax_leg.axis('off')  # no axes, only legend
    
    # Put legend in center of the figure
    legend = ax_leg.legend(
        handles=legend_handles,
        labels=columns,
        loc='center',
        ncol=ncols,
        frameon=False
    )
    
    fig_legend.tight_layout()
    legend_filename = Path(file_path_plot) / "Legend_Monthly_Consumption.png"
    fig_legend.savefig(legend_filename, dpi=dpi_custom, bbox_inches='tight')
    if show_plot == True:
        plt.show()
    plt.close(fig_legend)
    print(f"Saved legend figure to: {legend_filename}")
    


    # --- Resample to weekly averages, weeks ending on Sunday ---
    wind_weekly_avg = n.generators_t.p_max_pu.resample(
        pd.offsets.Week(weekday=0),  # 0 = Monday
        label='left',                 # label by start of week
        closed='left'                 # include Monday->Sunday
    ).mean()
    
    # --- Keep only weeks fully in 2019 ---
    wind_weekly_avg_2019 = wind_weekly_avg[wind_weekly_avg.index.year == 2019]
    
    wind_weekly_avg_2019_sorted = wind_weekly_avg_2019.sort_values('offshorewind')
    
    
    for week_start in week_starts:
        week_end = week_start + pd.Timedelta(days=7)
    
        # --- Slice the data for that week ---
        data_week = data_consumption_MW_e.loc[week_start:week_end]
        CF_wind_week = n.generators_t.p_max_pu.loc[week_start:week_end]
    
        # --- Create figure with two subplots ---
        fig, (ax1, ax2) = plt.subplots(
            2, 1,
            figsize=(12, 8),
            gridspec_kw={'height_ratios': [3, 1]},
            sharex=True
        )
    
        # --- Top: stacked area plot ---
      
        #  Build correct color list for the renamed columns
        color_list = []
        for pretty in data_week.columns:
            orig = next((k for k,v in p.legend_name_map.items() if v == pretty), pretty)
            color_list.append(p.color_dict.get(orig, 'grey'))
        
        data_week.plot.area(ax=ax1, linewidth=0.01, color=color_list)

        ax1.set_ylabel("Power [MW$_e$]")
        # Set y-axis limits
        ax1.set_ylim(ymin_e, ymax_e)
        ax1.set_title(f"Electricity Distribution {week_start.date()} to {week_end.date()}")
        #ax1.legend(loc='upper left')
        # Remove legend from the main plot if present
        if ax1.get_legend() is not None:
            ax1.get_legend().remove()
    
        # --- Bottom: wind capacity factor ---
        CF_wind_week.plot(
            ax=ax2,
            color='steelblue',
            linewidth=linewidth_set
        )
        
        # REMOVE legend from lower plot (if any)
        if ax2.get_legend() is not None:
            ax2.get_legend().remove()
            
        ax2.set_ylabel("Wind CF")
        ax2.set_xlabel("")
        ax2.set_ylim(0, 1)
        ax2.set_title("Wind Capacity Factor")
    
        # Rotate x-axis labels
        plt.xticks(rotation=45)
        plt.tight_layout()
    
        # --- Save figure using title from top subplot ---
        title = ax1.get_title()
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
        filename = safe_title.replace(" ", "_") + ".png"
        if no_title:
            ax1.set_title("")
            ax2.set_title("")
        filename = safe_title.replace(" ", "_") + ".png"
    
        plt.savefig(file_path_plot / filename, dpi=dpi_custom)
        if show_plot == True:
            plt.show()
        plt.close(fig)  # Close the figure to free memory
    
    
    
    # Annual distribution
    data_consumption_MW_e_cons_only = data_consumption_MW_e.drop(
        "Battery Discharger",
        axis=1,
        errors="ignore"
    )
    
    # --- Resample to yearly totals ---
    data_yearly = data_consumption_MW_e_cons_only.resample('YE').sum()  # sum over the year
    
    # --- Select the year 2019 properly ---
    data_year = data_yearly.loc['2019-01-01':'2019-12-31']
    
    # --- Aggregate total per component/carrier ---
    values = data_year.sum(axis=0)
    values = values.sort_values(ascending=False)
    
    # --- Compute percentages for labels ---
    percentages = values / values.sum() * 100
    
    labels = [
        f"{pretty_name(label, p.legend_name_map)} ({pct:.1f}%)"
        for label, pct in zip(values.index, percentages)
    ]

    # --- Colors for pie chart ---
    
    colors = []
    for pretty, orig in zip(labels, values.index):
        # reverse-map pretty → original
        orig_key = next((k for k,v in p.legend_name_map.items() if v == pretty_name(orig, p.legend_name_map)), orig)
        colors.append(p.color_dict.get(orig_key, 'gray'))

    
    # --- Plot ---
    plt.figure(figsize=fsize)
    plt.pie(
        values,
        labels=None,  # handled via legend
        colors=colors,
        startangle=90
    )
    
    
    
    plt.title("Annual Electricity Distribution")
    
    
    plt.tight_layout()
    title = plt.gca().get_title()
    # Remove characters not allowed in filenames
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"
    if no_title==True:
        plt.title("")
    #plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    
    
    #Figure with legends
    plt.figure(figsize=fsize)
    
    wedges, _ = plt.pie(
        values,
        labels=None,   # handled via legend
        colors=colors,
        startangle=90
    )
    
    plt.legend(
        wedges,        # <-- this is critical
        labels,        # your category names
        title="Technology (Annual share)",
        loc="center left",
        bbox_to_anchor=(-0.6, 0.5)
    )
    
    
   
    plt.tight_layout()
    filename = "Annual_Electricity_Distribution_w_legend.png"
    plt.savefig(file_path_plot / filename, dpi=dpi_custom, bbox_inches='tight')
    if show_plot == True:
        plt.show()
    plt.close()
    return percentages


def plot_H2_distribution(show_plot=False): 
    # Set y-axis limits
    ymin_H2 = -30
    ymax_H2 = 40
    
    
    
    # --- Define H2-specific color mapping ---
    p.color_dict_H2 = {
        'H2 Storage Discharge': p.color_dict['H2_tank'],  
        'H2 Storage Charge': p.color_dict['H2_HP'],  
        'H2 Direct Consumption': p.color_dict['H2_Electrolysis']
    }
    # How much has been put into the store
    H2_stored_total = n.stores_t.p['H2_tank'][n.stores_t.p['H2_tank']>0].sum()
    
    #Produced H2 
    p_H2_electrolysis_H2 = n.links_t.p0['H2_electrolysis']*n.links.efficiency['H2_electrolysis'] # MWh H2
    p_H2_electrolysis_H2_total = p_H2_electrolysis_H2.sum()
    
    #Fraction of consumed H2 that comes from the store
    H2_from_store = H2_stored_total/p_H2_electrolysis_H2_total
    
    
    
    #In every hour
    
    #Produced H2 
    p_H2_electrolysis_H2 = n.links_t.p0['H2_electrolysis']*n.links.efficiency['H2_electrolysis'] # MWh H2
    
    H2_discharged_t =  (n.stores_t.p['H2_tank'].where(n.stores_t.p['H2_tank'] >= 0, 0))
    H2_charged_t = (n.stores_t.p['H2_tank'].where(n.stores_t.p['H2_tank'] <= 0, 0))
    H2_direct_consumption = p_H2_electrolysis_H2 + H2_charged_t
    H2_direct_consumption = H2_direct_consumption.mask(H2_direct_consumption < 0.01, 0)
    H2_data = pd.DataFrame({'H2 Storage Discharge': H2_discharged_t, 'H2 Storage Charge': H2_charged_t, 'H2 Direct Consumption': H2_direct_consumption})
    # Consumed
    H2_consumed_t = n.links_t.p0['MeOH_plant']
    
    #Fraction of consumed H2 that comes from the store
    H2_from_store_t = H2_discharged_t/H2_consumed_t
    
  
    # --- Ensure monthly average data ---
    H2_data_monthly_avg = H2_data.resample('ME').mean()
    CF_wind_monthly_avg = n.generators_t.p_max_pu.resample('ME').mean()
    
    # --- Create figure with two subplots ---
    fig, (ax1, ax2) = plt.subplots(
        2, 1, 
        figsize=fsize, 
        gridspec_kw={'height_ratios': [3, 1]},  # top plot taller
        sharex=True
    )
    
    # --- Top: stacked area plot ---
    H2_data_monthly_avg.plot.area(
        ax=ax1,
        linewidth=0.01,
        color=p.color_dict_H2
    )
    ax1.set_ylabel("H2 Usage [MW$_{H2}$]")
    ax1.set_title("Monthly Average hydrogen useage")
    # Set y-axis limits
    ax1.set_ylim(ymin_H2, ymax_H2)
    ax1.legend(loc='upper left')
    
    # --- Collect labels & colors for a separate legend (don't use artists directly) ---
    # If p.color_dict is a dict mapping column -> color:
    columns = list(H2_data_monthly_avg.columns)
    if isinstance(p.color_dict_H2, dict):
        legend_colors = [p.color_dict_H2.get(col, 'grey') for col in columns]
    else:
        # if p.color_dict is a list/sequence, assume same order as columns
        legend_colors = list(p.color_dict_H2)
    
    # Remove legend from the main plot if present
    if ax1.get_legend() is not None:
        ax1.get_legend().remove()
    
    
    
    # --- Bottom: wind capacity factor ---
    CF_wind_monthly_avg.plot(
        ax=ax2,
        color='steelblue',
        linewidth=linewidth_set
    )
    ax2.set_ylabel("Wind CF")
    ax2.set_xlabel("")
    ax2.set_ylim(0.5, 1)  # CF is typically 0–1
    ax2.set_title("Monthly Average Wind Capacity Factor")
    
    # REMOVE legend from lower plot (if any)
    if ax2.get_legend() is not None:
        ax2.get_legend().remove()
    
    # Rotate x-axis labels only on the bottom plot
    plt.xticks(rotation=45)
    # --- Save figure using title from top subplot ---
    title = ax1.get_title()
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"
    plt.tight_layout()
    if no_title:
        ax1.set_title("")
        ax2.set_title("")
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    
    
    # --- Create separate legend figure ---
    
    # --- Build legend handles manually using Patch proxies ---
    legend_handles = [Patch(facecolor=col, edgecolor='none', label=lab) 
                      for lab, col in zip(columns, legend_colors)]
    
    ncols = 3  # adjust to layout needs
    cols_for_legend = ncols
    rows = (len(legend_handles) + ncols - 1) // ncols
    
    fig_legend = plt.figure(figsize=(8, max(2, 0.5 * rows)))  # height scales with rows
    ax_leg = fig_legend.add_subplot(111)
    ax_leg.axis('off')  # no axes, only legend
    
    # Put legend in center of the figure
    legend = ax_leg.legend(
        handles=legend_handles,
        labels=columns,
        loc='center',
        ncol=ncols,
        frameon=False
    )
    
    fig_legend.tight_layout()
    legend_filename = Path(file_path_plot) / "Legend_H2_distribution.png"
    fig_legend.savefig(legend_filename, dpi=dpi_custom, bbox_inches='tight')
    if show_plot == True:
        plt.show()
    plt.close(fig_legend)
    print(f"Saved legend figure to: {legend_filename}")
    
    
    
    # --- Ensure monthly average data ---
    H2_data_cons = pd.DataFrame({'H2 Direct Consumption': H2_direct_consumption, 'H2 Storage Discharge': H2_discharged_t, })
    
    H2_data_cons_monthly_avg = H2_data_cons.resample('ME').mean()
    CF_wind_monthly_avg = n.generators_t.p_max_pu.resample('ME').mean()
    
    
    for week_start in week_starts:
        week_end = week_start + pd.Timedelta(days=6)
    
        # --- Slice the data for that week ---
        data_week = H2_data.loc[week_start:week_end]
        CF_wind_week = n.generators_t.p_max_pu.loc[week_start:week_end]
    
        # --- Create figure with two subplots ---
        fig, (ax1, ax2) = plt.subplots(
            2, 1,
            figsize=fsize,
            gridspec_kw={'height_ratios': [3, 1]},
            sharex=True
        )
    
        # --- Top: stacked area plot ---
        data_week.plot.area(
            ax=ax1,
            linewidth=0.01,
            color=p.color_dict_H2
        )
        ax1.set_ylabel("H2 Usage [MW$_{H2}$]")
        ax1.set_title(f"Hydrogen Consumption {week_start.date()} to {week_end.date()}")
        # Set y-axis limits
        ax1.set_ylim(ymin_H2, ymax_H2)
        ax1.legend(loc='upper left')
        
        # Remove legend from the main plot if present
        if ax1.get_legend() is not None:
            ax1.get_legend().remove()
    
        # --- Bottom: wind capacity factor ---
        CF_wind_week.plot(
            ax=ax2,
            color='steelblue',
            linewidth=linewidth_set
        )
        ax2.set_ylabel("Wind CF")
        ax2.set_xlabel("")
        ax2.set_ylim(0, 1)
        ax2.set_title("Wind Capacity Factor")
        
        # REMOVE legend from lower plot (if any)
        if ax2.get_legend() is not None:
            ax2.get_legend().remove()
    
        # Rotate x-axis labels
        plt.xticks(rotation=45)
        plt.tight_layout()
    
        # --- Save figure using title from top subplot ---
        title = ax1.get_title()
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
        filename = safe_title.replace(" ", "_") + ".png"
        if no_title:
            ax1.set_title("")
            ax2.set_title("")
        plt.savefig(file_path_plot / filename, dpi=dpi_custom)
        if show_plot == True:
            plt.show()
        plt.close(fig)  # Close figure to free memory
    
    
   
    # --- Resample to yearly totals ---
    H2_yearly = H2_data_cons.resample('YE').sum()
    
    # --- Select the year 2019 ---
    H2_2019 = H2_yearly.loc['2019-01-01':'2019-12-31']
    
    # --- Aggregate total per category ---
    values = H2_2019.sum(axis=0).sort_values(ascending=False)
    
    # --- Compute percentages for labels ---
    percentages = values / values.sum() * 100
    labels = [f"{label} \n({pct:.1f}%)" for label, pct in zip(values.index, percentages)]
    
    # --- Extract colors for each label safely ---
    colors = [p.color_dict_H2.get(label, 'gray') for label in values.index]
    
    # --- Plot ---
    plt.figure(figsize=fsize)
    plt.pie(
        values,
        labels=None,  # legend handles labels
        colors=colors,
        startangle=90
    )
    plt.title("Yearly Hydrogen Use Breakdown (2019)")
    
    
    plt.tight_layout()
    plt.xticks(rotation=45)
    # --- Save figure using title from top subplot ---
    title = plt.gca().get_title()
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"
    if no_title:
        plt.title("")
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    
    
    
    #Figure with legends
    plt.figure(figsize=fsize)
    
    wedges, _ = plt.pie(
        values,
        labels=None,   # handled via legend
        colors=colors,
        startangle=90
    )
    
    plt.legend(
        wedges,        # <-- this is critical
        labels,        # your category names
        title="Source (Annual share)",
        loc="center left",
        bbox_to_anchor=(-0.6, 0.5)
    )
    
   
    plt.tight_layout()
    filename = "Annual_H2_distribution_w_legend.png"
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    return percentages
    




def plot_H2_distribution_with_filling_level(show_plot=False):

    ymin_H2 = -30
    ymax_H2 = 40

    # --- Define H2-specific color mapping ---
    p.color_dict_H2 = {
        'H2 Storage Discharge': p.color_dict['H2_tank'],
        'H2 Storage Charge': p.color_dict['H2_HP'],
        'H2 Direct Consumption': p.color_dict['H2_Electrolysis']
    }

    # --- Storage level (0–1) ---
    H2_store_level = (
        n.stores_t.e['H2_tank'] /
        n.stores.e_nom_opt['H2_tank']
    )

    # --- Produced H2 ---
    p_H2_electrolysis_H2 = (
        n.links_t.p0['H2_electrolysis'] *
        n.links.efficiency['H2_electrolysis']
    )

    # --- Storage flows ---
    H2_discharged_t = n.stores_t.p['H2_tank'].where(
        n.stores_t.p['H2_tank'] >= 0, 0
    )
    H2_charged_t = n.stores_t.p['H2_tank'].where(
        n.stores_t.p['H2_tank'] <= 0, 0
    )

    H2_direct_consumption = p_H2_electrolysis_H2 + H2_charged_t
    H2_direct_consumption = H2_direct_consumption.mask(
        H2_direct_consumption < 0.01, 0
    )

    # --- Flows dataframe (NO storage level here!) ---
    H2_data = pd.DataFrame({
        'H2 Storage Discharge': H2_discharged_t,
        'H2 Storage Charge': H2_charged_t,
        'H2 Direct Consumption': H2_direct_consumption
    })

    # --- Monthly averages ---
    H2_data_monthly_avg = H2_data.resample('ME').mean()
    CF_wind_monthly_avg = n.generators_t.p_max_pu.resample('ME').mean()
    H2_store_level_monthly_avg = H2_store_level.resample('ME').mean()

    # =========================
    # Monthly figure
    # =========================
    fig, (ax1, ax2, ax3) = plt.subplots(
        3, 1,
        figsize=fsize,
        gridspec_kw={'height_ratios': [3, 1, 1]},
        sharex=True
    )

    # --- Top: H2 flows ---
    H2_data_monthly_avg.plot.area(
        ax=ax1,
        linewidth=0.01,
        color=p.color_dict_H2
    )
    ax1.set_ylabel("H₂ Usage [MW$_{H2}$]")
    ax1.set_title("Monthly Average Hydrogen Usage")
    ax1.set_ylim(ymin_H2, ymax_H2)

    if ax1.get_legend() is not None:
        ax1.get_legend().remove()

    # --- Middle: Wind CF ---
    CF_wind_monthly_avg.plot(
        ax=ax2,
        color='steelblue',
        linewidth=linewidth_set
    )
    ax2.set_ylabel("Wind CF")
    ax2.set_ylim(0, 1)
    ax2.set_title("Monthly Average Wind Capacity Factor")

    if ax2.get_legend() is not None:
        ax2.get_legend().remove()

    # --- Bottom: H2 storage level ---
    H2_store_level_monthly_avg.plot(
        ax=ax3,
        color='darkgreen',
        linewidth=linewidth_set
    )
    ax3.set_ylabel("H₂ Storage Level")
    ax3.set_xlabel("Month")
    ax3.set_ylim(0, 1)
    ax3.set_title("Monthly Average H₂ Storage Filling Level")

    if ax3.get_legend() is not None:
        ax3.get_legend().remove()

    plt.xticks(rotation=45)
    plt.tight_layout()

    title = ax1.get_title()
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"

    if no_title:
        ax1.set_title("")
        ax2.set_title("")
        ax3.set_title("")

    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot:
        plt.show()
    plt.close()

    # =========================
    # Weekly figures
    # =========================
    for week_start in week_starts:
        week_end = week_start + pd.Timedelta(days=6)

        data_week = H2_data.loc[week_start:week_end]
        CF_wind_week = n.generators_t.p_max_pu.loc[week_start:week_end]
        H2_store_level_week = H2_store_level.loc[week_start:week_end]

        fig, (ax1, ax2, ax3) = plt.subplots(
            3, 1,
            figsize=fsize,
            gridspec_kw={'height_ratios': [3, 1, 1]},
            sharex=True
        )

        data_week.plot.area(
            ax=ax1,
            linewidth=0.01,
            color=p.color_dict_H2
        )
        ax1.set_ylabel("H₂ Usage [MW$_{H2}$]")
        ax1.set_title(
            f"Hydrogen Consumption "
            f"{week_start.date()} to {week_end.date()}"
        )
        ax1.set_ylim(ymin_H2, ymax_H2)

        if ax1.get_legend() is not None:
            ax1.get_legend().remove()

        CF_wind_week.plot(
            ax=ax2,
            color='steelblue',
            linewidth=linewidth_set
        )
        ax2.set_ylabel("Wind CF")
        ax2.set_ylim(0, 1)
        ax2.set_title("Wind Capacity Factor")

        if ax2.get_legend() is not None:
            ax2.get_legend().remove()

        H2_store_level_week.plot(
            ax=ax3,
            color='darkgreen',
            linewidth=linewidth_set
        )
        ax3.set_ylabel("H₂ Storage Level")
        ax3.set_xlabel("Date")
        ax3.set_ylim(0, 1)
        ax3.set_title("H₂ Storage Filling Level")

        if ax3.get_legend() is not None:
            ax3.get_legend().remove()

        plt.xticks(rotation=45)
        plt.tight_layout()

        title = ax1.get_title()
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
        filename = safe_title.replace(" ", "_") + ".png"

        if no_title:
            ax1.set_title("")
            ax2.set_title("")
            ax3.set_title("")

        plt.savefig(file_path_plot / filename, dpi=dpi_custom)
        if show_plot:
            plt.show()
        plt.close(fig)

    return



def plot_CO2_distribution(show_plot=False):
    ymin_CO2 = -3
    ymax_CO2 = 10
    
    # Total captured CO2
    p_DOC_vacuum_CO2_total = n.links_t.p0['DOC_vacuum'].sum()
    
    # How much CO2 has been put into the store
    CO2_stored_total = n.stores_t.p['CO2_stored'][n.stores_t.p['CO2_stored']>0].sum()
    
    CO2_from_store = CO2_stored_total/p_DOC_vacuum_CO2_total
    
    # In every hour
    CO2_produced_t = n.links_t.p0['DOC_vacuum']
    CO2_discharged_t = n.stores_t.p['CO2_stored'].where(n.stores_t.p['CO2_stored'] >= 0, 0)
    CO2_charged_t = n.stores_t.p['CO2_stored'].where(n.stores_t.p['CO2_stored'] <= 0, 0)
    CO2_direct_consumption_t = CO2_produced_t + CO2_charged_t
    CO2_direct_consumption_t[CO2_direct_consumption_t < 1e-3] = 0

    
    
    
    CO2_consumption_t = n.links_t.p3['MeOH_plant']
    
    CO2_data = pd.DataFrame({'CO2 Storage Discharge': CO2_discharged_t, 
                             'CO2 Storage Charge': CO2_charged_t, 
                             'CO2 Direct Consumption': CO2_direct_consumption_t})
    
    
    n.stores_t.p['CO2_stored']
    
    # --- Ensure monthly average data ---
    CO2_data_monthly_avg = CO2_data.resample('ME').mean()
    CF_wind_monthly_avg = n.generators_t.p_max_pu.resample('ME').mean()
    
    # --- Create figure with two subplots ---
    fig, (ax1, ax2) = plt.subplots(
        2, 1, 
        figsize=(12, 8), 
        gridspec_kw={'height_ratios': [3, 1]},  # top plot taller
        sharex=True
    )
    
    # --- Top: stacked area plot ---
    CO2_data_monthly_avg.plot.area(
        ax=ax1,
        linewidth=0.01,
        color=p.color_dict_CO2
    )
    ax1.set_ylabel("CO2 Usage [tCO2/h]")
    ax1.set_title("Monthly Average CO2 useage")
    
    # Set y-axis limits
    ax1.set_ylim(ymin_CO2, ymax_CO2)
    ax1.legend(loc='upper left')
    
    # --- Collect labels & colors for a separate legend (don't use artists directly) ---
    # If p.color_dict is a dict mapping column -> color:
    columns = list(CO2_data_monthly_avg.columns)
    if isinstance(p.color_dict_CO2, dict):
        legend_colors = [p.color_dict_CO2.get(col, 'grey') for col in columns]
    else:
        # if p.color_dict is a list/sequence, assume same order as columns
        legend_colors = list(p.color_dict_CO2)
    
    # Remove legend from the main plot if present
    if ax1.get_legend() is not None:
        ax1.get_legend().remove()
    
    # --- Bottom: wind capacity factor ---
    CF_wind_monthly_avg.plot(
        ax=ax2,
        color='steelblue',
        linewidth=linewidth_set
    )
    ax2.set_ylabel("Wind CF")
    ax2.set_xlabel("")
    ax2.set_ylim(0.5, 1)  # CF is typically 0–1
    ax2.set_title("Monthly Average Wind Capacity Factor")
    
    # REMOVE legend from lower plot (if any)
    if ax2.get_legend() is not None:
        ax2.get_legend().remove()
    
    # Rotate x-axis labels only on the bottom plot
    plt.xticks(rotation=45)
    plt.tight_layout()
    title = ax1.get_title()
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"
    if no_title:
        ax1.set_title("")
        ax2.set_title("")
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    
    # --- Create separate legend figure ---
    
    # --- Build legend handles manually using Patch proxies ---
    legend_handles = [Patch(facecolor=col, edgecolor='none', label=lab) 
                      for lab, col in zip(columns, legend_colors)]
    
    ncols = 3  # adjust to layout needs
    cols_for_legend = ncols
    rows = (len(legend_handles) + ncols - 1) // ncols
    
    fig_legend = plt.figure(figsize=(8, max(2, 0.5 * rows)))  # height scales with rows
    ax_leg = fig_legend.add_subplot(111)
    ax_leg.axis('off')  # no axes, only legend
    
    # Put legend in center of the figure
    legend = ax_leg.legend(
        handles=legend_handles,
        labels=columns,
        loc='center',
        ncol=ncols,
        frameon=False
    )
    
    fig_legend.tight_layout()
    legend_filename = Path(file_path_plot) / "Legend_CO2_distribution.png"
    fig_legend.savefig(legend_filename, dpi=dpi_custom, bbox_inches='tight')
    if show_plot == True:
        plt.show()
    plt.close(fig_legend)
    print(f"Saved legend figure to: {legend_filename}")
    

    
    for week_start in week_starts:
        week_end = week_start + pd.Timedelta(days=6)
    
        # --- Slice the data for that week ---
        data_week = CO2_data.loc[week_start:week_end]
        CF_wind_week = n.generators_t.p_max_pu.loc[week_start:week_end]
    
        # --- Create figure with two subplots ---
        fig, (ax1, ax2) = plt.subplots(
            2, 1,
            figsize=(12, 8),
            gridspec_kw={'height_ratios': [3, 1]},
            sharex=True
        )
    
        # --- Top: stacked area plot ---
        data_week.plot.area(
            ax=ax1,
            linewidth=0.01,
            color=p.color_dict_CO2
        )
        ax1.set_ylabel("CO2 Usage [tCO2/h]")
        ax1.set_title(f"CO2 Consumption {week_start.date()} to {week_end.date()}")
        
        
        # Set y-axis limits
        ax1.set_ylim(ymin_CO2, ymax_CO2)
        ax1.legend(loc='upper left')
        
        # Remove legend from the main plot if present
        if ax1.get_legend() is not None:
            ax1.get_legend().remove()
    
    
        # --- Bottom: wind capacity factor ---
        CF_wind_week.plot(
            ax=ax2,
            color='steelblue',
            linewidth=linewidth_set
        )
        ax2.set_ylabel("Wind CF")
        ax2.set_xlabel("")
        ax2.set_ylim(0, 1)
        ax2.set_title("Wind Capacity Factor")
        
        # REMOVE legend from lower plot (if any)
        if ax2.get_legend() is not None:
            ax2.get_legend().remove()
    
        # Rotate x-axis labels
        plt.xticks(rotation=45)
        plt.tight_layout()
    
        # --- Save figure using title from top subplot ---
        title = ax1.get_title()
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
        filename = safe_title.replace(" ", "_") + ".png"
        if no_title:
            ax1.set_title("")
            ax2.set_title("")
        plt.savefig(file_path_plot / filename, dpi=dpi_custom)
        if show_plot == True:
            plt.show()
        plt.close(fig)  # Close figure to free memory
    
    
    
    
    # --- Resample to yearly totals ---
    CO2_yearly = (pd.DataFrame({'CO2 Storage Discharge': CO2_discharged_t, 
                                'CO2 Direct Consumption': CO2_direct_consumption_t})).resample('YE').sum()
    
    # --- Select the year 2019 ---
    CO2_2019 = CO2_yearly.loc['2019-01-01':'2019-12-31']
    
    # --- Aggregate total per category ---
    values = CO2_2019.sum(axis=0).sort_values(ascending=False)
    
    # --- Compute percentages for labels ---
    percentages = values / values.sum() * 100
    labels = [f"{label} ({pct:.1f}%)" for label, pct in zip(values.index, percentages)]
    
    
    # --- Extract colors for each label safely ---
    colors = [p.color_dict_CO2.get(label, 'gray') for label in values.index]
    
    # --- Plot ---
    plt.figure(figsize=fsize)
    plt.pie(
        values,
        labels=None,  # legend handles labels
        colors=colors,
        startangle=90
    )
    plt.title("Yearly CO2 Use Breakdown (2019)")
    

    plt.tight_layout()
    title = plt.gca().get_title()
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"
    if no_title:
        plt.title("")
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    
    
    #Figure with legends
    plt.figure(figsize=fsize)
    
    wedges, _ = plt.pie(
        values,
        labels=None,   # handled via legend
        colors=colors,
        startangle=90
    )
    
    plt.legend(
        wedges,        # <-- this is critical
        labels,        # your category names
        title="Source (Annual share)",
        loc="center left",
        bbox_to_anchor=(-0.6, 0.5)
    )
    
   
    plt.tight_layout()
    filename = "Annual_CO2_distribution_w_legend.png"
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot == True:
        plt.show()
    plt.close()
    return percentages




def plot_CO2_distribution_with_store_filling_level(show_plot=False):
    ymin_CO2 = -3
    ymax_CO2 = 10

    # --- Totals ---
    p_DOC_vacuum_CO2_total = n.links_t.p0['DOC_vacuum'].sum()
    CO2_stored_total = n.stores_t.p['CO2_stored'][n.stores_t.p['CO2_stored'] > 0].sum()
    CO2_from_store = CO2_stored_total / p_DOC_vacuum_CO2_total

    # --- Time series ---
    CO2_produced_t = n.links_t.p0['DOC_vacuum']
    CO2_discharged_t = n.stores_t.p['CO2_stored'].where(n.stores_t.p['CO2_stored'] >= 0, 0)
    CO2_charged_t = n.stores_t.p['CO2_stored'].where(n.stores_t.p['CO2_stored'] <= 0, 0)
    CO2_direct_consumption_t = CO2_produced_t + CO2_charged_t
    CO2_direct_consumption_t[CO2_direct_consumption_t < 1e-3] = 0

    CO2_store_level = (
        n.stores_t.e['CO2_stored'] /
        n.stores.e_nom_opt['CO2_stored']
    )

    CO2_data = pd.DataFrame({
        'CO2 Storage Discharge': CO2_discharged_t,
        'CO2 Storage Charge': CO2_charged_t,
        'CO2 Direct Consumption': CO2_direct_consumption_t,
    })
    
    


    # --- Monthly averages ---
    CO2_data_monthly_avg = CO2_data.resample('ME').mean()
    CF_wind_monthly_avg = n.generators_t.p_max_pu.resample('ME').mean()
    CO2_storage_level_monthly_avg = CO2_store_level.resample('ME').mean()

    # --- Figure: 3 subplots ---
    fig, (ax1, ax2, ax3) = plt.subplots(
        3, 1,
        figsize=(12, 10),
        gridspec_kw={'height_ratios': [3, 1, 1]},
        sharex=True
    )

    # --- Top: CO2 flows ---
    CO2_data_monthly_avg.plot.area(
        ax=ax1,
        linewidth=0.01,
        color=p.color_dict_CO2
    )
    ax1.set_ylabel("CO2 Usage [tCO2/h]")
    ax1.set_title("Monthly Average CO2 usage")
    ax1.set_ylim(ymin_CO2, ymax_CO2)

    if ax1.get_legend() is not None:
        ax1.get_legend().remove()

    # --- Middle: Wind CF ---
    CF_wind_monthly_avg.plot(
        ax=ax2,
        color='steelblue',
        linewidth=linewidth_set
    )
    ax2.set_ylabel("Wind CF")
    ax2.set_ylim(0, 1)
    ax2.set_title("Monthly Average Wind Capacity Factor")

    if ax2.get_legend() is not None:
        ax2.get_legend().remove()

    # --- Bottom: CO2 Storage Level ---
    CO2_storage_level_monthly_avg.plot(
        ax=ax3,
        color='darkgreen',
        linewidth=linewidth_set
    )
    ax3.set_ylabel("CO₂ Storage Level")
    ax3.set_xlabel("Month")
    ax3.set_ylim(0, 1)
    ax3.set_title("Monthly Average CO₂ Storage Filling Level")

    if ax3.get_legend() is not None:
        ax3.get_legend().remove()

    plt.xticks(rotation=45)
    plt.tight_layout()

    title = ax1.get_title()
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"

    if no_title:
        ax1.set_title("")
        ax2.set_title("")
        ax3.set_title("")

    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot:
        plt.show()
    plt.close()

    # =========================
    # Weekly plots
    # =========================
    for week_start in week_starts:
        week_end = week_start + pd.Timedelta(days=6)

        data_week = CO2_data.loc[week_start:week_end]
        CF_wind_week = n.generators_t.p_max_pu.loc[week_start:week_end]
        CO2_storage_level_week = CO2_store_level.loc[week_start:week_end]

        fig, (ax1, ax2, ax3) = plt.subplots(
            3, 1,
            figsize=(12, 10),
            gridspec_kw={'height_ratios': [3, 1, 1]},
            sharex=True
        )

        data_week.plot.area(
            ax=ax1,
            linewidth=0.01,
            color=p.color_dict_CO2
        )
        ax1.set_ylabel("CO2 Usage [tCO2/h]")
        ax1.set_title(f"CO2 Consumption {week_start.date()} to {week_end.date()}")
        ax1.set_ylim(ymin_CO2, ymax_CO2)

        if ax1.get_legend() is not None:
            ax1.get_legend().remove()

        CF_wind_week.plot(
            ax=ax2,
            color='steelblue',
            linewidth=linewidth_set
        )
        ax2.set_ylabel("Wind CF")
        ax2.set_ylim(0, 1)
        ax2.set_title("Wind Capacity Factor")

        if ax2.get_legend() is not None:
            ax2.get_legend().remove()

        CO2_storage_level_week.plot(
            ax=ax3,
            color='darkgreen',
            linewidth=linewidth_set
        )
        ax3.set_ylabel("CO₂ Storage Level")
        ax3.set_xlabel("Date")
        ax3.set_ylim(0, 1)
        ax3.set_title("CO₂ Storage Filling Level")

        if ax3.get_legend() is not None:
            ax3.get_legend().remove()

        plt.xticks(rotation=45)
        plt.tight_layout()

        title = ax1.get_title()
        safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
        filename = safe_title.replace(" ", "_") + ".png"

        if no_title:
            ax1.set_title("")
            ax2.set_title("")
            ax3.set_title("")

        plt.savefig(file_path_plot / filename, dpi=dpi_custom)
        if show_plot:
            plt.show()
        plt.close(fig)

    return



def plot_capital_cost(show_plot=False):

    # --- Get capital costs from PyPSA ---
    capex = n.statistics.capex()  # Series with MultiIndex (component, carrier, etc.)

    # Group by carrier
    capex_by_carrier = (
        capex
        .groupby(capex.index.get_level_values("carrier"))
        .sum()
        .sort_values(ascending=False)
    )

    # Fractions for labels
    percentages = capex_by_carrier / capex_by_carrier.sum() * 100

    # Pretty labels using p.legend_name_map
    pretty_labels = [
        f"{pretty_name(carrier, p.legend_name_map)} ({pct:.1f}%)"
        for carrier, pct in zip(capex_by_carrier.index, percentages)
    ]

    # Colors remain mapped by original PyPSA carrier names
    colors = [p.color_dict.get(carrier, "gray") for carrier in capex_by_carrier.index]


    # ============================================================
    # PIE CHART WITHOUT LEGEND (saved as first figure)
    # ============================================================
    plt.figure(figsize=fsize)
    plt.pie(
        capex_by_carrier,
        labels=None,   # legend handled separately
        colors=colors,
        startangle=140
    )
    plt.title("Capital Cost Breakdown")

    plt.tight_layout()

    # Safe filename
    title = plt.gca().get_title()
    safe_title = re.sub(r'[<>:"/\\|?*]', '_', title)
    filename = safe_title.replace(" ", "_") + ".png"

    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot:
        plt.show()
    plt.close()


    # ============================================================
    # PIE CHART + LEGEND FIGURE
    # ============================================================
    plt.figure(figsize=fsize)

    wedges, _ = plt.pie(
        percentages,
        labels=None,
        colors=colors,
        startangle=90
    )

    plt.legend(
        wedges,
        pretty_labels,              #  using pretty names
        title="Technology (CapEx share)",
        loc="center left",
        bbox_to_anchor=(-0.7, 0.5)
    )

    plt.tight_layout()
    legend_filename_pie = "capex_w_legend.png"
    plt.savefig(file_path_plot / legend_filename_pie, dpi=dpi_custom, bbox_inches='tight')
    if show_plot:
        plt.show()
    plt.close()


    # ============================================================
    # SEPARATE LEGEND-ONLY FIGURE
    # ============================================================

    legend_handles = [
        Patch(facecolor=col, edgecolor='none', label=label)
        for col, label in zip(colors, pretty_labels)
    ]

    ncols = 3
    rows = (len(legend_handles) + ncols - 1) // ncols

    fig_legend = plt.figure(figsize=(8, max(1.8, 0.5 * rows)))
    ax_leg = fig_legend.add_subplot(111)
    ax_leg.axis("off")

    ax_leg.legend(
        handles=legend_handles,
        labels=pretty_labels,
        loc="center",
        ncol=ncols,
        frameon=False
    )

    fig_legend.tight_layout()

    legend_filename = Path(file_path_plot) / (safe_title.replace(" ", "_") + "_LEGEND.png")
    fig_legend.savefig(legend_filename, dpi=dpi_custom, bbox_inches='tight')
    if show_plot:
        plt.show()
    plt.close(fig_legend)


    # --- Print outputs ---
    print("Saved main pie chart to:", file_path_plot / filename)
    print("Saved pie-with-legend to:", file_path_plot / legend_filename_pie)
    print("Saved standalone legend to:", legend_filename)
    
    return percentages






def plot_methanol_cost_breakdown(show_plot=False):

    capex = n.statistics.capex()
    opex = n.statistics.opex()
    
    cost_cap_op = capex.add(opex, fill_value=0)
    
    
    MeOH_lhv = p.MeOH_lhv # MWh/tonne
    
    
    prod_MeOH = n.loads_t.p['MeOH_demand'].sum()/MeOH_lhv #tonne
    
    
    meoh_cost_per_tech = cost_cap_op/prod_MeOH
    
    
    
    # --------------------------------------------------
    # INPUTS
    # --------------------------------------------------
    
    
    default_color = "#7f7f7f"
    
    # --------------------------------------------------
    # DATA
    # --------------------------------------------------
    
    meoh_cost_per_tech = (cost_cap_op / prod_MeOH)/1000   # €/kg
    
    labels = meoh_cost_per_tech.index.tolist()
    values = meoh_cost_per_tech.values
    
    # True waterfall baseline
    running = np.cumsum(values) - values
    
    # --------------------------------------------------
    # PLOT
    # --------------------------------------------------
    
    fig, ax = plt.subplots(figsize=(16, 10))
    
    label_offset = 0.03 * np.max(np.abs(values))
    
    for i, (label, value, bottom) in enumerate(zip(labels, values, running)):
    
        # ✅ FIX: extract carrier name if index is a tuple
        if isinstance(label, tuple):
            tech = label[1]
        else:
            tech = label
    
        color = p.color_dict.get(tech, default_color)
    
        ax.bar(
            i,
            value,
            bottom=bottom,
            color=color,
            edgecolor="black",
            width=0.8
        )
    
        ax.text(
            i,
            bottom + value + label_offset if value >= 0 else bottom - label_offset,
            f"{value:.3f}",
            ha="center",
            va="bottom" if value >= 0 else "top",
            fontsize=14,
            fontweight="bold",
            rotation=90
        )
    
    # --------------------------------------------------
    # FINAL TOTAL BAR
    # --------------------------------------------------
    
    total_lcom = values.sum()
    
    ax.bar(
        len(labels),
        total_lcom,
        color="red",
        edgecolor="black",
        width=0.8
    )
    
    ax.text(
        len(labels),
        total_lcom + 0.03 * total_lcom,
        f"{total_lcom:.3f}",
        ha="center",
        va="bottom",
        fontsize=15,
        fontweight="bold",
        rotation=90
    )
    
    # --------------------------------------------------
    # FORMATTING + HEADSPACE
    # --------------------------------------------------
    
    ax.set_ylabel("Levelized Cost of Methanol [€/kg]", fontsize=24)
    #ax.set_title("Methanol Cost Breakdown", fontsize=20)
    
    ax.set_xticks(range(len(labels) + 1))
    ax.set_xticklabels(
        [str(l) for l in labels] + ["Total LCOM"],
        rotation=45,
        ha="right",
        fontsize=14
    )
    
    ymax = total_lcom * 1.2
    ax.set_ylim(bottom=min(0, running.min()), top=ymax)
    
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    
    plt.tight_layout()
    
    filename = "methanol_cost_breakdown.png"
    
    
    
    plt.savefig(file_path_plot / filename, dpi=dpi_custom)
    if show_plot:
        plt.show()
    plt.close(fig)
    return meoh_cost_per_tech


def cal_LCoM_with_reduction():
    """
    Calculates LCoM if the reductions from digdaya was applied

    Returns
    -------
    LCoM_reduced : float
        DESCRIPTION.

    """
    meoh_cost_per_tech = plot_methanol_cost_breakdown(show_plot=False)
    meoh_cost_per_tech = meoh_cost_per_tech.droplevel(0)
    share_reduced = np.mean([455, 491]) / np.mean([1700, 1870])
    meoh_cost_DOC_total = meoh_cost_per_tech['DOC_vacuum'] + meoh_cost_per_tech['DOC_EC']
    meoh_cost_DOC_total_reduction = meoh_cost_DOC_total * (1-share_reduced)
    LCoM_reduced = meoh_cost_per_tech.sum()-meoh_cost_DOC_total_reduction
    return LCoM_reduced
    


def abatement_cost():
    
    LCoM_reduced = (cal_LCoM_with_reduction()*1000)/p.MeOH_lhv
    
    HFO_CO2_emission_tfuel = 3.11 # tCO2/tfuel https://www.engineeringtoolbox.com/co2-emission-fuels-d_1085.html 
    HFO_LHV = 10.83 # MWh/tfuel https://www.engineeringtoolbox.com/fuels-higher-calorific-values-d_169.html
    HFO_CO2_emission_MWh = HFO_CO2_emission_tfuel/HFO_LHV
    HFO_2024_price_tfuel = 554.50 * 0.91 # €/tfuel https://shipandbunker.com/prices/emea/nwe/be-anr-antwerp
    HFO_2024_price_MWh = HFO_2024_price_tfuel/HFO_LHV
    MeOH_cost_EUR_MWh = (n.statistics.capex(aggregate_groups='sum').sum()+n.statistics.opex(aggregate_groups='sum').sum())/n.loads_t.p['MeOH_demand'].sum()
    abate_dict = {
        "additional": MeOH_cost_EUR_MWh / HFO_CO2_emission_MWh,
        "assume_price": (MeOH_cost_EUR_MWh - HFO_2024_price_MWh) / HFO_CO2_emission_MWh,
        "additional_reduced": LCoM_reduced / HFO_CO2_emission_MWh,
        "assume_price_reduced": (LCoM_reduced - HFO_2024_price_MWh) / HFO_CO2_emission_MWh,
    }
    return abate_dict

    
    
    
    
    
    
    
    
    
    





#%%%
if load_sensitivity_analysis == True:
    
    
    ''' ---   Sensitivity analysis load   ---   '''
    
    output_dir = 'outputs/sensitivity_analysis/sens_results'
    
    file_path_plot_sens = base_dir / "outputs" / "sensitivity_analysis" / "plots" 
    os.makedirs(file_path_plot_sens, exist_ok=True)
    
    
    # The different sensitivity analysis:
    paths_all = {
        #'path_cost_links': f"{p.country}_{'Sensitivity_Analysis_on_Methanol_Cost_Links_Capital_Cost'}",
        #'path_E': f"{p.country}_{'Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption'}",
        #'path_capacity': f"{p.country}_{'Sensitivity_Analysis_on_Methanol_Cost_Store_capacity'}",
        #'path_cost_store': f"{p.country}_{'Sensitivity_Analysis_on_Methanol_Cost_Store_and_Generator_Capital_Cost'}"
        
        #Every thing
        'path_E': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        'path_cost_links': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Links_Capital_Cost',
        'path_cost_store':'DNK_Sensitivity_Analysis_on_Methanol_Cost_Store_and_Generator_Capital_Cost',
        'path_capacity' : 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Store_Capacity',
        'path_E_weather_year': 'DNK_weather_year_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        'path_E_no_ramp_lim': 'DNK_no_ramp_lim_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        'path_E_no_mpl': 'DNK_no_mpl_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        
        
        #Subset
        #'path_E': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        #'path_cost_links': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Links_Capital_Cost',
        #'path_cost_store':'DNK_Sensitivity_Analysis_on_Methanol_Cost_Store_and_Generator_Capital_Cost',
        #'path_capacity' : 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Store_Capacity',

        
        
    }
        
    
    paths_mpl = {
        'path_E': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        'path_E_no_mpl': 'DNK_no_mpl_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        
    }
    
    paths_cost_energy = {
        'path_E': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        'path_cost_links': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Links_Capital_Cost',
        'path_cost_store':'DNK_Sensitivity_Analysis_on_Methanol_Cost_Store_and_Generator_Capital_Cost', 
    }
    
    
    paths_weather = {
        'path_E': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        'path_E_weather_year': 'DNK_weather_year_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
    }
    
    
    paths_to_include = 'all'
    
    if paths_to_include == 'cost_energy':
        paths = paths_cost_energy
    elif paths_to_include == 'weather':
        paths = paths_weather
    elif paths_to_include == 'all':
        paths = paths_all
    elif paths_to_include == 'mpl':
        paths = paths_mpl
    

    """
    #Select the sensitivity analysis
    path_sens = paths['path_E']
    
    file_path_sensitivity = os.path.join(output_dir, path_sens)
    # Load df
    sensitivity_df = pd.read_pickle(f'{file_path_sensitivity}.pkl')
    """

    # Make a dataframe for all the sensitivity analysis 
    
    all_dfs = []
    
    for key, filename in paths.items():
        file_path_sensitivity = os.path.join(output_dir, filename)
        df = pd.read_pickle(f"{file_path_sensitivity}.pkl")
        
        # Add a column so we know which analysis it belongs to
        df["analysis_type"] = key
        
        all_dfs.append(df)
    
    # Combine all into one DataFrame
    combined_df = pd.concat(all_dfs, ignore_index=True)
    
    
    sens_plot_df = combined_df
    
        
    if paths_to_include == 'weather' or 'mpl':
        sens_plot_df = sens_plot_df[
            (sens_plot_df.index == 0) |
            (sens_plot_df['analysis_type'] != 'path_E')
        ].reset_index(drop=True)

        
    
    
    installed_cap_sensitivity = sens_plot_df[['p_nom_H2_electrolysis_MW_H2','p_nom_MeOH_MW_MeOH', 'p_nom_DOC_vacuum_tCO2_h', 'p_nom_DOC_EC_tCO2_h' , 'p_nom_H2_compressor_MW_H2', 'p_nom_battery_charger_MW_e','p_nom_CO2_liquefaction_MW_e', 'p_nom_wind_MW_e' ]]
    installed_cap_sensitivity_base = installed_cap_sensitivity.loc[0]
    
    
    sens_summary = sens_plot_df[['cost_MeOH', 'technology', 'param_value', 'analysis_type', 'p_nom_H2_electrolysis_MW_H2','p_nom_MeOH_MW_MeOH', 'p_nom_DOC_vacuum_tCO2_h', 'p_nom_DOC_EC_tCO2_h', 'p_nom_H2_compressor_MW_H2', 'p_nom_battery_charger_MW_e','p_nom_CO2_liquefaction_MW_e', 'p_nom_wind_MW_e' ]]
    
    
    cols = [
        'p_nom_H2_electrolysis_MW_H2',
        'p_nom_MeOH_MW_MeOH',
        'p_nom_DOC_vacuum_tCO2_h',
        'p_nom_DOC_EC_tCO2_h',
        'p_nom_H2_compressor_MW_H2',
        'p_nom_battery_charger_MW_e',
        'p_nom_CO2_liquefaction_MW_e',
        'p_nom_wind_MW_e'
    ]
    
    # Copy to avoid modifying original DataFrame
    #sens_summary_pct = sens_summary.copy()
    sens_summary_pct = combined_df[['cost_MeOH', 'technology', 'param_value', 'analysis_type', 'p_nom_H2_electrolysis_MW_H2','p_nom_MeOH_MW_MeOH', 'p_nom_DOC_vacuum_tCO2_h', 'p_nom_DOC_EC_tCO2_h', 'p_nom_H2_compressor_MW_H2', 'p_nom_battery_charger_MW_e','p_nom_CO2_liquefaction_MW_e', 'p_nom_wind_MW_e' ]]
    
    
    # Calculate percentage change relative to row 0
    sens_summary_pct[cols] = (
        sens_summary[cols]
        .div(sens_summary.loc[0, cols])
        .sub(1)
        .mul(100)
    )

     
    
    
    cols = ['cost_MeOH', 'p_nom_H2_electrolysis_MW_H2', 'p_nom_MeOH_MW_MeOH',
        'p_nom_DOC_vacuum_tCO2_h', 'p_nom_DOC_EC_tCO2_h', 'p_nom_H2_compressor_MW_H2',
        'p_nom_battery_charger_MW_e', 'p_nom_CO2_liquefaction_MW_e', 'p_nom_wind_MW_e']

    base = combined_df.loc[0, cols]
    
    #mask = combined_df['analysis_type'].isin(['path_E', 'path_cost_links'])
    #mask = combined_df['analysis_type'].isin(['path_E_no_mpl'])
    mask = combined_df['analysis_type'].isin(['path_E_weather_year'])
    
    
    sens_summary_pct = (
        combined_df.loc[mask | (combined_df.index == 0),
                        ['technology', 'param_value', 'analysis_type'] + cols]
        .copy()
    )
    
    # Percentage change relative to the base case (row 0)
    sens_summary_pct[cols] = (
        sens_summary_pct[cols]
        .div(base.replace(0, np.nan))   # avoid inf where base = 0
        .sub(1)
        .mul(100)
    )
    
        
    rows_largest_change = {
        col: sens_summary_pct.loc[sens_summary_pct[col].abs().idxmax()]
        for col in cols
    }

    
    largest_change_df = (
        pd.DataFrame(rows_largest_change)
        .T
        .reset_index()
        .rename(columns={'index': 'component'})
    )
    
    
        
    change_values_df = largest_change_df[
        ['component']
    ].assign(
        change_value_pct=[
            largest_change_df.loc[i, comp]
            for i, comp in enumerate(largest_change_df['component'])
        ]
    )

    change_values_df = change_values_df.set_index('component')

    """ Store changes """    
    
    # Expand stores into columns
    stores_df = sens_plot_df['e_nom_stores'].apply(pd.Series)
    
    
    
    # Base case (row 0)
    stores_base = stores_df.loc[0]
    
    # Combine metadata + stores
    sens_summary_stores = pd.concat(
        [
            sens_plot_df[['cost_MeOH', 'technology', 'param_value', 'analysis_type']],
            stores_df
        ],
        axis=1
    )
    
    store_cols = stores_df.columns.tolist()    
    
    sens_summary_pct_stores = sens_summary_stores.copy()
    
    sens_summary_pct_stores[store_cols] = (
        sens_summary_stores[store_cols]
        .div(sens_summary_stores.loc[0, store_cols])
        .sub(1)
        .mul(100)
    )
        
    
    
    rows_largest_change_stores = {
    col: sens_summary_pct_stores.loc[
        sens_summary_pct_stores[col].abs().idxmax()
    ]
    for col in store_cols
}
    
    largest_change_df_stores = (
    pd.DataFrame(rows_largest_change_stores)
    .T
    .reset_index()
    .rename(columns={'index': 'store'})
)
    
    change_values_df_stores = (
    largest_change_df_stores[['store']]
    .assign(
        change_value_pct=[
            largest_change_df_stores.loc[i, store]
            for i, store in enumerate(largest_change_df_stores['store'])
        ]
    )
)
    
    change_values_df_stores = change_values_df_stores.set_index('store')
    
    
    
    
    pct_change = (
        installed_cap_sensitivity
        .subtract(installed_cap_sensitivity_base, axis=1)
        .divide(installed_cap_sensitivity_base, axis=1)
        * 100
    )
    
    
    pct_percentile = pct_change.quantile([0.05, 0.95])
    max_pct_change = pct_change.max(axis=0)
    
    
    
    
    installed_cap_stores_sensitivity = (
        sens_plot_df['e_nom_stores']
        .apply(pd.Series)
    )
    
    installed_cap_stores_sensitivity_base = installed_cap_stores_sensitivity.loc[0]
    
    pct_change_stores = (
        installed_cap_stores_sensitivity
        .subtract(installed_cap_stores_sensitivity_base, axis=1)
        .divide(installed_cap_stores_sensitivity_base, axis=1)
        * 100
    )
    
    
    pct_percentile_stores = pct_change_stores.quantile([0.05, 0.95])
    max_pct_change_stores = pct_change_stores.max(axis=0)
    
    
    meta_cols = ['technology', 'param_value', 'analysis_type']

    # Expand stores into columns, keeping the scenario info
    stores_df = (
        combined_df[meta_cols]
        .join(combined_df['e_nom_stores'].apply(pd.Series))
    )
    store_cols = [c for c in stores_df.columns if c not in meta_cols]
    
    base_st = stores_df.loc[0, store_cols].astype(float)
    
    mask = combined_df['analysis_type'].isin(['path_E', 'path_cost_links','path_cost_store'])
    stores_pct = stores_df.loc[mask | (stores_df.index == 0)].copy()
    
    # Percentage change relative to the base case (row 0)
    stores_pct[store_cols] = (
        stores_pct[store_cols]
        .astype(float)
        .div(base_st.replace(0, np.nan))   # NaN where a store is 0 in the base case
        .sub(1)
        .mul(100)
    )
    

    
    
    

def plot_tornado(sens_plot_df,
                 value_col='cost_MeOH',
                 param_prefix='sens_',
                 tech_col='technology',
                 param_value_col='param_value',
                 min_rows_to_plot=1,
                 top_n=10,
                 figsize=(12, None),
                 show_plot=False,
                 include_title=False):

    # -------- 1) Basic checks --------
    if value_col not in sens_plot_df.columns:
        raise ValueError(f"Missing required result column: '{value_col}'")

    param_cols = [
        c for c in sens_plot_df.columns
        if c.startswith(param_prefix) and sens_plot_df[c].notna().any()
    ]
    if not param_cols:
        raise ValueError(f"No parameter columns found with prefix '{param_prefix}'")

    tornado_data = []

    # -------- 2) Build tornado data --------
    for param in param_cols:
        subset = sens_plot_df[~sens_plot_df[param].isna()].copy()
        if subset.empty:
            continue

        if tech_col in subset.columns:
            groups = subset.groupby(tech_col)
        else:
            groups = [(None, subset)]

        for tech, group in groups:
            # baseline
            base_cost = None
            if param_value_col in group.columns:
                base_rows = group[np.isclose(group[param_value_col].astype(float), 1.0, atol=1e-9)]
                if not base_rows.empty:
                    base_cost = base_rows[value_col].mean()

            if base_cost is None or np.isnan(base_cost):
                base_cost = group[value_col].mean()
                warnings.warn(
                    f"No baseline (param_value==1) for '{param}' "
                    f"{'in tech '+str(tech) if tech is not None else ''}. Using group mean."
                )

            deltas = group[value_col] - base_cost

            low_dev  = deltas[deltas < 0].min() if (deltas < 0).any() else 0.0
            high_dev = deltas[deltas > 0].max() if (deltas > 0).any() else 0.0

            tornado_data.append({
                "parameter": param.replace(param_prefix, ""),
                "technology": tech,
                "low_dev": float(low_dev),
                "high_dev": float(high_dev),
                "impact": float(max(abs(low_dev), abs(high_dev)))
            })

    if not tornado_data:
        raise RuntimeError("No data found to build tornado plot (tornado_data empty).")

    import pandas as pd
    tornado_df = pd.DataFrame(tornado_data)
    
    
 # -------- Convert €/tonne → €/kg --------
    tornado_df["low_dev"]  /= 1000
    tornado_df["high_dev"] /= 1000
    tornado_df["impact"]   /= 1000


    # -------- 3) Build CLEAN labels --------
    def clean_label(param: str) -> str:
     # Prefix mapping
     mapping = {
         "E": "Energy Input",
         "cost": "Cost",
         "capacity": "Storage Capacity"
     }
 
     for key, value in mapping.items():
         if param == key:
             # Exact match
             label = value
             break
         elif param.startswith(key + "_"):
             # Prefix match: keep rest of string
             rest = param[len(key):]  # includes the underscore
             label = value + rest
             break
     else:
         # No mapping applied
         label = param
 
     # Replace underscores with spaces
     label = label.replace("_", " ")
 
     return label

    # apply consistently
    tornado_df['label'] = tornado_df['parameter'].apply(clean_label)

    # -------- 4) Sort & take top N --------
    tornado_df = tornado_df.sort_values('impact', ascending=False).reset_index(drop=True)

    if len(tornado_df) < min_rows_to_plot:
        raise RuntimeError("Not enough rows to plot after filtering.")

    tornado_df = tornado_df.head(top_n)

    # -------- 5) Plot --------
    n = len(tornado_df)
    height = figsize[1] if figsize[1] is not None else max(4, 0.6 * n)
    fig, ax = plt.subplots(figsize=(figsize[0], height))
    

    y = np.arange(n)
    max_dev = max(tornado_df[['low_dev', 'high_dev']].abs().max().max(), 1e-6)
    offset = 0.001  # text offset in data units

    for i, row in tornado_df.iterrows():
        low = row['low_dev']
        high = row['high_dev']

        # left bar
        if low < 0:
            ax.barh(y[i], width=abs(low), left=low, height=0.6, color='green')
            ax.text(low - offset, y[i], f"{low:+.3f}", va='center', ha='right')
        elif low > 0:
            ax.barh(y[i], width=low, left=0, height=0.6, color='red')
            ax.text(low + offset, y[i], f"{low:+.3f}", va='center', ha='left')

        # right bar
        if high > 0:
            ax.barh(y[i], width=high, left=0, height=0.6, color='red')
            ax.text(high + offset, y[i], f"{high:+.3f}", va='center', ha='left')
        elif high < 0:
            ax.barh(y[i], width=abs(high), left=high, height=0.6, color='green')
            ax.text(high - offset, y[i], f"{high:+.3f}", va='center', ha='right')

    plot_title = "Sensitivity of Methanol Cost"
    ax.set_yticks(y)
    ax.set_yticklabels(tornado_df['label'])
    ax.invert_yaxis()
    ax.axvline(0, color='black', lw=1, zorder=0)

    ax.set_xlabel("Change in Methanol Cost [€/kg$_{MeOH}$]")
    if include_title:
        ax.set_title(plot_title)

    lim = max(abs(tornado_df['low_dev']).max(), abs(tornado_df['high_dev']).max())
    lim *= 1.5
    ax.set_xlim(-lim, lim)

    ax2 = ax.twinx()
    ax2.set_ylim(ax.get_ylim())
    ax2.spines['left'].set_position(('data', 0))
    ax2.spines['left'].set_linewidth(1)
    ax2.spines['left'].set_color('black')
    ax2.yaxis.set_visible(False)
    ax2.spines['right'].set_visible(False)
    ax2.spines['top'].set_visible(False)

    ax.grid(axis='x', linestyle='--', linewidth=0.5, alpha=0.6)

    plt.tight_layout()
    plt.savefig(file_path_plot_sens / 'sens', dpi=dpi_custom)
    if show_plot:
        plt.show()
    plt.close()

    return fig, ax



def plot_tornado_new(
    sens_plot_df,
    value_col="cost_MeOH",
    param_prefix="sens_",
    tech_col="technology",
    min_rows_to_plot=1,
    top_n=10,
    figsize=(12, None),
    show_plot=False,
    include_title=False,
):
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    import warnings

    # -------- 1) Basic checks --------
    if value_col not in sens_plot_df.columns:
        raise ValueError(f"Missing required result column: '{value_col}'")

    required_cols = ["analysis_type", "sens_E_DOC_EC"]
    missing = [c for c in required_cols if c not in sens_plot_df.columns]
    if missing:
        raise ValueError(f"Missing required columns for baseline definition: {missing}")

    param_cols = [
        c for c in sens_plot_df.columns
        if c.startswith(param_prefix) and sens_plot_df[c].notna().any()
    ]
    if not param_cols:
        raise ValueError(f"No parameter columns found with prefix '{param_prefix}'")

    # -------- 2) GLOBAL BASELINE (shared) --------
    base_mask = (
        (sens_plot_df["analysis_type"] == "path_E") &
        (sens_plot_df["sens_E_DOC_EC"] == 1)
    )
    base_rows = sens_plot_df.loc[base_mask]

    if base_rows.empty:
        raise RuntimeError(
            "No baseline row found "
            "(analysis_type == 'path_E' & sens_E_DOC_EC == 1)."
        )

    if len(base_rows) > 1:
        warnings.warn("Multiple baseline rows found. Using mean baseline value.")

    base_cost = base_rows[value_col].mean()

    # -------- 3) Build tornado data (separated by analysis_type) --------
    tornado_data = []
    delta_rows = []

    for analysis_type, df_a in sens_plot_df.groupby("analysis_type"):

        for param in param_cols:
            param_subset = df_a[~df_a[param].isna()].copy()
            if param_subset.empty:
                continue

            if tech_col in param_subset.columns:
                groups = param_subset.groupby(tech_col)
            else:
                groups = [(None, param_subset)]

            for tech, group in groups:

                # ---- store ALL deltas ----
                for idx, val in group[value_col].items():
                    delta_rows.append({
                        "analysis_type": analysis_type,
                        "parameter": param.replace(param_prefix, ""),
                        "technology": tech,
                        "row_index": idx,
                        "value": float(val),
                        "base_cost": float(base_cost),
                        "delta": float(val - base_cost),
                    })

                # ---- envelope (no mixing across analysis types) ----
                deltas = group[value_col] - base_cost
                low_dev  = deltas[deltas < 0].min() if (deltas < 0).any() else 0.0
                high_dev = deltas[deltas > 0].max() if (deltas > 0).any() else 0.0

                tornado_data.append({
                    "analysis_type": analysis_type,
                    "parameter": param.replace(param_prefix, ""),
                    "technology": tech,
                    "low_dev": float(low_dev),
                    "high_dev": float(high_dev),
                    "impact": float(max(abs(low_dev), abs(high_dev))),
                })

    if not tornado_data:
        raise RuntimeError("No data found to build tornado plot.")

    tornado_df = pd.DataFrame(tornado_data)
    delta_df = pd.DataFrame(delta_rows)

    # -------- 4) €/t → €/kg --------
    tornado_df[["low_dev", "high_dev", "impact"]] /= 1000
    delta_df[["value", "base_cost", "delta"]] /= 1000

    # -------- 5) Label helpers --------
    def clean_label(param: str) -> str:
        mapping = {
            "E": "Energy Input",
            "cost": "Cost",
            "capacity": "Storage Capacity",
        }
        for key, value in mapping.items():
            if param == key:
                label = value
                break
            elif param.startswith(key + "_"):
                label = value + param[len(key):]
                break
        else:
            label = param
        return label.replace("_", " ")

    def analysis_type_only_label(analysis_type: str):
        at = analysis_type.lower()
        if "weather_year" in at:
            return "Weather Year"
        elif "no_mpl" in at:
            return "No min. Part Load"
        elif "no_ramp_lim" in at:
            return "No Ramp Lim."
        else:
            return None

    def full_label(row):
        at_label = analysis_type_only_label(row["analysis_type"])
        if at_label is not None:
            return at_label           # ONLY analysis_type label
        return clean_label(row["parameter"])

    tornado_df["label"] = tornado_df.apply(full_label, axis=1)

    # -------- 6) Sort & select top N --------
    tornado_df = tornado_df.sort_values("impact", ascending=False).reset_index(drop=True)

    if len(tornado_df) < min_rows_to_plot:
        raise RuntimeError("Not enough rows to plot after filtering.")

    tornado_df = tornado_df.head(top_n)

    # -------- 7) Plot --------
    n = len(tornado_df)
    height = figsize[1] if figsize[1] is not None else max(4, 0.6 * n)

    fig, ax = plt.subplots(figsize=(figsize[0], height))
    y = np.arange(n)
    offset = 0.001

    for i, row in tornado_df.iterrows():
        low = row["low_dev"]
        high = row["high_dev"]

        if low < 0:
            ax.barh(y[i], abs(low), left=low, height=0.6, color="green")
            ax.text(low - offset, y[i], f"{low:+.3f}", va="center", ha="right")

        if high > 0:
            ax.barh(y[i], high, left=0, height=0.6, color="red")
            ax.text(high + offset, y[i], f"{high:+.3f}", va="center", ha="left")

    ax.set_yticks(y)
    ax.set_yticklabels(tornado_df["label"])
    ax.invert_yaxis()
    ax.axvline(0, color="black", lw=1)
    ax.set_xlabel("Change in Methanol Cost [€/kg$_{MeOH}$]")

    if include_title:
        ax.set_title("Sensitivity of Methanol Cost")

    lim = max(
        abs(tornado_df["low_dev"]).max(),
        abs(tornado_df["high_dev"]).max(),
    ) * 1.5

    ax.set_xlim(-lim, lim)
    ax.grid(axis="x", linestyle="--", linewidth=0.5, alpha=0.6)

    plt.tight_layout()
    plt.savefig(file_path_plot_sens / 'sens', dpi=dpi_custom)
    if show_plot:
        plt.show()
    plt.close()

    return fig, ax, tornado_df, delta_df



def plot_tornado_old(sens_plot_df,
                 value_col='cost_MeOH',
                 param_prefix='sens_',
                 tech_col='technology',
                 param_value_col='param_value',
                 min_rows_to_plot=1,
                 figsize=(8, None)):
    """
    Robust tornado plot for sensitivity results.
    Expects sens_plot_df to contain:
      - a numeric column with results (default 'cost_MeOH')
      - parameter indicator columns that start with param_prefix (e.g. 'sens_...')
      - param_value_col (optional) that holds the value tested (baseline usually == 1)
      - optional technology column to group by (if absent, will aggregate)
    Returns (fig, ax).
    """
    # 1) Basic checks
    if value_col not in sens_plot_df.columns:
        raise ValueError(f"Missing required result column: '{value_col}'")

    # find parameter columns that actually have any non-NA entries
    param_cols = [c for c in sens_plot_df.columns if c.startswith(param_prefix) and sens_plot_df[c].notna().any()]
    if not param_cols:
        raise ValueError(f"No parameter columns found with prefix '{param_prefix}'")

    tornado_data = []
    for param in param_cols:
        subset = sens_plot_df[~sens_plot_df[param].isna()].copy()
        if subset.empty:
            continue

        # group by technology if present, else treat entire subset as one group
        if tech_col in subset.columns:
            groups = subset.groupby(tech_col)
        else:
            groups = [(None, subset)]

        for tech, group in groups:
            # attempt to find baseline rows where param_value == 1 (use isclose for floats)
            base_cost = None
            if param_value_col in group.columns:
                base_rows = group[np.isclose(group[param_value_col].astype(float), 1.0, atol=1e-9)]
                if not base_rows.empty:
                    base_cost = base_rows[value_col].mean()

            # fallback: if no baseline row, use group mean but warn
            if base_cost is None or np.isnan(base_cost):
                base_cost = group[value_col].mean()
                warnings.warn(
                    f"No baseline (param_value==1) for '{param}' "
                    f"{'in tech '+str(tech) if tech is not None else ''}. Using group mean as baseline."
                )

            low_dev = group[value_col].min() - base_cost
            high_dev = group[value_col].max() - base_cost

            tornado_data.append({
                "parameter": param.replace(param_prefix, ""),
                "technology": tech,
                "low_dev": float(low_dev),
                "high_dev": float(high_dev),
                "impact": float(max(abs(low_dev), abs(high_dev)))
            })

    if not tornado_data:
        raise RuntimeError("No data found to build tornado plot (tornado_data empty).")

    import pandas as pd
    tornado_df = pd.DataFrame(tornado_data)

    # Build labels (including tech if present)
    if 'technology' in tornado_df.columns and tornado_df['technology'].notna().any():
        tornado_df['label'] = tornado_df.apply(
            lambda r: f"{r['parameter']} ({r['technology']})" if pd.notna(r['technology']) else r['parameter'],
            axis=1
        )
    else:
        tornado_df['label'] = tornado_df['parameter']

    # Sort by impact (largest first) so strongest sensitivities appear at top
    tornado_df = tornado_df.sort_values('impact', ascending=False).reset_index(drop=True)

    # Optionally limit to top-N parameters (you can change or remove)
    if len(tornado_df) < min_rows_to_plot:
        raise RuntimeError("Not enough rows to plot after filtering.")
    
    # Plot
    n = len(tornado_df)
    # set figure height dynamically if not provided
    height = figsize[1] if figsize[1] is not None else max(4, 0.4 * n)
    fig, ax = plt.subplots(figsize=(figsize[0], height))

    y = np.arange(n)
    # offset for text labels
    max_dev = max(tornado_df[['low_dev', 'high_dev']].abs().max().max(), 1e-6)
    offset = max_dev * 0.02

    for i, row in tornado_df.iterrows():
        low = row['low_dev']
        high = row['high_dev']

        # negative (left) bar from low -> 0
        if low < 0:
            ax.barh(y[i], width=abs(low), left=low, height=0.6, color='green')
            ax.text(low - offset, y[i], f"{low:+.1f}", va='center', ha='right')
        elif low > 0:
            # unusual case: low positive (both low & high > 0) - draw it to the right
            ax.barh(y[i], width=low, left=0, height=0.6, color='red')
            ax.text(low + offset, y[i], f"{low:+.1f}", va='center', ha='left')

        # positive (right) bar from 0 -> high
        if high > 0:
            ax.barh(y[i], width=high, left=0, height=0.6, color='red')
            ax.text(high + offset, y[i], f"{high:+.1f}", va='center', ha='left')
        elif high < 0:
            ax.barh(y[i], width=abs(high), left=high, height=0.6, color='green')
            ax.text(high - offset, y[i], f"{high:+.1f}", va='center', ha='right')

    ax.set_yticks(y)
    ax.set_yticklabels(tornado_df['label'])
    ax.invert_yaxis()  # <-- highest impact on top
    ax.axvline(0, color='black', lw=1)
    ax.set_xlabel("Change in Methanol Cost [€/tonne]")
    ax.set_title("Tornado Plot – Sensitivity of Methanol Cost")
    ax.set_xlim(-max_dev * 1.3, max_dev * 1.3)
    ax.grid(axis='x', linestyle='--', linewidth=0.5, alpha=0.6)
    plt.tight_layout()
    return fig, ax




def plot_sankey_diagram(n):
    
    import plotly.graph_objects as go
    from plotly.offline import plot
    
    # --- Energy Calculations ---
    offshore_energy = n.generators_t.p.sum()
    
    DOC_EC_energy = n.links_t.p0['DOC_EC'].sum()
    DOC_vacuum_energy = n.links_t.p3['DOC_vacuum'].sum()
    DOC_energy_total = DOC_EC_energy + DOC_vacuum_energy
    
    battery_charge = n.links_t.p0['battery_charger'].sum()
    battery_discharge = n.links_t.p0['battery_discharger'].sum()
    
    electricity_direct = offshore_energy - battery_charge
    
    methanol_plant_energy = n.links_t.p2['MeOH_plant'].sum()
    H2_electrolysis = n.links_t.p0['H2_electrolysis'].sum()
    H2_compression = n.links_t.p2['H2_compressor'].sum()
    H2_total = H2_electrolysis + H2_compression
    
    # --- Sankey Diagram Setup ---
    labels = [
        "offshore",         # 0
        "CC",               # 1
        "DOC_EC",           # 2
        "DOC_vacuum",       # 3
        "battery",          # 4
        "electricity",      # 5
        "H2",               # 6
        "H2 Electrolysis",  # 7
        "H2 Compressor",    # 8
        "Methanol plant"    # 9
    ]
    
    x_coords = [0.0, 0.6, 0.95, 0.95, 0.15, 0.2, 0.6, 0.95, 0.95, 0.95]
    y_coords = [0.35, 0.1, 0.1, 0.3, 0.95, 0.35, 0.6, 0.60, 0.80, 0.95]
    
    sources = [0, 0, 4, 5, 1, 1, 5, 6, 6, 5]
    targets = [4, 5, 5, 1, 2, 3, 6, 7, 8, 9]
    values = [
        battery_charge,
        electricity_direct,
        battery_discharge,
        DOC_energy_total,
        DOC_EC_energy,
        DOC_vacuum_energy,
        H2_total,
        H2_electrolysis,
        H2_compression,
        methanol_plant_energy
    ]
    
    fig = go.Figure(data=[go.Sankey(
        arrangement="snap",
        node=dict(
            pad=20,
            thickness=20,
            line=dict(color="black", width=0.5),
            label=labels,
            color="blue",
            x=x_coords,
            y=y_coords
        ),
        link=dict(
            source=sources,
            target=targets,
            value=values
        )
    )])

    fig.update_layout(title_text="Energy Flow Sankey Diagram", font_size=10)
    plot(fig, auto_open=True)





'''   ---   Constructing inputs for the curtailment version of the energy island   ---   '''

links1 = n.links
stores1 = n.stores
stores1_perfect = n_perfect.stores

bat_charg = n.links_t.p0['battery_charger'] 
bat_discharg = n.links_t.p0['battery_discharger'] 


test_df = n.stores


#%%% Run functions 


#print("DataFrame shape:", sens_plot_df.shape)
#print("cost_MeOH present:", "cost_MeOH" in sens_plot_df.columns)
#print("cost_MeOH dtype:", sens_plot_df["cost_MeOH"].dtype)
#print(sens_plot_df[["analysis_type", "technology", "cost_MeOH"]].head())


def plot_figures_paper(n, show_plot=False, load_sensitivity_analysis=False, include_title = False):
    methanol_price_compare(show_plot=show_plot)
    installed_capacity_plot(show_plot=show_plot)
    store_capacity_hours_plot(show_plot=show_plot)
    plot_H2_distribution(show_plot=show_plot)
    plot_CO2_distribution(show_plot=show_plot)
    plot_CO2_distribution_with_store_filling_level(show_plot=show_plot)
    plot_el_distribution(show_plot=show_plot)
    plot_capital_cost(show_plot=show_plot)
    #plot_duration_curve_comp(n, p.color_dict, components='generators', file_path_plot=file_path_plot)
    plot_duration_curve_comp(n, p.color_dict, components=['links', 'generators'],exclude=['heat_to_waste', 'CO2_vaporization','MeOH_free_charge', 'MeOH_free_discharge'], file_path_plot=file_path_plot)
    #plot_duration_curve_comp(n, p.color_dict, components='stores', file_path_plot=file_path_plot)
    #plot_sankey_diagram(n)
    plot_methanol_cost_breakdown(show_plot=show_plot)
    if load_sensitivity_analysis == True:
        #tornado_test = plot_tornado(sens_plot_df=combined_df, show_plot=show_plot, top_n = 10)
        #plot_tornado_old(combined_df)
        tornado_test_new = plot_tornado_new(sens_plot_df=combined_df, show_plot=True, top_n = 10)
        #tornado_test_new = plot_tornado_new(sens_plot_df=sens_plot_df, show_plot=True, top_n = 10)


plot_figures_paper(n,show_plot=True, load_sensitivity_analysis=False)




plot_CO2_distribution_with_store_filling_level(show_plot=True)

plot_H2_distribution_with_filling_level(show_plot=True)



#Network  plot
pypsatopo.generate(n, negative_efficiency = False) # negative_efficiency = False to make the arrows for the links reflect how they the flows are in the network


# Load results
store_hr = store_capacity_hours_plot(show_plot=False)
installed = installed_capacity_df(installed_dict)
capex_percent = plot_capital_cost(show_plot=False)
H2_percent = plot_H2_distribution(show_plot=False)
CO2_percent = plot_CO2_distribution(show_plot=False)
el_percent = plot_el_distribution(show_plot=False)
MeOH_price = methanol_price_compare(show_plot=False)
CF_all = plot_duration_curve_comp(n, p.color_dict, components=['links', 'generators'],exclude=['heat_to_waste', 'CO2_vaporization', 'MeOH_free_charge', 'MeOH_free_discharge'], file_path_plot=file_path_plot) 
mean_CF_links = CF_all["links"].mean(axis=0)
mean_CF_generator = CF_all["generators"].mean(axis=0)
meoh_cost_per_tech = plot_methanol_cost_breakdown(show_plot=False)
LCoM_reduced = cal_LCoM_with_reduction()
abatement_cost = abatement_cost()
electricity_cost = (n.statistics.capex().loc["Generator", "offshorewind"]+n.statistics.opex(aggregate_time='sum').loc["Generator", "offshorewind"]) / n.generators_t.p["offshorewind"].sum()

for k in MeOH_price: # Convert to €/kg
    MeOH_price[k] /= 1000






def technology_kpi_df(data, value_column=None, unit="", name_prefix=""):
    """
    Convert technology-indexed data (DataFrame, Series, dict or scalar)
    into a KPI DataFrame with columns: name, value, unit.
    """

    def _from_series(series):
        return pd.DataFrame({
            "name": name_prefix + series.index.astype(str),
            "value": series.values,
            "unit": unit,
        })
    
    
    #  scalar (float / int / numpy scalar)
    if isinstance(data, (int, float, np.number)):
        return pd.DataFrame({
            "name": [name_prefix.rstrip("_") or "value"],
            "value": [data],
            "unit": [unit],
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


sensitivity_store_changes_df = technology_kpi_df(data = change_values_df_stores, value_column = 'change_value_pct', unit = '\%', name_prefix= f'{paths_to_include}_pct_')
sensitivity_changes_df = technology_kpi_df(data = change_values_df, value_column = 'change_value_pct', unit = '\%', name_prefix= f'{paths_to_include}_pct_')


LCoM_reduced_df = technology_kpi_df(data= LCoM_reduced, unit = '€/kg$_{MeOH}$', name_prefix='LCoM_reduced' )
meoh_cost_per_tech = meoh_cost_per_tech.droplevel(0)
meoh_cost_per_tech_df = technology_kpi_df(data=meoh_cost_per_tech, unit = '€/kg$_{MeOH}$', name_prefix='LCoM_distribution_')
abatement_cost_df = technology_kpi_df(data=abatement_cost, unit = '€/tCO$_2$', name_prefix= 'abatement_cost_')

store_hr_df = technology_kpi_df(data = store_hr, unit='h', name_prefix='store_hr_')
installed_cap_df = technology_kpi_df(data=installed, value_column='relative_increase_pct', unit= '\%', name_prefix='cap_rel_percent_')
capex_result_df = technology_kpi_df(data = capex_percent, unit= '\%', name_prefix='capex_percent_')
H2_percent_df = technology_kpi_df(data = H2_percent, unit='\%', name_prefix='H2_percent_' )
CO2_percent_df = technology_kpi_df(data = CO2_percent, unit='\%', name_prefix='CO2_percent_' )
el_percent_df = technology_kpi_df(data = el_percent, unit='\%', name_prefix='el_percent_' )
MeOH_price_df = technology_kpi_df(data = MeOH_price, unit='€/kg$_{MeOH}$')
mean_CF_links_df = technology_kpi_df(data=mean_CF_links, name_prefix='CF_mean_')
max_pct_change_df = technology_kpi_df(data=max_pct_change,unit= '\%', name_prefix='max_pct_change_')
max_pct_change_stores_df = technology_kpi_df(data=max_pct_change_stores, unit= '\%',name_prefix='max_pct_change_')
electricity_cost_df = technology_kpi_df(data=electricity_cost, unit= '€/MWh$_e$',name_prefix='electricity_cost_')

price_scale_df = pd.DataFrame([{
    "name": "methanol_cost_vs_fossil_price",
    "value": (
        MeOH_price["MeOH_cost_sim"] /
        MeOH_price["MeOH_fossil_Europe_2024_price"]
    ).mean(),
    "unit": ""
}])


    
combined_df = pd.concat(
    [store_hr_df, installed_cap_df, capex_result_df,H2_percent_df, CO2_percent_df, el_percent_df, MeOH_price_df, mean_CF_links_df, price_scale_df, max_pct_change_stores_df, max_pct_change_df, meoh_cost_per_tech_df, LCoM_reduced_df, abatement_cost_df, sensitivity_store_changes_df, sensitivity_changes_df, electricity_cost_df ],
    ignore_index=True
)



combined_df_NU = (
    combined_df
    .drop(columns=["unit"])
    .assign(name=lambda d: d["name"] + "_NU")
)

df_to_datax(df=combined_df, filename='data_load_results.tex')
df_to_datax(df=combined_df_NU, filename='data_load_results_NU.tex')


#With scenario name

combined_df['name'] = scenario + '_' + combined_df['name']
 

combined_df_NU = (
    combined_df
    .drop(columns=["unit"])
    .assign(name=lambda d: d["name"] + "_NU")
)

df_to_datax(df=combined_df, filename=f'data_load_results_{scenario}.tex')
df_to_datax(df=combined_df_NU, filename=f'data_load_results_NU_{scenario}.tex')










#%%%

"Quick check for the revision before doing correct rerun"

print(n.buses)

busss = n.buses
storesss = n.stores

CO2_captured = n.buses.index[n.buses.carrier == "DOC_vacuum"]
H2_delivered = n.buses.index[n.buses.carrier == "H2_HP"]
print(n.buses_t.marginal_price[H2_delivered].mean())
print(n.buses_t.marginal_price[CO2_captured].mean())


el_buses = n.buses.index[n.buses.carrier == "AC"]   # adjust if your bus is named differently
p_el = n.buses_t.marginal_price[el_buses]           # [EUR/MWh], hourly

# simple mean
print("Mean electricity price [EUR/MWh]:")
print(p_el.mean().round(2))



el_buses_perfect = n_perfect.buses.index[n_perfect.buses.carrier == "AC"]   # adjust if your bus is named differently
p_el_perfect = n_perfect.buses_t.marginal_price[el_buses_perfect]           # [EUR/MWh], hourly

# simple mean
print("Perfect Mean electricity price [EUR/MWh]:")
print(p_el_perfect.mean().round(2))






def consumption(net, bus, exclude=()):
    """Hourly withdrawal from `bus` by loads and links, excluding stores and links whose
    name or carrier contains any string in `exclude`."""
    cons = net.loads_t.p[net.loads.index[net.loads.bus == bus]].sum(axis=1)
    ports = [c[3:] for c in net.links.columns if c.startswith("bus") and c[3:].isdigit()]
    for i in ports:
        links = net.links.index[net.links[f"bus{i}"] == bus]
        links = [l for l in links
                 if not any(x in l or x in str(net.links.at[l, "carrier"]) for x in exclude)]
        if links:
            cons = cons + net.links_t[f"p{i}"][links].clip(lower=0).sum(axis=1)
    return cons

def weighted_price(net, bus, exclude=()):
    p = net.buses_t.marginal_price[bus]
    c = consumption(net, bus, exclude)
    return pd.Series({"simple_mean": p.mean(),
                      "weighted_mean": (p * c).sum() / c.sum(),
                      "annual_use": c.sum()})

rows = {}
for name, net in {"n": n, "n_perfect": n_perfect}.items():
    h2  = net.buses.index[net.buses.carrier == "H2_HP"][0]
    co2 = net.buses.index[net.buses.carrier == "DOC_vacuum"][0]
    rows[(name, "H2 [EUR/MWh]")] = weighted_price(net, h2)
    rows[(name, "CO2 [EUR/t]")]  = weighted_price(net, co2, exclude=("liquefaction",))

print(pd.DataFrame(rows).T.round(2))






def lcom_breakdown(net, meoh_bus="MeOH", synth=None, meoh_t=None, exclude=("free",)):
    """
    Levelised cost of methanol breakdown [EUR/t MeOH].

    net      : solved PyPSA network (hourly)
    meoh_bus : bus where methanol demand sits
    synth    : list of synthesis link names; if None, all links delivering to meoh_bus
               (except those whose name contains a string in `exclude`, e.g. free-store links)
    meoh_t   : annual methanol output [t]; if None, taken from loads on meoh_bus
    """
    L = net.links
    ports = [c[3:] for c in L.columns if c.startswith("bus") and c[3:].isdigit()]
    meoh_carrier = net.buses.at[meoh_bus, "carrier"]
    meoh_buses = net.buses.index[net.buses.carrier == meoh_carrier]     # incl. free-store bus

    # --- find synthesis links: deliver to the methanol bus ---
    if synth is None:
        synth = [l for l in L.index
                 if any(L.at[l, f"bus{i}"] == meoh_bus and net.links_t[f"p{i}"][l].sum() < 0
                        for i in ports)
                 and L.at[l, "bus0"] not in meoh_buses
                 and not any(x in l for x in exclude)]

    rows = {}

    # --- synthesis inputs, valued at their bus shadow price ---
    for l in synth:
        for i in ports:
            b = L.at[l, f"bus{i}"]
            if pd.isna(b) or b == "" or b in meoh_buses:
                continue
            w = net.links_t[f"p{i}"][l].clip(lower=0)                  # withdrawal from bus b
            if w.sum() == 0:
                continue
            label = f"{net.buses.at[b, 'carrier']} input"
            rows[label] = rows.get(label, 0) + (net.buses_t.marginal_price[b] * w).sum()

        rows["Synthesis capex + FOM"] = rows.get("Synthesis capex + FOM", 0) \
            + L.at[l, "capital_cost"] * L.at[l, "p_nom_opt"]
        rows["Synthesis VOM"] = rows.get("Synthesis VOM", 0) \
            + (L.at[l, "marginal_cost"] * net.links_t.p0[l].clip(lower=0)).sum()

    # --- methanol storage (all stores on methanol-carrier buses) ---
    st = net.stores[net.stores.bus.isin(meoh_buses)]
    rows["MeOH storage"] = (st.capital_cost * st.e_nom_opt).sum()

    # --- links between methanol buses (e.g. free-store charge/discharge) ---
    ml = L.index[L.bus0.isin(meoh_buses) & L.bus1.isin(meoh_buses)]
    if len(ml):
        rows["MeOH buffer links"] = (L.loc[ml, "marginal_cost"] *
                                     net.links_t.p0[ml].clip(lower=0)).sum().sum() \
                                    + (L.loc[ml, "capital_cost"] * L.loc[ml, "p_nom_opt"]).sum()

    # --- methanol output & price check ---
    loads = net.loads.index[net.loads.bus == meoh_bus]
    d = net.loads_t.p[loads].sum(axis=1)
    if meoh_t is None:
        meoh_t = d.sum()
    value = (net.buses_t.marginal_price[meoh_bus] * d).sum()

    out = pd.Series(rows) / meoh_t
    out["= Total (sum of components)"] = out.sum()
    out["Check: weighted MeOH price"] = value / meoh_t
    out["Gap (rent of fixed assets)"] = out["Check: weighted MeOH price"] - out["= Total (sum of components)"]
    return out



lcom = pd.DataFrame({
    "n":         lcom_breakdown(n),
    "n_perfect": lcom_breakdown(n_perfect),
})
lcom["Difference"] = lcom["n"] - lcom["n_perfect"]
print(lcom.round(1))







p_perf = n_perfect.buses_t.marginal_price["electricity_bus"]
g = n_perfect.generators.loc[n_perfect.generators.carrier.str.contains("wind", case=False)]





g = n_perfect.generators.loc["offshorewind"]
gen = n_perfect.generators_t.p["offshorewind"]
print(f"Curtailment n_perfect: {1 - gen.sum() / (g.p_nom_opt * len(gen)):.2%}")
print(f"Wind market value:     {(p_perf * gen).sum() / gen.sum():.2f} EUR/MWh")

p_perf.loc["2019-03"].plot(figsize=(10, 3), lw=0.8)   # adjust year; look for a pattern


g = n.generators.loc["offshorewind"]
gen = n.generators_t.p["offshorewind"]
p_n = n.buses_t.marginal_price["electricity_bus"]
avail = n.get_switchable_as_dense("Generator", "p_max_pu")["offshorewind"] * g.p_nom_opt

print(f"Capacity factor (available): {avail.sum() / (g.p_nom_opt * len(gen)):.1%}")
print(f"Capacity factor (delivered): {gen.sum() / (g.p_nom_opt * len(gen)):.1%}")
print(f"Curtailment n:               {1 - gen.sum() / avail.sum():.2%}")
print(f"Wind market value n:         {(p_n * gen).sum() / gen.sum():.2f} EUR/MWh")



SF_wind = n.generators.p_nom_opt['offshorewind']/n_perfect_draft.generators.p_nom_opt['offshorewind']


def offwind_lcoe(net, name):
    gens = net.generators.index[net.generators.carrier.str.contains("wind", case=False)]
    g = net.generators.loc[gens]
    gen_p = net.generators_t.p[gens]                                   # MWh/h (hourly)

    p_max_pu = net.get_switchable_as_dense("Generator", "p_max_pu")[gens]   # static or time-varying

    capex = g.capital_cost * g.p_nom_opt                               # EUR/yr (annualised)
    opex  = (gen_p * g.marginal_cost).sum()                            # EUR/yr
    produced  = gen_p.sum()                                            # MWh/yr delivered
    available = (p_max_pu * g.p_nom_opt).sum()                         # MWh/yr before curtailment

    df = pd.DataFrame({
        "capacity_MW":            g.p_nom_opt,
        "available_GWh":          available / 1e3,
        "delivered_GWh":          produced / 1e3,
        "curtailment_%":          (1 - produced / available) * 100,
        "LCOE_available_EUR/MWh": (capex + opex) / available,
        "LCOE_delivered_EUR/MWh": (capex + opex) / produced,
    })
    df.index = pd.MultiIndex.from_product([[name], df.index], names=["network", "generator"])
    return df

lcoe = pd.concat([offwind_lcoe(n, "n"), offwind_lcoe(n_perfect, "n_perfect")])
print(lcoe.round(1))

#print(f"n_perfect price: min {p_perf.min():.2f}, max {p_perf.max():.2f}, std {p_perf.std():.2f} EUR/MWh")
#print(f"capital_cost/8760 + mc: {(g.capital_cost / 8760 + g.marginal_cost).round(2).to_dict()}")
#print(lcoe.round(1))   # LCOE table from before: n_perfect LCOE should be ~39.15



for name, net in {"n": n, "n_perfect": n_perfect}.items():
    gens = net.generators.index[net.generators.carrier.str.contains("wind", case=False)]
    g = net.generators.loc[gens]
    gen_p = net.generators_t.p[gens]
    price = net.buses_t.marginal_price[g.bus].values           # price at each generator's bus

    market_value = (gen_p * price).sum() / gen_p.sum()
    lcoe = (g.capital_cost * g.p_nom_opt + (gen_p * g.marginal_cost).sum()) / gen_p.sum()
    print(f"{name}: market value {market_value.round(1).to_dict()}  |  "
          f"LCOE delivered {lcoe.round(1).to_dict()}  |  extendable {g.p_nom_extendable.to_dict()}")






















store = "MeOH_free_store"

e = n.stores_t.e[store]                       # filling level [MWh]
e_nom = n.stores.at[store, "e_nom_opt"]       # optimised capacity [MWh]
if e_nom == 0:                                # if not extendable, use e_nom
    e_nom = n.stores.at[store, "e_nom"]

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 6), sharex=True)

# absolute level
ax1.plot(e.index, e / 1e3, lw=1, color="tab:blue")
ax1.axhline(e_nom / 1e3, ls="--", color="grey", lw=1, label=f"capacity = {e_nom/1e3:,.1f} GWh")
ax1.set_ylabel("Filling level [GWh]")
ax1.legend(loc="upper right")
ax1.set_title(f"{store} – state of charge")

# relative level
soc = e / e_nom * 100 if e_nom > 0 else e * 0
soc_free = soc
ax2.fill_between(soc.index, soc, color="tab:blue", alpha=0.4, lw=0)
ax2.plot(soc.index, soc, lw=0.8, color="tab:blue")
ax2.set_ylim(0, 105)
ax2.set_ylabel("Filling level [%]")
ax2.set_xlabel("")

for ax in (ax1, ax2):
    ax.grid(alpha=0.3)

fig.tight_layout()
fig.savefig(f"{store}_filling_level.png", dpi=300)
plt.show()





store = "MeOH_store"

e = n.stores_t.e[store]                       # filling level [MWh]
e_nom = n.stores.at[store, "e_nom_opt"]       # optimised capacity [MWh]
if e_nom == 0:                                # if not extendable, use e_nom
    e_nom = n.stores.at[store, "e_nom"]

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 6), sharex=True)

# absolute level
ax1.plot(e.index, e / 1e3, lw=1, color="tab:blue")
ax1.axhline(e_nom / 1e3, ls="--", color="grey", lw=1, label=f"capacity = {e_nom/1e3:,.1f} GWh")
ax1.set_ylabel("Filling level [GWh]")
ax1.legend(loc="upper right")
ax1.set_title(f"{store} – state of charge")

# relative level
soc = e / e_nom * 100 if e_nom > 0 else e * 0
ax2.fill_between(soc.index, soc, color="tab:blue", alpha=0.4, lw=0)
ax2.plot(soc.index, soc, lw=0.8, color="tab:blue")
ax2.set_ylim(0, 105)
ax2.set_ylabel("Filling level [%]")
ax2.set_xlabel("")

for ax in (ax1, ax2):
    ax.grid(alpha=0.3)

fig.tight_layout()
fig.savefig(f"{store}_filling_level.png", dpi=300)
plt.show()





import matplotlib.dates as mdates

stores = {"MeOH_free_store": "tab:green", "MeOH_store": "tab:blue"}

start = pd.Timestamp(year=n.snapshots[0].year, month=11, day=17)
week = n.snapshots[(n.snapshots >= start) & (n.snapshots < start + pd.Timedelta("7D"))]

e = n.stores_t.e.loc[week, list(stores)] / 1e3        # level [GWh]
p = n.stores_t.p.loc[week, list(stores)] / 1e3        # +discharge / -charge [GWh/h]

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 7), sharex=True,
                               gridspec_kw={"height_ratios": [2, 1]})

# --- filling levels ---
for s, c in stores.items():
    e_nom = n.stores.at[s, "e_nom_opt"] or n.stores.at[s, "e_nom"]
    ax1.plot(e.index, e[s], lw=1.5, color=c, label=f"{s} (cap. {e_nom/1e3:,.1f} GWh)")
    ax1.axhline(e_nom / 1e3, ls="--", lw=0.8, color=c, alpha=0.6)
ax1.plot(e.index, e.sum(axis=1), lw=1, ls=":", color="k", label="Total stored")
ax1.set_ylabel("Filling level [GWh]")
ax1.set_title("Methanol stores – November")
ax1.legend(loc="upper right", fontsize=9)

# --- charge / discharge ---
for s, c in stores.items():
    ax2.plot(p.index, -p[s], lw=1, color=c, label=s)  # flip: +charge, -discharge
ax2.axhline(0, color="k", lw=0.6)
ax2.set_ylabel("Charge (+) / discharge (−)\n[GWh/h]")
ax2.legend(loc="upper right", fontsize=9)

for ax in (ax1, ax2):
    ax.grid(alpha=0.3)
ax2.xaxis.set_major_locator(mdates.DayLocator(interval=2))
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))

fig.tight_layout()
fig.savefig("MeOH_stores_november.png", dpi=300)
plt.show()




#A combined store


stores = ["MeOH_free_store", "MeOH_store"]

start = pd.Timestamp(year=n.snapshots[0].year, month=11, day=17)
week = n.snapshots[(n.snapshots >= start) & (n.snapshots < start + pd.Timedelta("7D"))]

# combined level and net power (internal transfers cancel out in the sum)
e_tot = n.stores_t.e.loc[week, stores].sum(axis=1) / 1e3          # [GWh]
p_tot = -n.stores_t.p.loc[week, stores].sum(axis=1) / 1e3         # +charge / -discharge [GWh/h]
cap_tot = sum((n.stores.at[s, "e_nom_opt"] or n.stores.at[s, "e_nom"]) for s in stores) / 1e3

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 7), sharex=True,
                               gridspec_kw={"height_ratios": [2, 1]})

# --- combined filling level ---
ax1.fill_between(e_tot.index, e_tot, color="tab:blue", alpha=0.3, lw=0)
ax1.plot(e_tot.index, e_tot, lw=1.5, color="tab:blue", label="Combined methanol storage")
ax1.axhline(cap_tot, ls="--", lw=0.8, color="grey", label=f"Combined capacity = {cap_tot:,.1f} GWh")
ax1.set_ylabel("Filling level [GWh]")
ax1.set_title("Combined methanol storage – week from 17 November")
ax1.legend(loc="upper right", fontsize=9)

# --- net charge / discharge ---
ax2.fill_between(p_tot.index, p_tot, where=p_tot >= 0, color="tab:green", alpha=0.5, lw=0, label="Charging")
ax2.fill_between(p_tot.index, p_tot, where=p_tot < 0, color="tab:red", alpha=0.5, lw=0, label="Discharging")
ax2.axhline(0, color="k", lw=0.6)
ax2.set_ylabel("Net charge (+) / discharge (−)\n[GWh/h]")
ax2.legend(loc="upper right", fontsize=9)

for ax in (ax1, ax2):
    ax.grid(alpha=0.3)
ax2.xaxis.set_major_locator(mdates.DayLocator(interval=1))
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%a %d %b"))
ax2.xaxis.set_minor_locator(mdates.HourLocator(byhour=[6, 12, 18]))

fig.tight_layout()
fig.savefig("MeOH_combined_store_week_17nov.png", dpi=300)
plt.show()




stores = ["MeOH_free_store", "MeOH_store"]
w = n.snapshot_weightings.stores          # hours per snapshot (1 for hourly)

# combined level and net power (internal transfers cancel out in the sum)
e_tot = n.stores_t.e[stores].sum(axis=1) / 1e3                 # [GWh]
p_tot = -n.stores_t.p[stores].sum(axis=1) / 1e3                # +charge / -discharge [GWh/h]
cap_tot = sum((n.stores.at[s, "e_nom_opt"] or n.stores.at[s, "e_nom"]) for s in stores) / 1e3

# daily net energy in/out of the combined store [GWh/day]
p_daily = p_tot.mul(w).resample("D").sum()

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 7), sharex=True,
                               gridspec_kw={"height_ratios": [2, 1]})

# --- combined filling level ---
ax1.plot(e_tot.index, e_tot, lw=0.4, color="tab:blue", alpha=0.5, label="Hourly")
ax1.plot(e_tot.resample("D").mean(), lw=1.5, color="tab:blue", label="Daily mean")
ax1.axhline(cap_tot, ls="--", lw=0.8, color="grey", label=f"Combined capacity = {cap_tot:,.1f} GWh")
ax1.set_ylabel("Filling level [GWh]")
ax1.set_title("Combined methanol storage – full year")
ax1.legend(loc="upper right", fontsize=9)

# --- daily net charge / discharge ---
ax2.bar(p_daily.index, p_daily.clip(lower=0), width=1, color="tab:green", alpha=0.7, label="Net charging")
ax2.bar(p_daily.index, p_daily.clip(upper=0), width=1, color="tab:red", alpha=0.7, label="Net discharging")
ax2.axhline(0, color="k", lw=0.6)
ax2.set_ylabel("Net charge (+) / discharge (−)\n[GWh/day]")
ax2.legend(loc="upper right", fontsize=9)

for ax in (ax1, ax2):
    ax.grid(alpha=0.3)
ax2.xaxis.set_major_locator(mdates.MonthLocator())
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%b"))

fig.tight_layout()
fig.savefig("MeOH_combined_store_year.png", dpi=300)
plt.show()

# throughput summary
print(f"Annual charged:    {p_tot.clip(lower=0).mul(w).sum():,.1f} GWh")
print(f"Annual discharged: {-p_tot.clip(upper=0).mul(w).sum():,.1f} GWh")






free, paid, bus = "MeOH_free_store", "MeOH_store", "MeOH"
B = 336                                               # block length [h]
sn = n.snapshots

E = n.stores.at[free, "e_nom"] / 1e3                  # free buffer [GWh]
e_free = n.stores_t.e[free] / 1e3                     # [GWh]
dem = n.loads_t.p[n.loads.index[n.loads.bus == bus]].sum(axis=1) / 1e3   # [GWh/h]

block = pd.Series(np.arange(len(sn)) // B, index=sn)
borrowed = E - e_free                                 # demand served ahead of supply [GWh]

# cumulative demand / supply within each block (supply = production + paid store, net)
cum_dem = dem.groupby(block).cumsum() - dem.groupby(block).transform("first")
cum_sup = e_free - E + cum_dem

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7.5),
                               gridspec_kw={"height_ratios": [1, 1.3]})

# ---------- (a) full year: use of the relaxation ----------
ax1.fill_between(sn, borrowed, color="tab:orange", alpha=0.5, lw=0)
ax1.plot(sn, borrowed, color="tab:orange", lw=0.6)
ax1.axhline(E, ls="--", lw=0.8, color="grey")
ax1.text(sn[5], E * 1.02, f"Free buffer = {E:,.1f} GWh (2 weeks of demand)",
         fontsize=8, color="grey", va="bottom")
for t in sn[::B]:
    ax1.axvline(t, color="k", lw=0.3, alpha=0.3)
ax1.set_ylim(0, E * 1.15)
ax1.set_ylabel("Demand served ahead\nof supply [GWh]")
ax1.set_title("(a) Use of the two-week demand relaxation over the year", loc="left", fontsize=10)
ax1.xaxis.set_major_locator(mdates.MonthLocator())
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax1.grid(alpha=0.3)

# ---------- (b) zoom: the block with largest use ----------
k = borrowed.groupby(block).max().idxmax()
idx = block.index[block == k]
hrs = np.arange(len(idx))
cd, cs = cum_dem.loc[idx].values, cum_sup.loc[idx].values

ax2.fill_between(hrs, cd - E, cd, color="tab:blue", alpha=0.12, lw=0,
                 label="Feasible corridor (free buffer)")
ax2.plot(hrs, cd, color="k", lw=1.2, ls="--", label="Cumulative demand")
ax2.plot(hrs, cs, color="tab:blue", lw=1.8, label="Cumulative supply (production + paid storage)")
ax1.axvspan(idx[0], idx[-1], color="tab:blue", alpha=0.15)   # mark zoom in panel (a)

ax2.set_xlim(0, B)
ax2.set_xticks(np.arange(0, B + 1, 24))
ax2.set_xticklabels([f"{d}" for d in range(0, B // 24 + 1)])
ax2.set_xlabel(f"Day within two-week period (starting {idx[0]:%d %b})")
ax2.set_ylabel("Cumulative methanol [GWh]")
ax2.set_title("(b) Example period: supply may lag demand, but must catch up by the end",
              loc="left", fontsize=10)
ax2.legend(loc="upper left", fontsize=8, frameon=False)
ax2.grid(alpha=0.3)

fig.tight_layout()
fig.savefig("MeOH_relaxation.png", dpi=300)
fig.savefig("MeOH_relaxation.pdf")
plt.show()

print(f"Mean use of buffer: {borrowed.mean():.1f} GWh ({borrowed.mean()/E:.0%} of capacity)")
print(f"Blocks where buffer is fully used: {(borrowed.groupby(block).max() > 0.99*E).sum()}")










free, bus = "MeOH_free_store", "MeOH"
B, sn = 336, n.snapshots

E   = n.stores.at[free, "e_nom"]                            # [MWh]
e   = n.stores_t.e[free]                                    # buffer level [MWh]
dem = n.loads_t.p[n.loads.index[n.loads.bus == bus]].sum(axis=1)   # [MWh/h]

dev = (E / 2 - e) / 1e3                                     # [GWh] + behind demand / - ahead of demand
block = pd.Series(np.arange(len(sn)) // B, index=sn)

# actual flows [MWh/h]
buf  = -n.links_t.p1["MeOH_free_discharge"] - n.links_t.p0["MeOH_free_charge"]   # + to demand / - refill
paid = n.stores_t.p["MeOH_store"]                                                 # + discharge / - charge
ports = [c[3:] for c in n.links.columns if c.startswith("bus") and c[3:].isdigit()]
synth = pd.Series(0.0, index=sn)
for i in ports:
    for l in n.links.index[(n.links[f"bus{i}"] == bus) & ~n.links.index.str.contains("free")]:
        synth += (-n.links_t[f"p{i}"][l]).clip(lower=0)

# most-used full period (largest |deviation| integral)
full = block.value_counts().loc[lambda s: s == B].index
k    = dev.abs().groupby(block).sum().loc[full].idxmax()
idx  = block.index[block == k]
days = np.arange(len(idx)) / 24
lim  = E / 2 / 1e3

with plt.rc_context({"font.size": 10, "axes.titlesize": 10.5, "axes.labelsize": 10,
                     "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 8.5}):

    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(8.0, 10.8),
                                        gridspec_kw={"height_ratios": [1, 1.1, 1.1], "hspace": 0.75})

    # ---------- (a) whole year ----------
    ax1.fill_between(sn, dev, where=dev > 0, color="tab:orange", alpha=0.7, lw=0,
                     label="Behind demand (buffer covers demand)")
    ax1.fill_between(sn, dev, where=dev < 0, color="tab:green", alpha=0.7, lw=0,
                     label="Ahead of demand (production stored in buffer)")
    ax1.axvspan(idx[0], idx[-1], color="tab:blue", alpha=0.12, label="Period shown in (b) and (c)")
    ax1.axhline(0, color="k", lw=0.8)
    for t in sn[::B]:
        ax1.axvline(t, color="k", lw=0.3, alpha=0.25)
    m = max(dev.abs().max() * 1.5, 0.05)
    ax1.set_ylim(-m, m)
    ax1.set_xlim(sn[0], sn[-1])
    ax1.set_ylabel("Deviation from\ndemand [GWh]")
    ax1.set_title("(a) Use of the free buffer over the year", loc="left", fontweight="bold")
    ax1.xaxis.set_major_locator(mdates.MonthLocator())
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, frameon=False)
    ax1.text(0.99, 0.95,
             f"Allowed: ±{lim:.1f} GWh (one week of demand)\n"
             f"Max behind: {dev.max():.2f} GWh ({dev.max()/lim:.0%})\n"
             f"Max ahead: {-dev.min():.2f} GWh ({-dev.min()/lim:.0%})",
             transform=ax1.transAxes, ha="right", va="top", fontsize=8.5,
             bbox=dict(boxstyle="round", fc="white", ec="0.8"))
    ax1.grid(alpha=0.3)

    # ---------- (b) actual hourly flows ----------
    w = idx
    pos = [("Methanol synthesis", synth.loc[w], "tab:blue"),
           ("Paid storage (discharge)", paid.loc[w].clip(lower=0), "tab:purple"),
           ("Free buffer (discharge)", buf.loc[w].clip(lower=0), "tab:orange")]
    neg = [("Paid storage (charge)", paid.loc[w].clip(upper=0), "tab:purple"),
           ("Free buffer (refill)", buf.loc[w].clip(upper=0), "tab:green")]
    bot = np.zeros(len(w))
    for lab, v, c in pos:
        ax2.fill_between(days, bot, bot + v.values, step="post", color=c, alpha=0.7, lw=0, label=lab)
        bot += v.values
    bot = np.zeros(len(w))
    for lab, v, c in neg:
        ax2.fill_between(days, bot, bot + v.values, step="post", color=c, alpha=0.4, lw=0,
                         hatch="///", label=lab)
        bot += v.values
    ax2.step(days, dem.loc[w].values, where="post", color="k", lw=1.2, ls="--", label="Methanol demand")
    ax2.axhline(0, color="k", lw=0.6)
    ax2.set_xlim(0, B / 24)
    ax2.set_xticks(range(0, B // 24 + 1))
    ax2.set_ylabel("Methanol flow [MWh/h]\n(+ supply / − charging)")
    ax2.set_xlabel(f"Day of the two-week period starting {idx[0]:%d %B}")
    ax2.set_title("(b) Where the methanol comes from, hour by hour", loc="left", fontweight="bold")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=3, frameon=False)
    ax2.grid(alpha=0.3)

    # ---------- (c) cumulative deviation in the period ----------
    d = dev.loc[idx].values
    ax3.axhspan(-lim, lim, color="tab:blue", alpha=0.08, label=f"Allowed range (±{lim:.1f} GWh)")
    ax3.fill_between(days, d, where=d > 0, color="tab:orange", alpha=0.7, lw=0, label="Behind demand")
    ax3.fill_between(days, d, where=d < 0, color="tab:green", alpha=0.7, lw=0, label="Ahead of demand")
    ax3.plot(days, d, color="k", lw=0.8)
    ax3.axhline(0, color="k", lw=0.8)
    ax3.plot([B / 24], [0], marker="o", color="k", ms=6, zorder=5)
    ax3.annotate("Back to zero at the\nend of every period", xy=(B / 24, 0),
                 xytext=(B / 24 - 4, lim * 0.6), arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=8.5)
    ax3.set_xlim(0, B / 24)
    ax3.set_ylim(-lim * 1.1, lim * 1.1)
    ax3.set_xticks(range(0, B // 24 + 1))
    ax3.set_ylabel("Deviation from\ndemand [GWh]")
    ax3.set_xlabel(f"Day of the two-week period starting {idx[0]:%d %B}")
    ax3.set_title("(c) Accumulated deviation in the same period", loc="left", fontweight="bold")
    ax3.legend(loc="lower left", frameon=False, ncol=3)
    ax3.grid(alpha=0.3)

    fig.align_ylabels([ax1, ax2, ax3])
    fig.savefig("MeOH_relaxation.png", dpi=300, bbox_inches="tight")
    fig.savefig("MeOH_relaxation.pdf", bbox_inches="tight")
    plt.show()









from matplotlib.lines import Line2D

free, bus = "MeOH_free_store", "MeOH"
B, sn = 336, n.snapshots

E   = n.stores.at[free, "e_nom"]                                        # [MWh]
e   = n.stores_t.e[free]
dem = n.loads_t.p[n.loads.index[n.loads.bus == bus]].sum(axis=1)       # [MWh/h]
dev = (E / 2 - e) / 1e3                                                 # [GWh] + behind / - ahead
lim = E / 2 / 1e3
block = pd.Series(np.arange(len(sn)) // B, index=sn)

# actual flows [MWh/h]
buf  = -n.links_t.p1["MeOH_free_discharge"] - n.links_t.p0["MeOH_free_charge"]   # + to demand / - refill
paid = n.stores_t.p["MeOH_store"]                                                 # + discharge / - charge
ports = [c[3:] for c in n.links.columns if c.startswith("bus") and c[3:].isdigit()]
synth = pd.Series(0.0, index=sn)
for i in ports:
    for l in n.links.index[(n.links[f"bus{i}"] == bus) & ~n.links.index.str.contains("free")]:
        synth += (-n.links_t[f"p{i}"][l]).clip(lower=0)

# periods: furthest behind / furthest ahead (full two-week periods only)
full = block.value_counts().loc[lambda s: s == B].index
k_behind = dev.groupby(block).max().loc[full].idxmax()
k_ahead  = dev.groupby(block).min().loc[full].idxmin()
periods = {"behind": block.index[block == k_behind], "ahead": block.index[block == k_ahead]}

C = {"synth": "tab:blue", "paid": "tab:purple", "behind": "tab:orange", "ahead": "tab:green"}


def plot_flows(ax, idx, title):
    days = np.arange(len(idx)) / 24
    bot = np.zeros(len(idx))
    for v, c in [(synth.loc[idx], C["synth"]), (paid.loc[idx].clip(lower=0), C["paid"]),
                 (buf.loc[idx].clip(lower=0), C["behind"])]:
        ax.fill_between(days, bot, bot + v.values, step="post", color=c, alpha=0.7, lw=0)
        bot += v.values
    bot = np.zeros(len(idx))
    for v, c in [(paid.loc[idx].clip(upper=0), C["paid"]), (buf.loc[idx].clip(upper=0), C["ahead"])]:
        ax.fill_between(days, bot, bot + v.values, step="post", color=c, alpha=0.4, lw=0, hatch="///")
        bot += v.values
    ax.step(days, dem.loc[idx].values, where="post", color="k", lw=1.1, ls="--")
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xlim(0, B / 24)
    ax.set_xticks(range(0, B // 24 + 1, 2))
    ax.set_title(title, loc="left", fontweight="bold")
    ax.grid(alpha=0.3)


def plot_dev(ax, idx, title):
    days = np.arange(len(idx)) / 24
    d = dev.loc[idx].values
    ax.axhspan(-lim, lim, color="tab:blue", alpha=0.07)
    ax.fill_between(days, d, where=d > 0, color=C["behind"], alpha=0.7, lw=0)
    ax.fill_between(days, d, where=d < 0, color=C["ahead"], alpha=0.7, lw=0)
    ax.plot(days, d, color="k", lw=0.8)
    ax.axhline(0, color="k", lw=0.8)
    ax.plot([B / 24], [0], marker="o", color="k", ms=5, zorder=5)
    ax.set_xlim(0, B / 24)
    ax.set_ylim(-lim * 1.1, lim * 1.1)
    ax.set_xticks(range(0, B // 24 + 1, 2))
    ax.set_xlabel(f"Day of period starting {idx[0]:%d %b}")
    ax.set_title(title, loc="left", fontweight="bold")
    ax.grid(alpha=0.3)


with plt.rc_context({"font.size": 9.5, "axes.titlesize": 10, "axes.labelsize": 9.5,
                     "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5}):

    fig = plt.figure(figsize=(8.0, 11.0))
    gs = fig.add_gridspec(3, 2, height_ratios=[1, 1.15, 1.15], hspace=0.85, wspace=0.12)
    ax_a = fig.add_subplot(gs[0, :])
    ax_b1 = fig.add_subplot(gs[1, 0]); ax_b2 = fig.add_subplot(gs[1, 1], sharey=ax_b1)
    ax_c1 = fig.add_subplot(gs[2, 0]); ax_c2 = fig.add_subplot(gs[2, 1], sharey=ax_c1)

    # ---------- (a) whole year ----------
    ax_a.fill_between(sn, dev, where=dev > 0, color=C["behind"], alpha=0.7, lw=0)
    ax_a.fill_between(sn, dev, where=dev < 0, color=C["ahead"], alpha=0.7, lw=0)
    for key, lab in [("behind", "b1, c1"), ("ahead", "b2, c2")]:
        idx = periods[key]
        ax_a.axvspan(idx[0], idx[-1], color=C[key], alpha=0.15)
        ax_a.text(idx[0] + (idx[-1] - idx[0]) / 2, 0.97, lab, transform=ax_a.get_xaxis_transform(),
                  ha="center", va="top", fontsize=8, color="0.2")
    ax_a.axhline(0, color="k", lw=0.8)
    for t in sn[::B]:
        ax_a.axvline(t, color="k", lw=0.3, alpha=0.25)
    m = max(dev.abs().max() * 1.6, 0.05)
    ax_a.set_ylim(-m, m)
    ax_a.set_xlim(sn[0], sn[-1])
    ax_a.set_ylabel("Deviation from\ndemand [GWh]")
    ax_a.set_title("(a) Use of the free buffer over the year", loc="left", fontweight="bold")
    ax_a.xaxis.set_major_locator(mdates.MonthLocator())
    ax_a.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax_a.text(0.995, 0.04,
              f"Allowed: ±{lim:.1f} GWh (one week of demand)   |   "
              f"max behind {dev.max():.2f} GWh ({dev.max()/lim:.0%})   |   "
              f"max ahead {-dev.min():.2f} GWh ({-dev.min()/lim:.0%})",
              transform=ax_a.transAxes, ha="right", va="bottom", fontsize=8,
              bbox=dict(boxstyle="round", fc="white", ec="0.8"))
    ax_a.legend(handles=[Patch(color=C["behind"], alpha=0.7, label="Behind demand (buffer covers demand)"),
                         Patch(color=C["ahead"], alpha=0.7, label="Ahead of demand (production stored in buffer)")],
                loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
    ax_a.grid(alpha=0.3)

    # ---------- (b) flows ----------
    plot_flows(ax_b1, periods["behind"], "(b1) Furthest behind demand")
    plot_flows(ax_b2, periods["ahead"],  "(b2) Furthest ahead of demand")
    ax_b1.set_ylabel("Methanol flow [MWh/h]\n(+ supply / − charging)")
    plt.setp(ax_b2.get_yticklabels(), visible=False)
    for ax, idx in [(ax_b1, periods["behind"]), (ax_b2, periods["ahead"])]:
        ax.set_xlabel(f"Day of period starting {idx[0]:%d %b}")
    fig.legend(handles=[Patch(color=C["synth"], alpha=0.7, label="Methanol synthesis"),
                        Patch(color=C["paid"], alpha=0.7, label="Paid storage (discharge)"),
                        Patch(color=C["behind"], alpha=0.7, label="Free buffer (discharge)"),
                        Patch(fc=C["paid"], alpha=0.4, hatch="///", label="Paid storage (charge)"),
                        Patch(fc=C["ahead"], alpha=0.4, hatch="///", label="Free buffer (refill)"),
                        Line2D([], [], color="k", ls="--", lw=1.1, label="Methanol demand")],
               loc="upper center", bbox_to_anchor=(0.5, ax_b1.get_position().y0 - 0.045),
               ncol=3, frameon=False)

    # ---------- (c) accumulated deviation ----------
    plot_dev(ax_c1, periods["behind"], "(c1) Accumulated deviation")
    plot_dev(ax_c2, periods["ahead"],  "(c2) Accumulated deviation")
    ax_c1.set_ylabel("Deviation from\ndemand [GWh]")
    plt.setp(ax_c2.get_yticklabels(), visible=False)
    fig.legend(handles=[Patch(color=C["behind"], alpha=0.7, label="Behind demand"),
                        Patch(color=C["ahead"], alpha=0.7, label="Ahead of demand"),
                        Patch(color="tab:blue", alpha=0.07, label=f"Allowed range (±{lim:.1f} GWh)"),
                        Line2D([], [], marker="o", color="k", ls="", ms=5, label="Must be zero at period end")],
               loc="upper center", bbox_to_anchor=(0.5, ax_c1.get_position().y0 - 0.045),
               ncol=4, frameon=False)

    fig.align_ylabels([ax_a, ax_b1, ax_c1])
    fig.savefig("MeOH_relaxation.png", dpi=300, bbox_inches="tight")
    fig.savefig("MeOH_relaxation.pdf", bbox_inches="tight")
    plt.show()

print(f"Furthest behind: period from {periods['behind'][0]:%d %b}, {dev.max():.2f} GWh")
print(f"Furthest ahead:  period from {periods['ahead'][0]:%d %b}, {-dev.min():.2f} GWh")











free, paid, bus = "MeOH_free_store", "MeOH_store", "MeOH"
B = 336                                               # block length [h]
sn = n.snapshots

E = n.stores.at[free, "e_nom"] / 1e3                  # buffer capacity [GWh]
H = E / 2                                             # neutral level = half full [GWh]
e_free = n.stores_t.e[free] / 1e3                     # [GWh]
dem = n.loads_t.p[n.loads.index[n.loads.bus == bus]].sum(axis=1) / 1e3   # [GWh/h]

block = pd.Series(np.arange(len(sn)) // B, index=sn)
dev = H - e_free                                      # + behind demand / - ahead of demand [GWh]

# cumulative demand / supply within each block (supply = production + paid store, net)
cum_dem = dem.groupby(block).cumsum() - dem.groupby(block).transform("first")
cum_sup = e_free - H + cum_dem

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7.5),
                               gridspec_kw={"height_ratios": [1, 1.3]})

# ---------- (a) full year: use of the relaxation ----------
ax1.fill_between(sn, dev, where=dev > 0, color="tab:orange", alpha=0.6, lw=0,
                 label="Behind demand (buffer covers demand)")
ax1.fill_between(sn, dev, where=dev < 0, color="tab:green", alpha=0.6, lw=0,
                 label="Ahead of demand (production stored in buffer)")
ax1.axhline(0, color="k", lw=0.8)
for y in (H, -H):
    ax1.axhline(y, ls="--", lw=0.8, color="grey")
ax1.text(sn[5], H * 1.03, f"Allowed deviation = ±{H:,.1f} GWh (one week of demand)",
         fontsize=8, color="grey", va="bottom")
for t in sn[::B]:
    ax1.axvline(t, color="k", lw=0.3, alpha=0.3)
ax1.set_ylim(-H * 1.2, H * 1.2)
ax1.set_xlim(sn[0], sn[-1])
ax1.set_ylabel("Deviation from\ndemand [GWh]")
ax1.set_title("(a) Use of the two-week demand relaxation over the year", loc="left", fontsize=10)
ax1.xaxis.set_major_locator(mdates.MonthLocator())
ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax1.legend(loc="lower left", fontsize=8, frameon=False, ncol=2)
ax1.grid(alpha=0.3)

# ---------- (b) zoom: the full block with largest deviation ----------
full = block.value_counts().loc[lambda s: s == B].index
k = dev.abs().groupby(block).max().loc[full].idxmax()
idx = block.index[block == k]
hrs = np.arange(len(idx))
cd, cs = cum_dem.loc[idx].values, cum_sup.loc[idx].values

ax2.fill_between(hrs, cd - H, cd + H, color="tab:blue", alpha=0.12, lw=0,
                 label=f"Feasible corridor (±{H:,.1f} GWh)")
ax2.plot(hrs, cd, color="k", lw=1.2, ls="--", label="Cumulative demand")
ax2.plot(hrs, cs, color="tab:blue", lw=1.8, label="Cumulative supply (production + paid storage)")
ax1.axvspan(idx[0], idx[-1], color="tab:blue", alpha=0.15)   # mark zoom in panel (a)

ax2.set_xlim(0, B)
ax2.set_xticks(np.arange(0, B + 1, 24))
ax2.set_xticklabels([f"{d}" for d in range(0, B // 24 + 1)])
ax2.set_xlabel(f"Day within two-week period (starting {idx[0]:%d %b})")
ax2.set_ylabel("Cumulative methanol [GWh]")
ax2.set_title("(b) Example period: supply may run up to one week ahead of or behind demand, "
              "but must match it at the end", loc="left", fontsize=10)
ax2.legend(loc="upper left", fontsize=8, frameon=False)
ax2.grid(alpha=0.3)

fig.tight_layout()
fig.savefig("MeOH_relaxation.png", dpi=300)
fig.savefig("MeOH_relaxation.pdf")
plt.show()

print(f"Max behind demand: {dev.max():.2f} GWh ({dev.max()/H:.0%} of allowed)")
print(f"Max ahead of demand: {-dev.min():.2f} GWh ({-dev.min()/H:.0%} of allowed)")
print(f"Mean absolute deviation: {dev.abs().mean():.2f} GWh ({dev.abs().mean()/H:.0%} of allowed)")
print(f"Blocks where the limit is reached: {(dev.abs().groupby(block).max() > 0.99*H).sum()}")











free, bus = "MeOH_free_store", "MeOH"
B, sn = 336, n.snapshots
PAD = 24                                                                # hours shown before/after period

E   = n.stores.at[free, "e_nom"]                                        # [MWh]
e   = n.stores_t.e[free]
dem = n.loads_t.p[n.loads.index[n.loads.bus == bus]].sum(axis=1)       # [MWh/h]
dev = (E / 2 - e) / 1e3                                                 # [GWh] + behind / - ahead
lim = E / 2 / 1e3
block = pd.Series(np.arange(len(sn)) // B, index=sn)

# actual flows [MWh/h]
buf  = -n.links_t.p1["MeOH_free_discharge"] - n.links_t.p0["MeOH_free_charge"]   # + to demand / - refill
paid = n.stores_t.p["MeOH_store"]                                                 # + discharge / - charge
ports = [c[3:] for c in n.links.columns if c.startswith("bus") and c[3:].isdigit()]
synth = pd.Series(0.0, index=sn)
for i in ports:
    for l in n.links.index[(n.links[f"bus{i}"] == bus) & ~n.links.index.str.contains("free")]:
        synth += (-n.links_t[f"p{i}"][l]).clip(lower=0)

# periods: furthest behind / furthest ahead (full two-week periods only)
full = block.value_counts().loc[lambda s: s == B].index
k_behind = dev.groupby(block).max().loc[full].idxmax()
k_ahead  = dev.groupby(block).min().loc[full].idxmin()
periods = {"behind": block.index[block == k_behind], "ahead": block.index[block == k_ahead]}

C = {"synth": "tab:blue", "paid": "tab:purple", "behind": "tab:orange", "ahead": "tab:green"}
YMAX = 2.5 * dem.max()                                                  # flow axis scaled to normal operation


def window(idx):
    """Period +/- PAD hours (clipped to the year) and x in days relative to period start."""
    i0, i1 = sn.get_loc(idx[0]), sn.get_loc(idx[-1])
    w = sn[max(i0 - PAD, 0): min(i1 + PAD, len(sn) - 1) + 1]
    x = (w - idx[0]) / pd.Timedelta("1D")
    return w, x


def mark_period(ax, label_y=None):
    """Grey out padding, draw start/end lines."""
    ax.axvspan(-PAD / 24, 0, color="0.85", alpha=0.6, lw=0, zorder=0)
    ax.axvspan(B / 24, B / 24 + PAD / 24, color="0.85", alpha=0.6, lw=0, zorder=0)
    for x0, txt in [(0, "start"), (B / 24, "end")]:
        ax.axvline(x0, color="k", lw=1.0, ls="-", zorder=4)
        ax.text(x0, 1.01, txt, transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=7.5)
    ax.set_xlim(-PAD / 24, B / 24 + PAD / 24)
    ax.set_xticks(range(0, B // 24 + 1, 2))


def plot_flows(ax, idx, title):
    w, x = window(idx)
    bot = np.zeros(len(w))
    for v, c in [(synth.loc[w], C["synth"]), (paid.loc[w].clip(lower=0), C["paid"]),
                 (buf.loc[w].clip(lower=0), C["behind"])]:
        ax.fill_between(x, bot, bot + v.values, step="post", color=c, alpha=0.7, lw=0, zorder=2)
        bot += v.values
    top = bot.copy()
    bot = np.zeros(len(w))
    for v, c in [(paid.loc[w].clip(upper=0), C["paid"]), (buf.loc[w].clip(upper=0), C["ahead"])]:
        ax.fill_between(x, bot, bot + v.values, step="post", color=c, alpha=0.4, lw=0, hatch="///", zorder=2)
        bot += v.values
    ax.step(x, dem.loc[w].values, where="post", color="k", lw=1.1, ls="--", zorder=3)
    ax.axhline(0, color="k", lw=0.6)
    # mark spikes beyond the axis
    for vals, y, mk, va in [(top, YMAX, "^", "top"), (bot, -YMAX, "v", "bottom")]:
        for xi, vi in zip(np.asarray(x), vals):
            if abs(vi) > YMAX:
                ax.plot(xi, y * 0.97, marker=mk, color="crimson", ms=5, zorder=5)
                ax.text(xi + 0.15, y * 0.97, f"{vi:,.0f}", fontsize=7, color="crimson", va=va)
    ax.set_ylim(-YMAX, YMAX)
    mark_period(ax)
    ax.set_xlabel(f"Days from period start ({idx[0]:%d %b})")
    ax.set_title(title, loc="left", fontweight="bold", pad=12)
    ax.grid(alpha=0.3)


def plot_dev(ax, idx, title):
    w, x = window(idx)
    d = dev.loc[w].values
    ax.axhspan(-lim, lim, color="tab:blue", alpha=0.07, zorder=0)
    ax.fill_between(x, d, where=d > 0, step="post", color=C["behind"], alpha=0.7, lw=0, zorder=2)
    ax.fill_between(x, d, where=d < 0, step="post", color=C["ahead"], alpha=0.7, lw=0, zorder=2)
    ax.step(x, d, where="post", color="k", lw=0.8, zorder=3)
    ax.axhline(0, color="k", lw=0.8)
    ax.plot([0, B / 24], [dev.loc[idx[0] - pd.Timedelta("1h")] if idx[0] != sn[0] else 0, 0],
            ls="", marker="o", color="k", ms=5, zorder=5)
    ax.set_ylim(-lim * 1.1, lim * 1.1)
    mark_period(ax)
    ax.set_xlabel(f"Days from period start ({idx[0]:%d %b})")
    ax.set_title(title, loc="left", fontweight="bold", pad=12)
    ax.grid(alpha=0.3)


with plt.rc_context({"font.size": 9.5, "axes.titlesize": 10, "axes.labelsize": 9.5,
                     "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5}):

    fig = plt.figure(figsize=(8.0, 11.0))
    gs = fig.add_gridspec(3, 2, height_ratios=[1, 1.15, 1.15], hspace=0.95, wspace=0.12)
    ax_a = fig.add_subplot(gs[0, :])
    ax_b1 = fig.add_subplot(gs[1, 0]); ax_b2 = fig.add_subplot(gs[1, 1], sharey=ax_b1)
    ax_c1 = fig.add_subplot(gs[2, 0]); ax_c2 = fig.add_subplot(gs[2, 1], sharey=ax_c1)

    # ---------- (a) whole year ----------
    ax_a.fill_between(sn, dev, where=dev > 0, color=C["behind"], alpha=0.7, lw=0)
    ax_a.fill_between(sn, dev, where=dev < 0, color=C["ahead"], alpha=0.7, lw=0)
    for key, lab in [("behind", "b1, c1"), ("ahead", "b2, c2")]:
        idx = periods[key]
        ax_a.axvspan(idx[0], idx[-1], color=C[key], alpha=0.15)
        ax_a.text(idx[0] + (idx[-1] - idx[0]) / 2, 0.97, lab, transform=ax_a.get_xaxis_transform(),
                  ha="center", va="top", fontsize=8, color="0.2")
    ax_a.axhline(0, color="k", lw=0.8)
    for t in sn[::B]:
        ax_a.axvline(t, color="k", lw=0.3, alpha=0.25)
    m = max(dev.abs().max() * 1.6, 0.05)
    ax_a.set_ylim(-m, m)
    ax_a.set_xlim(sn[0], sn[-1])
    ax_a.set_ylabel("Deviation from\ndemand [GWh]")
    ax_a.set_title("(a) Use of the free buffer over the year", loc="left", fontweight="bold")
    ax_a.xaxis.set_major_locator(mdates.MonthLocator())
    ax_a.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax_a.text(0.995, 0.04,
              f"Allowed: ±{lim:.1f} GWh (one week of demand)   |   "
              f"max behind {dev.max():.2f} GWh ({dev.max()/lim:.0%})   |   "
              f"max ahead {-dev.min():.2f} GWh ({-dev.min()/lim:.0%})",
              transform=ax_a.transAxes, ha="right", va="bottom", fontsize=8,
              bbox=dict(boxstyle="round", fc="white", ec="0.8"))
    ax_a.legend(handles=[Patch(color=C["behind"], alpha=0.7, label="Behind demand (buffer covers demand)"),
                         Patch(color=C["ahead"], alpha=0.7, label="Ahead of demand (production stored in buffer)")],
                loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
    ax_a.grid(alpha=0.3)

    # ---------- (b) flows ----------
    plot_flows(ax_b1, periods["behind"], "(b1) Furthest behind demand")
    plot_flows(ax_b2, periods["ahead"],  "(b2) Furthest ahead of demand")
    ax_b1.set_ylabel("Methanol flow [MWh/h]\n(+ supply / − charging)")
    plt.setp(ax_b2.get_yticklabels(), visible=False)
    fig.legend(handles=[Patch(color=C["synth"], alpha=0.7, label="Methanol synthesis"),
                        Patch(color=C["paid"], alpha=0.7, label="Paid storage (discharge)"),
                        Patch(color=C["behind"], alpha=0.7, label="Free buffer (discharge)"),
                        Patch(fc=C["paid"], alpha=0.4, hatch="///", label="Paid storage (charge)"),
                        Patch(fc=C["ahead"], alpha=0.4, hatch="///", label="Free buffer (refill)"),
                        Line2D([], [], color="k", ls="--", lw=1.1, label="Methanol demand"),
                        Patch(color="0.85", alpha=0.6, label="Outside the two-week period"),
                        Line2D([], [], marker="^", color="crimson", ls="", ms=5, label="Off-scale value [MWh/h]")],
               loc="upper center", bbox_to_anchor=(0.5, ax_b1.get_position().y0 - 0.045),
               ncol=3, frameon=False)

    # ---------- (c) accumulated deviation ----------
    plot_dev(ax_c1, periods["behind"], "(c1) Accumulated deviation")
    plot_dev(ax_c2, periods["ahead"],  "(c2) Accumulated deviation")
    ax_c1.set_ylabel("Deviation from\ndemand [GWh]")
    plt.setp(ax_c2.get_yticklabels(), visible=False)
    fig.legend(handles=[Patch(color=C["behind"], alpha=0.7, label="Behind demand"),
                        Patch(color=C["ahead"], alpha=0.7, label="Ahead of demand"),
                        Patch(color="tab:blue", alpha=0.07, label=f"Allowed range (±{lim:.1f} GWh)"),
                        Line2D([], [], marker="o", color="k", ls="", ms=5, label="Zero at period start and end")],
               loc="upper center", bbox_to_anchor=(0.5, ax_c1.get_position().y0 - 0.045),
               ncol=4, frameon=False)

    fig.align_ylabels([ax_a, ax_b1, ax_c1])
    fig.savefig("MeOH_relaxation.png", dpi=300, bbox_inches="tight")
    fig.savefig("MeOH_relaxation.pdf", bbox_inches="tight")
    plt.show()


















from matplotlib.lines import Line2D
# ===================== settings =====================
free, paid_name, bus = "MeOH_free_store", "MeOH_store", "MeOH"
B   = 336            # period length [h]
PAD = 24             # hours shown before/after the period
RES = "6h"           # resampling of flows in panels (b)

sn = n.snapshots

# ===================== data =====================
E   = n.stores.at[free, "e_nom"]                                        # buffer capacity [MWh]
e   = n.stores_t.e[free]                                                # buffer level [MWh]
dem = n.loads_t.p[n.loads.index[n.loads.bus == bus]].sum(axis=1)       # methanol demand [MWh/h]
dev = (E / 2 - e) / 1e3                                                 # [GWh]  + behind / - ahead of demand
lim = E / 2 / 1e3                                                       # allowed deviation [GWh]
block = pd.Series(np.arange(len(sn)) // B, index=sn)

# actual flows on the methanol bus [MWh/h]
buf  = -n.links_t.p1["MeOH_free_discharge"] - n.links_t.p0["MeOH_free_charge"]   # + to demand / - refill
paid = n.stores_t.p[paid_name]                                                    # + discharge / - charge
ports = [c[3:] for c in n.links.columns if c.startswith("bus") and c[3:].isdigit()]
synth = pd.Series(0.0, index=sn)
for i in ports:
    for l in n.links.index[(n.links[f"bus{i}"] == bus) & ~n.links.index.str.contains("free")]:
        synth += (-n.links_t[f"p{i}"][l]).clip(lower=0)                # delivered to the methanol bus

# periods: furthest behind / furthest ahead (full two-week periods only)
full = block.value_counts().loc[lambda s: s == B].index
k_behind = dev.groupby(block).max().loc[full].idxmax()
k_ahead  = dev.groupby(block).min().loc[full].idxmin()
periods = {"behind": block.index[block == k_behind], "ahead": block.index[block == k_ahead]}

C = {"synth": "tab:blue", "paid": "tab:purple", "behind": "tab:orange", "ahead": "tab:green"}
YMAX = 1.5 * dem.max()                                                  # flow axis limit [MWh/h]


# ===================== helpers =====================
def window(idx):
    """Period +/- PAD hours (clipped to the year) and x in days relative to period start."""
    i0, i1 = sn.get_loc(idx[0]), sn.get_loc(idx[-1])
    w = sn[max(i0 - PAD, 0): min(i1 + PAD, len(sn) - 1) + 1]
    x = (w - idx[0]) / pd.Timedelta("1D")
    return w, x


def resample(s, w, idx):
    """Mean over RES blocks within window w, aligned to period start; x in days incl. closing edge."""
    r = s.loc[w].resample(RES, origin=idx[0]).mean()
    x = (r.index - idx[0]) / pd.Timedelta("1D")
    x = np.append(x, x[-1] + pd.Timedelta(RES) / pd.Timedelta("1D"))
    return x, np.append(r.values, r.values[-1])


def mark_period(ax):
    """Grey padding outside the period, start/end lines."""
    ax.axvspan(-PAD / 24, 0, color="0.85", alpha=0.6, lw=0, zorder=0)
    ax.axvspan(B / 24, B / 24 + PAD / 24, color="0.85", alpha=0.6, lw=0, zorder=0)
    for x0, txt in [(0, "start"), (B / 24, "end")]:
        ax.axvline(x0, color="k", lw=1.0, zorder=4)
        ax.text(x0, 1.01, txt, transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=7.5)
    ax.set_xlim(-PAD / 24, B / 24 + PAD / 24)
    ax.set_xticks(range(0, B // 24 + 1, 2))


def plot_flows(ax, idx, title):
    w, _ = window(idx)
    pos = [(synth, C["synth"]), (paid.clip(lower=0), C["paid"]), (buf.clip(lower=0), C["behind"])]
    neg = [(paid.clip(upper=0), C["paid"]), (buf.clip(upper=0), C["ahead"])]

    x, _ = resample(synth, w, idx)
    bot = np.zeros(len(x))
    for s, c in pos:
        _, v = resample(s, w, idx)
        ax.fill_between(x, bot, bot + v, step="post", color=c, alpha=0.7, lw=0, zorder=2)
        bot += v
    top = bot.copy()
    bot = np.zeros(len(x))
    for s, c in neg:
        _, v = resample(s, w, idx)
        ax.fill_between(x, bot, bot + v, step="post", color=c, alpha=0.4, lw=0, hatch="///", zorder=2)
        bot += v
    _, d = resample(dem, w, idx)
    ax.step(x, d, where="post", color="k", lw=1.1, ls="--", zorder=3)
    ax.axhline(0, color="k", lw=0.6)

    # flag blocks beyond the axis
    half = pd.Timedelta(RES) / pd.Timedelta("1D") / 2
    for vals, y, mk, va in [(top[:-1], YMAX, "^", "top"), (bot[:-1], -YMAX, "v", "bottom")]:
        for xi, vi in zip(x[:-1], vals):
            if abs(vi) > YMAX:
                ax.plot(xi + half, y * 0.97, marker=mk, color="crimson", ms=5, zorder=5)
                ax.text(xi + half + 0.2, y * 0.97, f"{vi:,.0f}", fontsize=7, color="crimson", va=va)

    ax.set_ylim(-YMAX, YMAX)
    mark_period(ax)
    ax.set_xlabel(f"Days from period start ({idx[0]:%d %b})")
    ax.set_title(title, loc="left", fontweight="bold", pad=12)
    ax.grid(alpha=0.3)


def plot_dev(ax, idx, title):
    w, x = window(idx)
    d = dev.loc[w].values
    ax.axhspan(-lim, lim, color="tab:blue", alpha=0.07, zorder=0)
    ax.fill_between(x, d, where=d > 0, step="post", color=C["behind"], alpha=0.7, lw=0, zorder=2)
    ax.fill_between(x, d, where=d < 0, step="post", color=C["ahead"], alpha=0.7, lw=0, zorder=2)
    ax.step(x, d, where="post", color="k", lw=0.8, zorder=3)
    ax.axhline(0, color="k", lw=0.8)
    ax.plot([0, B / 24], [0, 0], ls="", marker="o", color="k", ms=5, zorder=5)
    ax.set_ylim(-lim * 1.1, lim * 1.1)
    mark_period(ax)
    ax.set_xlabel(f"Days from period start ({idx[0]:%d %b})")
    ax.set_title(title, loc="left", fontweight="bold", pad=12)
    ax.grid(alpha=0.3)


# ===================== figure =====================
with plt.rc_context({"font.size": 9.5, "axes.titlesize": 10, "axes.labelsize": 9.5,
                     "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5}):

    fig = plt.figure(figsize=(8.0, 11.0))
    gs = fig.add_gridspec(3, 2, height_ratios=[1, 1.15, 1.15], hspace=0.95, wspace=0.12)
    ax_a  = fig.add_subplot(gs[0, :])
    ax_b1 = fig.add_subplot(gs[1, 0]); ax_b2 = fig.add_subplot(gs[1, 1], sharey=ax_b1)
    ax_c1 = fig.add_subplot(gs[2, 0]); ax_c2 = fig.add_subplot(gs[2, 1], sharey=ax_c1)

    # ---------- (a) whole year ----------
    ax_a.fill_between(sn, dev, where=dev > 0, color=C["behind"], alpha=0.7, lw=0)
    ax_a.fill_between(sn, dev, where=dev < 0, color=C["ahead"], alpha=0.7, lw=0)
    for key, lab in [("behind", "b1, c1"), ("ahead", "b2, c2")]:
        idx = periods[key]
        ax_a.axvspan(idx[0], idx[-1], color=C[key], alpha=0.15)
        ax_a.text(idx[0] + (idx[-1] - idx[0]) / 2, 0.97, lab, transform=ax_a.get_xaxis_transform(),
                  ha="center", va="top", fontsize=8, color="0.2")
    ax_a.axhline(0, color="k", lw=0.8)
    for t in sn[::B]:
        ax_a.axvline(t, color="k", lw=0.3, alpha=0.25)
    m = max(dev.abs().max() * 1.6, 0.05)
    ax_a.set_ylim(-m, m)
    ax_a.set_xlim(sn[0], sn[-1])
    ax_a.set_ylabel("Deviation from\ndemand [GWh]")
    ax_a.set_title("(a) Use of the free buffer over the year", loc="left", fontweight="bold")
    ax_a.xaxis.set_major_locator(mdates.MonthLocator())
    ax_a.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax_a.text(0.995, 0.04,
              f"Allowed: ±{lim:.1f} GWh (one week of demand)   |   "
              f"max behind {dev.max():.2f} GWh ({dev.max()/lim:.0%})   |   "
              f"max ahead {-dev.min():.2f} GWh ({-dev.min()/lim:.0%})",
              transform=ax_a.transAxes, ha="right", va="bottom", fontsize=8,
              bbox=dict(boxstyle="round", fc="white", ec="0.8"))
    ax_a.legend(handles=[Patch(color=C["behind"], alpha=0.7, label="Behind demand (buffer covers demand)"),
                         Patch(color=C["ahead"], alpha=0.7, label="Ahead of demand (production stored in buffer)")],
                loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
    ax_a.grid(alpha=0.3)

    # ---------- (b) flows, 6-hourly ----------
    plot_flows(ax_b1, periods["behind"], "(b1) Furthest behind demand")
    plot_flows(ax_b2, periods["ahead"],  "(b2) Furthest ahead of demand")
    ax_b1.set_ylabel("Methanol flow [MWh/h, 6-h mean]\n(+ supply / − charging)")
    plt.setp(ax_b2.get_yticklabels(), visible=False)
    fig.legend(handles=[Patch(color=C["synth"], alpha=0.7, label="Methanol synthesis"),
                        Patch(color=C["paid"], alpha=0.7, label="Paid storage (discharge)"),
                        Patch(color=C["behind"], alpha=0.7, label="Free buffer (discharge)"),
                        Patch(fc=C["paid"], alpha=0.4, hatch="///", label="Paid storage (charge)"),
                        Patch(fc=C["ahead"], alpha=0.4, hatch="///", label="Free buffer (refill)"),
                        Line2D([], [], color="k", ls="--", lw=1.1, label="Methanol demand"),
                        Patch(color="0.85", alpha=0.6, label="Outside the two-week period"),
                        Line2D([], [], marker="^", color="crimson", ls="", ms=5,
                               label="Off-scale 6-h mean [MWh/h]")],
               loc="upper center", bbox_to_anchor=(0.5, ax_b1.get_position().y0 - 0.045),
               ncol=3, frameon=False)

    # ---------- (c) accumulated deviation, hourly ----------
    plot_dev(ax_c1, periods["behind"], "(c1) Accumulated deviation")
    plot_dev(ax_c2, periods["ahead"],  "(c2) Accumulated deviation")
    ax_c1.set_ylabel("Deviation from\ndemand [GWh]")
    plt.setp(ax_c2.get_yticklabels(), visible=False)
    fig.legend(handles=[Patch(color=C["behind"], alpha=0.7, label="Behind demand"),
                        Patch(color=C["ahead"], alpha=0.7, label="Ahead of demand"),
                        Patch(color="tab:blue", alpha=0.07, label=f"Allowed range (±{lim:.1f} GWh)"),
                        Line2D([], [], marker="o", color="k", ls="", ms=5,
                               label="Zero at period start and end")],
               loc="upper center", bbox_to_anchor=(0.5, ax_c1.get_position().y0 - 0.045),
               ncol=4, frameon=False)

    fig.align_ylabels([ax_a, ax_b1, ax_c1])
    fig.savefig("MeOH_relaxation.png", dpi=300, bbox_inches="tight")
    fig.savefig("MeOH_relaxation.pdf", bbox_inches="tight")
    plt.show()

print(f"Furthest behind: period from {periods['behind'][0]:%d %b}, {dev.max():.2f} GWh ({dev.max()/lim:.0%})")
print(f"Furthest ahead:  period from {periods['ahead'][0]:%d %b}, {-dev.min():.2f} GWh ({-dev.min()/lim:.0%})")







from matplotlib.lines import Line2D

# ===================== settings =====================
free, paid_name, bus = "MeOH_free_store", "MeOH_store", "MeOH"
B    = 336           # period length [h]
PAD  = 24            # hours shown before/after the period
RES  = "6h"          # resampling of flows
YMAX = None          # flow axis limit [MWh/h]; None = automatic (nothing off-scale)

sn = n.snapshots
STYLE = {"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
         "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9}

# ===================== data =====================
E   = n.stores.at[free, "e_nom"]                                        # buffer capacity [MWh]
e   = n.stores_t.e[free]                                                # buffer level [MWh]
dem = n.loads_t.p[n.loads.index[n.loads.bus == bus]].sum(axis=1)       # demand [MWh/h]
dev = E / 2 - e                                                         # [MWh]  + behind / - ahead
lim = E / 2                                                             # allowed deviation [MWh]
block = pd.Series(np.arange(len(sn)) // B, index=sn)

buf  = -n.links_t.p1["MeOH_free_discharge"] - n.links_t.p0["MeOH_free_charge"]   # + to demand / - refill
paid = n.stores_t.p[paid_name]                                                    # + discharge / - charge
ports = [c[3:] for c in n.links.columns if c.startswith("bus") and c[3:].isdigit()]
synth = pd.Series(0.0, index=sn)
for i in ports:
    for l in n.links.index[(n.links[f"bus{i}"] == bus) & ~n.links.index.str.contains("free")]:
        synth += (-n.links_t[f"p{i}"][l]).clip(lower=0)

full = block.value_counts().loc[lambda s: s == B].index
periods = {"behind": block.index[block == dev.groupby(block).max().loc[full].idxmax()],
           "ahead":  block.index[block == dev.groupby(block).min().loc[full].idxmin()]}

C = {"synth": "tab:blue", "paid": "tab:purple", "behind": "tab:orange", "ahead": "tab:green"}
POS = [(synth, C["synth"]), (paid.clip(lower=0), C["paid"]), (buf.clip(lower=0), C["behind"])]
NEG = [(paid.clip(upper=0), C["paid"]), (buf.clip(upper=0), C["ahead"])]


# ===================== helpers =====================
def window(idx):
    i0, i1 = sn.get_loc(idx[0]), sn.get_loc(idx[-1])
    w = sn[max(i0 - PAD, 0): min(i1 + PAD, len(sn) - 1) + 1]
    return w, (w - idx[0]) / pd.Timedelta("1D")


def resample(s, w, idx):
    r = s.loc[w].resample(RES, origin=idx[0]).mean()
    x = (r.index - idx[0]) / pd.Timedelta("1D")
    x = np.append(x, x[-1] + pd.Timedelta(RES) / pd.Timedelta("1D"))
    return x, np.append(r.values, r.values[-1])


def stacks(idx):
    w, _ = window(idx)
    x, _ = resample(synth, w, idx)
    top = sum(resample(s, w, idx)[1] for s, _ in POS)
    bot = sum(resample(s, w, idx)[1] for s, _ in NEG)
    return x, top, bot


if YMAX is None:
    YMAX = 1.1 * max(max(np.abs(stacks(i)[1]).max(), np.abs(stacks(i)[2]).max()) for i in periods.values())


def mark_period(ax):
    ax.axvspan(-PAD / 24, 0, color="0.85", alpha=0.6, lw=0, zorder=0)
    ax.axvspan(B / 24, B / 24 + PAD / 24, color="0.85", alpha=0.6, lw=0, zorder=0)
    for x0, txt in [(0, "start"), (B / 24, "end")]:
        ax.axvline(x0, color="k", lw=1.0, zorder=4)
        ax.text(x0, 1.01, txt, transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=8.5)
    ax.set_xlim(-PAD / 24, B / 24 + PAD / 24)
    ax.set_xticks(range(0, B // 24 + 1, 2))


def plot_flows(ax, idx, title):
    w, _ = window(idx)
    x, _ = resample(synth, w, idx)
    bot = np.zeros(len(x))
    for s, c in POS:
        _, v = resample(s, w, idx)
        ax.fill_between(x, bot, bot + v, step="post", color=c, alpha=0.75, lw=0, zorder=2)
        bot += v
    top = bot.copy()
    bot = np.zeros(len(x))
    for s, c in NEG:
        _, v = resample(s, w, idx)
        ax.fill_between(x, bot, bot + v, step="post", color=c, alpha=0.45, lw=0, hatch="///", zorder=2)
        bot += v
    _, d = resample(dem, w, idx)
    ax.step(x, d, where="post", color="k", lw=1.3, ls="--", zorder=3)
    ax.axhline(0, color="k", lw=0.6)

    # only if YMAX was set manually: label off-scale blocks clearly
    half = pd.Timedelta(RES) / pd.Timedelta("1D") / 2
    for vals, sign in [(top[:-1], 1), (bot[:-1], -1)]:
        for xi, vi in zip(x[:-1], vals):
            if abs(vi) > YMAX:
                ax.annotate(f"{vi:,.0f} MWh/h", xy=(xi + half, sign * YMAX),
                            xytext=(xi + half, sign * YMAX * 0.78), ha="center",
                            va="top" if sign > 0 else "bottom", fontsize=8.5,
                            arrowprops=dict(arrowstyle="->", lw=1, color="0.2"),
                            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="0.5"), zorder=6)

    ax.set_ylim(-YMAX, YMAX)
    mark_period(ax)
    ax.set_xlabel(f"Days from period start ({idx[0]:%d %b})")
    ax.set_title(title, loc="left", fontweight="bold", pad=14)
    ax.grid(alpha=0.3)


def plot_dev(ax, idx, title):
    w, x = window(idx)
    d = dev.loc[w].values
    ax.axhspan(-lim, lim, color="tab:blue", alpha=0.07, zorder=0)
    ax.fill_between(x, d, where=d > 0, step="post", color=C["behind"], alpha=0.75, lw=0, zorder=2)
    ax.fill_between(x, d, where=d < 0, step="post", color=C["ahead"], alpha=0.75, lw=0, zorder=2)
    ax.step(x, d, where="post", color="k", lw=0.9, zorder=3)
    ax.axhline(0, color="k", lw=0.8)
    ax.plot([0, B / 24], [0, 0], ls="", marker="o", color="k", ms=6, zorder=5)
    ax.set_ylim(-lim * 1.1, lim * 1.1)
    mark_period(ax)
    ax.set_xlabel(f"Days from period start ({idx[0]:%d %b})")
    ax.set_title(title, loc="left", fontweight="bold", pad=14)
    ax.grid(alpha=0.3)


# ===================== Figure 1: whole year =====================
with plt.rc_context(STYLE):
    fig1, ax = plt.subplots(figsize=(8.0, 3.5))
    ax.fill_between(sn, dev, where=dev > 0, color=C["behind"], alpha=0.75, lw=0)
    ax.fill_between(sn, dev, where=dev < 0, color=C["ahead"], alpha=0.75, lw=0)
    for key, lab in [("behind", "Behind"), ("ahead", "Ahead")]:
        idx = periods[key]
        ax.axvspan(idx[0], idx[-1], color=C[key], alpha=0.15)
        ax.text(idx[0] + (idx[-1] - idx[0]) / 2, 0.97, lab, transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=9, fontweight="bold", color="0.2")
    ax.axhline(0, color="k", lw=0.8)
    for t in sn[::B]:
        ax.axvline(t, color="k", lw=0.3, alpha=0.25)
    m = max(dev.abs().max() * 1.6, 1)
    ax.set_ylim(-m, m)
    ax.set_xlim(sn[0], sn[-1])
    ax.set_ylabel("Deviation from demand [MWh]")
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.text(0.995, 0.04,
            f"Allowed: ±{lim:,.0f} MWh (one week of demand)  |  "
            f"max behind {dev.max():,.0f} MWh ({dev.max()/lim:.0%})  |  "
            f"max ahead {-dev.min():,.0f} MWh ({-dev.min()/lim:.0%})",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=8.5,
            bbox=dict(boxstyle="round", fc="white", ec="0.8"))
    ax.legend(handles=[Patch(color=C["behind"], alpha=0.75, label="Behind demand (buffer covers demand)"),
                       Patch(color=C["ahead"], alpha=0.75, label="Ahead of demand (production stored in buffer)"),
                       Patch(color="0.6", alpha=0.3, label="Periods shown in detail")],
              loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False)
    ax.grid(alpha=0.3)
    fig1.savefig("MeOH_relaxation_year.png", dpi=300, bbox_inches="tight")
    fig1.savefig("MeOH_relaxation_year.pdf", bbox_inches="tight")
    plt.show()


# ===================== Figure 2: two periods in detail =====================
with plt.rc_context(STYLE):
    fig2 = plt.figure(figsize=(8.0, 10.5))
    gs = fig2.add_gridspec(2, 2, hspace=0.55, wspace=0.1)
    ax_a = fig2.add_subplot(gs[0, 0]); ax_b = fig2.add_subplot(gs[0, 1], sharey=ax_a)
    ax_c = fig2.add_subplot(gs[1, 0]); ax_d = fig2.add_subplot(gs[1, 1], sharey=ax_c)

    plot_flows(ax_a, periods["behind"], "(a) Behind demand: flows")
    plot_flows(ax_b, periods["ahead"],  "(b) Ahead of demand: flows")
    plot_dev(ax_c, periods["behind"],   "(c) Behind demand: deviation")
    plot_dev(ax_d, periods["ahead"],    "(d) Ahead of demand: deviation")

    ax_a.set_ylabel("Methanol flow [MWh/h, 6-h mean]\n(+ supply / − charging)")
    ax_c.set_ylabel("Deviation from demand [MWh]")
    plt.setp(ax_b.get_yticklabels(), visible=False)
    plt.setp(ax_d.get_yticklabels(), visible=False)

    fig2.legend(handles=[Patch(color=C["synth"], alpha=0.75, label="Methanol synthesis"),
                         Patch(color=C["paid"], alpha=0.75, label="Paid storage (discharge)"),
                         Patch(color=C["behind"], alpha=0.75, label="Free buffer (discharge)"),
                         Patch(fc=C["paid"], alpha=0.45, hatch="///", label="Paid storage (charge)"),
                         Patch(fc=C["ahead"], alpha=0.45, hatch="///", label="Free buffer (refill)"),
                         Line2D([], [], color="k", ls="--", lw=1.3, label="Methanol demand")],
                loc="upper center", bbox_to_anchor=(0.5, ax_a.get_position().y0 - 0.04),
                ncol=3, frameon=False)
    fig2.legend(handles=[Patch(color=C["behind"], alpha=0.75, label="Behind demand"),
                         Patch(color=C["ahead"], alpha=0.75, label="Ahead of demand"),
                         Patch(color="tab:blue", alpha=0.07, label=f"Allowed range (±{lim:,.0f} MWh)"),
                         Patch(color="0.85", alpha=0.6, label="Outside the two-week period"),
                         Line2D([], [], marker="o", color="k", ls="", ms=6, label="Zero at period start and end")],
                loc="upper center", bbox_to_anchor=(0.5, ax_c.get_position().y0 - 0.04),
                ncol=3, frameon=False)

    fig2.align_ylabels([ax_a, ax_c])
    fig2.savefig("MeOH_relaxation_periods.png", dpi=300, bbox_inches="tight")
    fig2.savefig("MeOH_relaxation_periods.pdf", bbox_inches="tight")
    plt.show()

print(f"Behind: period from {periods['behind'][0]:%d %b}, {dev.max():,.0f} MWh ({dev.max()/lim:.0%})")
print(f"Ahead:  period from {periods['ahead'][0]:%d %b}, {-dev.min():,.0f} MWh ({-dev.min()/lim:.0%})")



















from matplotlib.lines import Line2D

# ===================== settings =====================
free, paid_name, bus = "MeOH_free_store", "MeOH_store", "MeOH"
B    = 336           # period length [h]
PAD  = 24            # hours shown before/after the period
RES  = "6h"          # resampling of flows
YMAX = None          # flow axis limit [MWh/h]; None = automatic (nothing off-scale)

sn = n.snapshots
STYLE = {"figure.dpi": 150,
         "font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
         "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9}

# ===================== data =====================
E   = n.stores.at[free, "e_nom"]                                        # buffer capacity [MWh]
e   = n.stores_t.e[free]                                                # buffer level [MWh]
dem = n.loads_t.p[n.loads.index[n.loads.bus == bus]].sum(axis=1)       # demand [MWh/h]
dev = e - E / 2                                                         # [MWh]  + ahead / - behind demand
lim = E / 2                                                             # allowed deviation [MWh]
block = pd.Series(np.arange(len(sn)) // B, index=sn)

buf  = -n.links_t.p1["MeOH_free_discharge"] - n.links_t.p0["MeOH_free_charge"]   # + to demand / - refill
paid = n.stores_t.p[paid_name]                                                    # + discharge / - charge
ports = [c[3:] for c in n.links.columns if c.startswith("bus") and c[3:].isdigit()]
synth = pd.Series(0.0, index=sn)
for i in ports:
    for l in n.links.index[(n.links[f"bus{i}"] == bus) & ~n.links.index.str.contains("free")]:
        synth += (-n.links_t[f"p{i}"][l]).clip(lower=0)

full = block.value_counts().loc[lambda s: s == B].index
periods = {"behind": block.index[block == dev.groupby(block).min().loc[full].idxmin()],
           "ahead":  block.index[block == dev.groupby(block).max().loc[full].idxmax()]}

C = {"synth": "tab:blue", "paid": "tab:purple", "behind": "tab:orange", "ahead": "tab:green"}
POS = [(synth, C["synth"]), (paid.clip(lower=0), C["paid"]), (buf.clip(lower=0), C["behind"])]
NEG = [(paid.clip(upper=0), C["paid"]), (buf.clip(upper=0), C["ahead"])]


LBL_BEHIND = "Supply behind demand"
LBL_AHEAD  = "Supply ahead of demand"


# ===================== helpers =====================
def window(idx):
    i0, i1 = sn.get_loc(idx[0]), sn.get_loc(idx[-1])
    w = sn[max(i0 - PAD, 0): min(i1 + PAD, len(sn) - 1) + 1]
    return w, (w - idx[0]) / pd.Timedelta("1D")


def resample(s, w, idx):
    r = s.loc[w].resample(RES, origin=idx[0]).mean()
    x = (r.index - idx[0]) / pd.Timedelta("1D")
    x = np.append(x, x[-1] + pd.Timedelta(RES) / pd.Timedelta("1D"))
    return x, np.append(r.values, r.values[-1])


def stacks(idx):
    w, _ = window(idx)
    top = sum(resample(s, w, idx)[1] for s, _ in POS)
    bot = sum(resample(s, w, idx)[1] for s, _ in NEG)
    return top, bot


if YMAX is None:
    YMAX = 1.1 * max(max(np.abs(t).max(), np.abs(b).max()) for t, b in map(stacks, periods.values()))


def mark_period(ax):
    ax.axvspan(-PAD / 24, 0, color="0.85", alpha=0.6, lw=0, zorder=0)
    ax.axvspan(B / 24, B / 24 + PAD / 24, color="0.85", alpha=0.6, lw=0, zorder=0)
    for x0, txt in [(0, "start"), (B / 24, "end")]:
        ax.axvline(x0, color="k", lw=1.0, zorder=4)
        ax.text(x0, 1.01, txt, transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=8.5)
    ax.set_xlim(-PAD / 24, B / 24 + PAD / 24)
    ax.set_xticks(range(0, B // 24 + 1, 2))


def plot_flows(ax, idx, title):
    w, _ = window(idx)
    x, _ = resample(synth, w, idx)
    bot = np.zeros(len(x))
    for s, c in POS:
        _, v = resample(s, w, idx)
        ax.fill_between(x, bot, bot + v, step="post", color=c, alpha=0.75, lw=0, zorder=2)
        bot += v
    top = bot.copy()
    bot = np.zeros(len(x))
    for s, c in NEG:
        _, v = resample(s, w, idx)
        ax.fill_between(x, bot, bot + v, step="post", color=c, alpha=0.45, lw=0, hatch="///", zorder=2)
        bot += v
    _, d = resample(dem, w, idx)
    ax.step(x, d, where="post", color="k", lw=1.3, ls="--", zorder=3)
    ax.axhline(0, color="k", lw=0.6)

    # only if YMAX was set manually: label off-scale blocks clearly
    half = pd.Timedelta(RES) / pd.Timedelta("1D") / 2
    for vals, sign in [(top[:-1], 1), (bot[:-1], -1)]:
        for xi, vi in zip(x[:-1], vals):
            if abs(vi) > YMAX:
                ax.annotate(f"{vi:,.0f} MWh/h", xy=(xi + half, sign * YMAX),
                            xytext=(xi + half, sign * YMAX * 0.78), ha="center",
                            va="top" if sign > 0 else "bottom", fontsize=8.5,
                            arrowprops=dict(arrowstyle="->", lw=1, color="0.2"),
                            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="0.5"), zorder=6)

    ax.set_ylim(-YMAX, YMAX)
    mark_period(ax)
    ax.set_xlabel(f"Days from period start ({idx[0]:%d %b})")
    ax.set_title(title, loc="left", fontweight="bold", pad=14)
    ax.grid(alpha=0.3)


def plot_dev(ax, idx, title):
    w, x = window(idx)
    d = dev.loc[w].values
    ax.axhspan(-lim, lim, color="tab:blue", alpha=0.07, zorder=0)
    ax.fill_between(x, d, where=d > 0, step="post", interpolate=True,
                    color=C["ahead"], alpha=0.75, lw=0, zorder=2)
    ax.fill_between(x, d, where=d < 0, step="post", interpolate=True,
                    color=C["behind"], alpha=0.75, lw=0, zorder=2)
    ax.step(x, d, where="post", color="k", lw=0.9, zorder=3)
    ax.axhline(0, color="k", lw=0.8)
    ax.plot([0, B / 24], [0, 0], ls="", marker="o", color="k", ms=6, zorder=5)
    ax.set_ylim(-lim * 1.1, lim * 1.1)
    mark_period(ax)
    ax.set_xlabel(f"Days from period start ({idx[0]:%d %b})")
    ax.set_title(title, loc="left", fontweight="bold", pad=14)
    ax.grid(alpha=0.3)


# ===================== Figure 1: whole year =====================
with plt.rc_context(STYLE):
    fig1, ax = plt.subplots(figsize=(8.0, 3.5))
    ax.fill_between(sn, dev, where=dev > 0, interpolate=True, color=C["ahead"], alpha=0.75, lw=0)
    ax.fill_between(sn, dev, where=dev < 0, interpolate=True, color=C["behind"], alpha=0.75, lw=0)
    for key, lab in [("behind", "Behind"), ("ahead", "Ahead")]:
        idx = periods[key]
        ax.axvspan(idx[0], idx[-1], color=C[key], alpha=0.15)
        ax.text(idx[0] + (idx[-1] - idx[0]) / 2, 0.97, lab, transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=9, fontweight="bold", color="0.2")
    ax.axhline(0, color="k", lw=0.8)
    for t in sn[::B]:
        ax.axvline(t, color="k", lw=0.3, alpha=0.25)
    m = max(dev.abs().max() * 1.6, 1)
    ax.set_ylim(-m, m)
    ax.set_xlim(sn[0], sn[-1])
    ax.set_ylabel("Supply − demand\n(cumulative) [MWh]")
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.text(0.995, 0.04,
            f"Allowed: ±{lim:,.0f} MWh (one week of demand)  |  "
            f"max ahead {dev.max():,.0f} MWh ({dev.max()/lim:.0%})  |  "
            f"max behind {-dev.min():,.0f} MWh ({-dev.min()/lim:.0%})",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=8.5,
            bbox=dict(boxstyle="round", fc="white", ec="0.8"))
    ax.legend(handles=[Patch(color=C["ahead"], alpha=0.75, label=f"{LBL_AHEAD} (stored in buffer)"),
                       Patch(color=C["behind"], alpha=0.75, label=f"{LBL_BEHIND} (buffer covers demand)"),
                       Patch(color="0.6", alpha=0.3, label="Periods shown in detail")],
              loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False)
    ax.grid(alpha=0.3)
    fig1.savefig("MeOH_relaxation_year.png", dpi=300, bbox_inches="tight")
    fig1.savefig("MeOH_relaxation_year.pdf", bbox_inches="tight")
    plt.show()


# ===================== Figure 2: two periods in detail =====================
with plt.rc_context(STYLE):
    fig2 = plt.figure(figsize=(8.0, 10.5))
    gs = fig2.add_gridspec(2, 2, hspace=0.55, wspace=0.1)
    ax_a = fig2.add_subplot(gs[0, 0]); ax_b = fig2.add_subplot(gs[0, 1], sharey=ax_a)
    ax_c = fig2.add_subplot(gs[1, 0]); ax_d = fig2.add_subplot(gs[1, 1], sharey=ax_c)

    plot_flows(ax_a, periods["behind"], f"(a) {LBL_BEHIND}:\nflows")
    plot_flows(ax_b, periods["ahead"],  f"(b) {LBL_AHEAD}:\nflows")
    plot_dev(ax_c, periods["behind"],   f"(c) {LBL_BEHIND}:\ncumulative deviation")
    plot_dev(ax_d, periods["ahead"],    f"(d) {LBL_AHEAD}:\ncumulative deviation")

    ax_a.set_ylabel("Methanol flow [MWh/h, 6-h mean]\n(+ supply / − charging)")
    ax_c.set_ylabel("Supply − demand\n(cumulative) [MWh]")
    plt.setp(ax_b.get_yticklabels(), visible=False)
    plt.setp(ax_d.get_yticklabels(), visible=False)

    fig2.legend(handles=[Patch(color=C["synth"], alpha=0.75, label="Methanol synthesis"),
                         Patch(color=C["paid"], alpha=0.75, label="Paid storage (discharge)"),
                         Patch(color=C["behind"], alpha=0.75, label="Free buffer (discharge)"),
                         Patch(fc=C["paid"], alpha=0.45, hatch="///", label="Paid storage (charge)"),
                         Patch(fc=C["ahead"], alpha=0.45, hatch="///", label="Free buffer (refill)"),
                         Line2D([], [], color="k", ls="--", lw=1.3, label="Methanol demand")],
                loc="upper center", bbox_to_anchor=(0.5, ax_a.get_position().y0 - 0.04),
                ncol=3, frameon=False)
    fig2.legend(handles=[Patch(color=C["ahead"], alpha=0.75, label=LBL_AHEAD),
                         Patch(color=C["behind"], alpha=0.75, label=LBL_BEHIND),
                         Patch(color="tab:blue", alpha=0.07, label=f"Allowed range (±{lim:,.0f} MWh)"),
                         Patch(color="0.85", alpha=0.6, label="Outside the two-week period"),
                         Line2D([], [], marker="o", color="k", ls="", ms=6, label="Zero at period start and end")],
                loc="upper center", bbox_to_anchor=(0.5, ax_c.get_position().y0 - 0.04),
                ncol=3, frameon=False)

    fig2.align_ylabels([ax_a, ax_c])
    fig2.savefig("MeOH_relaxation_periods.png", dpi=300, bbox_inches="tight")
    fig2.savefig("MeOH_relaxation_periods.pdf", bbox_inches="tight")
    plt.show()

print(f"{LBL_AHEAD}:  max {dev.max():,.0f} MWh ({dev.max()/lim:.0%}), period from {periods['ahead'][0]:%d %b}")
print(f"{LBL_BEHIND}: max {-dev.min():,.0f} MWh ({-dev.min()/lim:.0%}), period from {periods['behind'][0]:%d %b}")




print(n.links)
start = pd.Timestamp(year=n.snapshots[0].year, month=11, day=19)
w = n.snapshots[(n.snapshots >= start) & (n.snapshots < start + pd.Timedelta("14D"))]

meoh = -n.links_t.p1.loc[w, "MeOH_plant"]        # methanol output [MWh/h]

fig, ax = plt.subplots(figsize=(10, 3.5), dpi=150)
ax.plot(w, meoh, color="tab:blue")
ax.set_ylabel("Methanolisation output [MWh/h]")
ax.set_title("Methanolisation, 19 Nov – 3 Dec", loc="left")
ax.set_ylim(bottom=0)
ax.grid(alpha=0.3)
ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
fig.autofmt_xdate()
fig.tight_layout()
plt.show()


print(n.links_t.p1['H2_electrolysis'])

print(n.links.efficiency['MeOH_plant'])
n.links.efficiency


capacity = n.stores.at["MeOH_free_store", "e_nom_opt"]

print("Half capacity:", 0.5 * capacity)
print("Initial:", store_level.iloc[0])
print("Final:", store_level.iloc[-1])








#Check of capex in all together run

capex_df = pd.concat([
    n.links.assign(
        component="Link",
        capacity=n.links.p_nom_opt,
        capex=n.links.p_nom_opt * n.links.capital_cost
    ),
    n.generators.assign(
        component="Generator",
        capacity=n.generators.p_nom_opt,
        capex=n.generators.p_nom_opt * n.generators.capital_cost
    )
])[["component", "capacity", "capital_cost", "capex"]]


