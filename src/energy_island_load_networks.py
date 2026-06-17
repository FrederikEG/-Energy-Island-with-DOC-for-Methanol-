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

file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc"

#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_no_mpl_mpl_0_r_02_r_2_sens_E_DOC_EC_1.nc"
#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_capacity_CO2_stored_1.nc"

#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_capacity_battery_0.8.nc"






operation_loop_plots = False # Loop through the operation
sankey = False
browser_operation=False


#Of the plant is only driven by curtailed electricity
#file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "curtailment_mpl_50_r_50_sens_E_methanolisation_1.nc"


#Loads a network solved for CF_wind=1 at all times. USed to compare the influence of the energy coming form renewable sources.
file_path_perfect = base_dir / "outputs" / "sensitivity_analysis" / "Perfect_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc"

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


#Process the optimized results to right format
results = post_proc(n)
results_perfect = post_proc(n_perfect)




""" ---   Other stuff   ---   """



'''   ---   Energy cost of CO2 abatement   ---   '''
# This only look at the CO2 which is used in the production of MeOH and therefore also released when the MeOH is burned. 
# However, it could be CO2 neutral and therfore, this amount of CO2 is abated compared to fossil MeOH if only the releas from combustion is considered 
energy_cost_CO2_abatement = n.generators_t.p['offshorewind'].sum() / results['prod_CO2_tCO2'] # MWh/tCO2


CO2_combustion = results['prod_CO2_tCO2']/results['prod_MeOH_tMeOH']




 # !!!!! This does not take the energy consumption into account in the right way 
 # - maybe we should not do anything about the energy consuymption since the energy island is made from additional energy. If we also reduce the energy consumption this would make the island look even better. 
# The convensional production of MeOH with SMR has emissions.  
# https://www-sciencedirect-com.ez.statsbiblioteket.dk/science/article/pii/S0360319925031830#bib3

# Well-to-tank emissions 
#SMR_MeOH_WTT_CO2 = 1.80 #tCO2/tMeOH
#SMR_MeOH_WTW_CO2 = CO2_combustion+SMR_MeOH_WTT_CO2  

# Energy cost of abated CO2 when comparing to SMR (including production and assuming the energy island to be carbon neutral) 

#energy_cost_CO2_abatement_SMR = n.generators_t.p['offshorewind'].sum()/(SMR_MeOH_WTW_CO2*results['prod_MeOH_tMeOH'])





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

        #plt.show()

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
    ax2.set_xlabel("Month")
    ax2.set_ylim(0, 1)  # CF is typically 0–1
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
        ax2.set_xlabel("Date")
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
    ax2.set_xlabel("Month")
    ax2.set_ylim(0, 1)  # CF is typically 0–1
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
        ax2.set_xlabel("Date")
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





#%%%
if load_sensitivity_analysis == True:
    
    ''' ---   Sensitivity analysis load   ---   '''
    
    output_dir = 'outputs/sensitivity_analysis/sens_results'
    
    file_path_plot_sens = base_dir / "outputs" / "sensitivity_analysis" / "plots" 
    os.makedirs(file_path_plot_sens, exist_ok=True)
    
    
    # The different sensitivity analysis:
    paths = {
        #'path_cost_links': f"{p.country}_{'Sensitivity_Analysis_on_Methanol_Cost_Links_Capital_Cost'}",
        #'path_E': f"{p.country}_{'Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption'}",
        #'path_capacity': f"{p.country}_{'Sensitivity_Analysis_on_Methanol_Cost_Store_capacity'}",
        #'path_cost_store': f"{p.country}_{'Sensitivity_Analysis_on_Methanol_Cost_Store_and_Generator_Capital_Cost'}"
        
        #Every thing
        #'path_E': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        #'path_cost_links': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Links_Capital_Cost',
        #'path_cost_store':'DNK_Sensitivity_Analysis_on_Methanol_Cost_Store_and_Generator_Capital_Cost',
        #'path_capacity' : 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Store_Capacity',
        #'path_E_weather_year': 'DNK_weather_year_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        #'path_E_no_ramp_lim': 'DNK_no_ramp_lim_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        #'path_E_no_mpl': 'DNK_no_mpl_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        
        
        #Subset
        'path_E': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption',
        'path_cost_links': 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Links_Capital_Cost',
        'path_cost_store':'DNK_Sensitivity_Analysis_on_Methanol_Cost_Store_and_Generator_Capital_Cost',
        'path_capacity' : 'DNK_Sensitivity_Analysis_on_Methanol_Cost_Store_Capacity',

        
        
    }
        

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
    
    installed_cap_sensitivity = sens_plot_df[['p_nom_H2_electrolysis_MW_H2','p_nom_MeOH_MW_MeOH', 'p_nom_DOC_vacuum_tCO2_h', 'p_nom_H2_compressor_MW_H2', 'p_nom_battery_charger_MW_e','p_nom_CO2_liquefaction_MW_e', 'p_nom_wind_MW_e' ]]
    installed_cap_sensitivity_base = installed_cap_sensitivity.loc[0]
    
    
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


def plot_figures_paper(n, show_plot=False, load_sensitivity_analysis=False, include_title = False):
    methanol_price_compare(show_plot=show_plot)
    installed_capacity_plot(show_plot=show_plot)
    store_capacity_hours_plot(show_plot=show_plot)
    plot_H2_distribution(show_plot=show_plot)
    plot_CO2_distribution(show_plot=show_plot)
    plot_el_distribution(show_plot=show_plot)
    plot_capital_cost(show_plot=show_plot)
    #plot_duration_curve_comp(n, p.color_dict, components='generators', file_path_plot=file_path_plot)
    plot_duration_curve_comp(n, p.color_dict, components=['links', 'generators'],exclude=['heat_to_waste', 'CO2_vaporization'], file_path_plot=file_path_plot)
    #plot_duration_curve_comp(n, p.color_dict, components='stores', file_path_plot=file_path_plot)
    #plot_sankey_diagram(n)
    if load_sensitivity_analysis == True:
        tornado_test = plot_tornado(sens_plot_df=combined_df, show_plot=show_plot, top_n = 10)
        plot_tornado_old(combined_df)
        tornado_test_new = plot_tornado_new(sens_plot_df=combined_df, show_plot=True, top_n = 10)


plot_figures_paper(n,show_plot=False, load_sensitivity_analysis=False)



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
CF_all = plot_duration_curve_comp(n, p.color_dict, components=['links', 'generators'],exclude=['heat_to_waste', 'CO2_vaporization'], file_path_plot=file_path_plot) 
mean_CF_links = CF_all["links"].mean(axis=0)
mean_CF_generator = CF_all["generators"].mean(axis=0)

for k in MeOH_price: # Convert to €/kg
    MeOH_price[k] /= 1000




