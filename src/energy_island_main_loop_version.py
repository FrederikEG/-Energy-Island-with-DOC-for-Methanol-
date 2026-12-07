# -*- coding: utf-8 -*-
"""
Created on Wed Mar 18 09:35:38 2026

@author: FEGU
"""

# -*- coding: utf-8 -*-
"""
Created on Mon Jun  2 14:53:01 2025

@author: FEGU
"""

from energy_island_functions import *
import os
import json
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import energy_island_parameters as p


''' This script is used to run sensitivity analyses on an energy island. The runs are defined in the energy_island_parameters script. ''' 

input_dicts_to_run = [p.inputs_dict_DNK, 
                      p.inputs_dict_Perfect_draft, # Must be run before the regular perfect run to adjust offshore wind cost
                      p.inputs_dict_Perfect, 
                      #p.inputs_dict_DNK_el, 
                      #p.inputs_dict_DNK_cost, 
                      #p.inputs_dict_DNK_store_cost, 
                      #p.inputs_dict_DNK_store_cap_lim,
                      #p.inputs_dict_DNK_weather_year,
                      #p.inputs_dict_DNK_no_mpl,
                      #p.inputs_dict_DNK_no_ramp_lim
                      ]

for inputs in input_dicts_to_run:
    
    results = []                                    # Stores the main results from the different runs
    
    sensitivity_dict = inputs['sensitivity_dict'] # The sensitivity analysis are definded in the parameter script
    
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


 
    for tech, spec in sensitivity_dict.items():
        param_type = spec["param_type"]
        values = spec["values"]
    
        for val in values:
            # Build parameter key and value
            dynamic_params = {f"{param_type}_{tech}": val}
    
            # Static setup
            n_flags = p.n_flags
            inputs_dict = inputs
            CF_wind = inputs['CF_wind']
            network_snaps = inputs['CF_wind'].index
    
            # Load costs and add DOC techs
            costs = prepare_cost()
            DOC_tech, DOC_energy, DOC_costs = tech_DOC()
            #DOC_tech = tech_DOC()
            costs = pd.concat([costs, DOC_tech], axis=0, sort=True)
    
            # Build and solve network
            n = build_network(
                costs=costs,
                n_flags=n_flags,
                inputs_dict=inputs_dict,
                network_snaps=network_snaps,
                CF_wind= CF_wind,
                SF_wind = SF_wind,
                stores_e_nom_max = stores_e_nom_max,
                **dynamic_params
            )
            
            # Create the model so constraints can be added https://pypsa.readthedocs.io/en/stable/user-guide/optimal-power-flow.html
            
            n.optimize.create_model()
            add_battery_constraints(n)
            n.optimize.solve_model(solver_name='gurobi')
            
    
            # Post-process and collect results
            scalars = post_proc(n)
            scalars["technology"] = tech
            scalars.update(dynamic_params)
            results.append(scalars)
            
            ''' --- Save network --- '''
            file_name = file_name_network(inputs_dict=inputs_dict, scalars=scalars)
            # Create the folder if it doesn't exist
            os.makedirs('outputs/sensitivity_analysis/', exist_ok=True) # For the network
            #saved_network = n.export_to_netcdf('outputs/sensitivity_analysis/' + file_name + '.nc')
            saved_network = n.export_to_netcdf(f'outputs/sensitivity_analysis/{inputs['country']}_{file_name}.nc')
    
            # Cleanup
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


























