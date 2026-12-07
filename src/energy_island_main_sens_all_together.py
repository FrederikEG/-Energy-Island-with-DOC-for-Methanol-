# -*- coding: utf-8 -*-
"""
Created on Thu Apr 30 09:34:48 2026

@author: FEGU
"""


from energy_island_functions import *
import os
import json
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import energy_island_parameters as p


''' This script is a special version of the sensitivity analysis, that changes the sensitivity parameters all at once. The runs are defined in the energy_island_parameters script. ''' 

input_dicts_to_run = [p.inputs_dict_DNK_together]


for inputs in input_dicts_to_run:
    
    results = []                                    # Stores the main results from the different runs
    sensitivity_dict = inputs['sensitivity_dict'] # The sensitivity analysis are definded in the parameter script
    
    # assume all 'values' lists have the same length
    n_levels = len(next(iter(sensitivity_dict.values()))["values"])

    
    if inputs['country'] == 'Perfect':
        #Calculates scaling factor of offshore wind capital cost so the constant operation is not cheaper due to less installed generators.
        base_dir = Path.cwd()
        file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc"
        #Loads a network solved for CF_wind=1 at all times. USed to compare the influence of the energy coming form renewable sources.
        file_path_perfect_draft = base_dir / "outputs" / "sensitivity_analysis" / "Perfect_draft_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc"
        
        n = pypsa.Network(file_path_base)
        n_perfect_draft = pypsa.Network(file_path_perfect_draft)
        
        SF_wind = n.generators.p_nom_opt['offshorewind']/n_perfect_draft.generators.p_nom_opt['offshorewind']
    else :
        SF_wind = 1
        
        
    
    first_key = next(iter(inputs['sensitivity_dict']))
    cfg = inputs['sensitivity_dict'][first_key]

    if cfg["param_type"] == "sens_capacity":
        base_dir = Path.cwd()
        file_path_base = base_dir / "outputs" / "sensitivity_analysis" / "DNK_mpl_50_r_02_r_2_sens_E_DOC_EC_1.nc"
        n = pypsa.Network(file_path_base)
        stores_e_nom_max = n.stores.e_nom_opt.drop(['CO2_atmosphere', 'heat_store_waste'], axis=0, errors='ignore')
    else:
        stores_e_nom_max = pd.Series(p.store_limits)
    
    
    
for i in range(n_levels):

    # build dynamic params by taking the i-th value for each technology
    dynamic_params = {
        f"{spec['param_type']}_{tech}": spec["values"][i]
        for tech, spec in sensitivity_dict.items()
    }

    

    # --- Static setup ---
    n_flags = p.n_flags
    inputs_dict = inputs
    CF_wind = inputs["CF_wind"]
    network_snaps = CF_wind.index

    # Load costs and add DOC techs
    #costs = prepare_cost()
    #DOC_tech = tech_DOC()
    #costs = pd.concat([costs, DOC_tech], axis=0, sort=True)
    
    
    
    # Load costs and add DOC techs
    costs = prepare_cost()
    DOC_tech, DOC_energy, DOC_costs = tech_DOC()
    #DOC_tech = tech_DOC()
    costs = pd.concat([costs, DOC_tech], axis=0, sort=True)
    

    # Build network
    n = build_network(
        costs=costs,
        n_flags=n_flags,
        inputs_dict=inputs_dict,
        network_snaps=network_snaps,
        CF_wind=CF_wind,
        SF_wind=SF_wind,
        stores_e_nom_max=stores_e_nom_max,
        **dynamic_params
    )

    n.optimize.create_model()
    add_battery_constraints(n)
    n.optimize.solve_model(solver_name="gurobi")

    # Post-process
    scalars = post_proc(n)
    scalars["scenario_id"] = i
    scalars.update(dynamic_params)
    results.append(scalars)

    # Save network
    os.makedirs("outputs/sensitivity_analysis/", exist_ok=True)
    file_name = file_name_network(inputs_dict=inputs_dict, scalars=scalars)
    n.export_to_netcdf(
        f"outputs/sensitivity_analysis/{inputs['country']}_{file_name}.nc"
    )

    del n, inputs_dict, n_flags


    
    # Save results for sensitivity analysis 
    output_dir = 'outputs/sensitivity_analysis/sens_results'
    os.makedirs(output_dir, exist_ok=True)
    
    path_cost_links = "Sensitivity_Analysis_on_Methanol_Cost_Links_Capital_Cost"
    path_E = "Sensitivity_Analysis_on_Methanol_Cost_Energy_Consumption"
    path_capacity = "Sensitivity_Analysis_on_Methanol_Cost_Store_Capacity"
    path_cost_store = "Sensitivity_Analysis_on_Methanol_Cost_Store_and_Generator_Capital_Cost"

    param_type = next(iter(inputs['sensitivity_dict'].values())).get('param_type')
    # =========================
    # Select titles and paths
    # =========================
    if param_type == 'sens_cost':
        path_results = f"{path_cost_links}"

    elif param_type == 'sens_E':
        path_results = f"{path_E}"

    elif param_type == 'sens_capacity':
        path_results = f"{path_capacity}"

    elif param_type == 'sens_cost_store':
        path_results = f"{path_cost_store}"

    else:
        raise ValueError(f"Unknown sensitivity param_type: {param_type}")
        
    # Convert to DataFrame
    results_df = pd.DataFrame(results)

    # Identify all columns that start with "sens_" — these are the param columns
    param_cols = [col for col in results_df.columns if col.startswith("sens_")]
    # For each row, extract the one param value (you only vary one per row)
    results_df["param_value"] = results_df[param_cols].bfill(axis=1).iloc[:, 0]  # first non-NaN
    
    file_path_results = os.path.join(
        output_dir,
        f"{inputs['country']}_{path_results}.pkl"
    )
    results_df.to_pickle(file_path_results)







