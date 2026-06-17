# -*- coding: utf-8 -*-
"""
Created on Wed Mar 18 09:36:10 2026

@author: FEGU
"""

# -*- coding: utf-8 -*-
"""
Created on Tue May 20 16:24:54 2025

@author: FEGU
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


#%% Inputs to the run of the model
# Variations to the model 



country = 'DNK'
USD_to_EUR = 0.91

# The natural stores, which are not stores to be built
natural_stores = ['CO2_atmosphere', 'heat_store_waste']

#Select the frequency for the model to urn
#frequency_run = '5min'
frequency_run = 'h'
RESOLUTION = 1    




# Now reading wind resources at the suggested location of the North Sea energy island 

"VESTAS V172 at north sea energy island hub 150 m"
"The time zone just be location is UTC so therefore both the local and UTC time are the same"
# The series is made for an 1 kW installatin so the electricity column is equal to CF_wind
# Skip the first 3 rows with metadata


#NS_wind_2019 = pd.read_csv(r"C:\Users\FEGU\OneDrive - COWI\Documents\data_mix\ninja_wind_56.3732_6.6566_corrected_north_sea_2019.csv", comment="#")
#NS_wind_2021 = pd.read_csv(r"C:\Users\FEGU\OneDrive - COWI\Documents\data_mix\ninja_wind_56.3732_6.6566_corrected_2021.csv", comment="#")
#NS_CF_wind_2021 = NS_wind_2021.set_index('time')[['electricity']].copy()
#NS_CF_wind_2021.rename(columns={'electricity': 'CF'}, inplace=True)
#NS_CF_wind_2021.index = pd.to_datetime(NS_CF_wind_2021.index)



#NS_CF_wind_2019 = NS_wind_2019.set_index('time')[['electricity']].copy()
#NS_CF_wind_2019.rename(columns={'electricity': 'CF'}, inplace=True)
#NS_CF_wind_2019.index = pd.to_datetime(NS_CF_wind_2019.index)

#CF_wind = NS_CF_wind_2019['CF']
#network_snaps = NS_CF_wind_2019.index


#CF_wind = NS_CF_wind_2021['CF']
#network_snaps = NS_CF_wind_2021.index
#SF = 1 # scaling factor is default 1


''' Load wind from the data folder '''


years = [2019, 2021]
wind = {}

for year in years:
    df_year = pd.read_csv(f"data/wind_{year}.csv", skiprows=3)
    df_year["time"] = pd.to_datetime(df_year["time"], utc=True)
    df_year["time"] = df_year["time"].dt.tz_convert(None)
    df_year.set_index("time", inplace=True)
    df_year.rename(columns={"electricity": "CF"}, inplace=True)


    wind[year] = df_year

# Example usage
NS_CF_wind_2019 = wind[2019]
NS_CF_wind_2021 = wind[2021]






'''   ---   Load   ---   '''
methanol_hourly_load = 26.503 #MW*hr/hr Based on a constant load that over a year maches Kassø PtX. See the calculation MathCad document MeOH_demand.
#Add a constant demand
#methanol_demand = 26.503 #MW*hr/hr Based on a constant load that over a year maches Kassø PtX. See the calculation MathCad document MeOH_demand


#Kassø only runs for 7000 hour a year. 
MeOH_flh = 7000 # Daces report
MeOH_kasso = 42000 # tonne e-methanol  - Daces report
MeOH_lhv = 5.528 # MWh/tonne

MeOH_demand_match_hour = (MeOH_kasso*MeOH_lhv)/MeOH_flh   # hourly demand - MW. This matches the Kassø capacity by the hour
MeOH_demand_match_year = (MeOH_kasso*MeOH_lhv)/8760   # hourly demand - MW. This matches the Kassø capacity by the year and assumes the plant operates every hour


methanol_demand = MeOH_demand_match_year




'''   ---   Input the network configuration   ---   '''

n_flags = {'offshorewind': True,
           'electrolyzer': True,
           'H2 storage': True,
           'MeOH': True,
           'MeOH storage': True,
           'DOC': True,
           'DOC storage': True, # Representation of the acid/base storage
           'Battery': True,
           'CO2 storage': True,  
           }




inputs_dict = {'methanol_demand': methanol_demand,
               'scenario' : 'mpl_50_r_02_r_2',
               #'scenario': 'mpl_0_r_02_r_2',
               'CO2_globalconstraint': 0,
               'natural stores': natural_stores,
               }

'''   ---   Inputs for plotting   ---   '''
#Identified days for plotting
changing_day = '2015-12-28'
calm_steady_day = '2015-10-04'
windy_steady_day = '2015-01-02'

#Day with chaning operation of DOC
DOC_change_day = '2015-01-20'

#Day to plot
day = DOC_change_day

show_wind = True            # Show the time dependent plots with CF_wind under the plot. 



#%%%%  

'''   ---   Scenario for ramp and part load   ---   '''

# Ramp rates for electrolysers are in the order of seconds - so we might ignore them https://www-sciencedirect-com.ez.statsbiblioteket.dk/science/article/pii/S036031992034725X
# For e- methanol production https://www-sciencedirect-com.ez.statsbiblioteket.dk/science/article/pii/S0263876224006439


#Building different scenarios for ramp and minimum part load

#Scenario with limits of 0
scenario_0 = {
    "DOC_EC": {
        "p_min_pu": 0, "ramp_limit_up": 0, "ramp_limit_down": 0},
    "DOC_vacuum": {
        "p_min_pu": 0, "ramp_limit_up": 0, "ramp_limit_down": 0},
    "H2_electrolysis": {
        "p_min_pu": 0, "ramp_limit_up": 0, "ramp_limit_down": 0},
    "H2_compressor": {
        "p_min_pu": 0, "ramp_limit_up": 0, "ramp_limit_down": 0},
    "MeOH_plant": {
        "p_min_pu": 0, "ramp_limit_up": 0, "ramp_limit_down": 0},
    "battery_charger": {
        "p_min_pu": 0, "ramp_limit_up": 0, "ramp_limit_down": 0},
    "battery_discharger": {
        "p_min_pu": 0, "ramp_limit_up": 0, "ramp_limit_down": 0},
        }



# Based on https://www-sciencedirect-com.ez.statsbiblioteket.dk/science/article/pii/S0196890420311997?via%3Dihub 
scenario_basic = scenario_0.copy()
scenario_basic['MeOH_plant'] = {"p_min_pu": 0.1, "ramp_limit_up": 0.2, "ramp_limit_down": 0.2}


scenario_mpl_10_r_10 = scenario_0.copy()
scenario_mpl_10_r_10['MeOH_plant'] = {"p_min_pu": 0.1, "ramp_limit_up": 0.1, "ramp_limit_down": 0.1}


scenario_mpl_50_r_50 = scenario_0.copy()
scenario_mpl_50_r_50['MeOH_plant'] = {"p_min_pu": 0.5, "ramp_limit_up": 0.5, "ramp_limit_down": 0.5}




# The limit from christians paper - the one we should use
scenario_mpl_50_r_02_r_2 = scenario_0.copy()
scenario_mpl_50_r_02_r_2['MeOH_plant'] = {"p_min_pu": 0.5, "ramp_limit_up": 0.02, "ramp_limit_down": 0.2}


# scenarios for a small "sensitivity" check on our assumptions
scenario_mpl_0_r_02_r_2 = scenario_0.copy()
scenario_mpl_0_r_02_r_2['MeOH_plant'] = {"p_min_pu": 0, "ramp_limit_up": 0.02, "ramp_limit_down": 0.2}



scenario_mpl_50_r_0_r_0 = scenario_0.copy()
scenario_mpl_50_r_0_r_0['MeOH_plant'] = {"p_min_pu": 0.5, "ramp_limit_up": 0, "ramp_limit_down": 0}






scenario = 'mpl_50_r_02_r_2' # https://www.rsc.org/suppdata/d3/ee/d3ee02951d/d3ee02951d1.pdf 

#scenario = 'mpl_0_r_02_r_2'



'''   ---   Case with optimal wind   ---   '''
#Make short snapshjots with CF wind 100%. ONly short since it doesn't change with time. 


#country = 'Perfect' # Select this and perfect wind is given to the model. This could be 

"""
if country == "Perfect":

    network_snaps = network_snaps
    SF = 1/CF_wind.mean() # scaling factor for capex to yield similar electricity price as for the real CF
    SF = 140.29537798904047/89.76376273533539 # Based on outputs from the two runs
    CF_wind = pd.Series(1, index=network_snaps)
"""    
    
    

#%%%

'''   ---   Sensitivity analysis parameters and runs   ---   '''

# In the following the parameters for the sensitivy analyses are definded


# Define one sensitivity parameter per technology
sensitivity_dict_E = {
    "DOC_EC": {
        "param_type": "sens_E",  
        "values": [1, 1.1, 1.2]
    },
    "DOC_vacuum": {
        "param_type": "sens_E",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]     
    },
    "H2_electrolysis": {
        "param_type": "sens_E",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]      
    },
    "methanolisation": {
        "param_type": "sens_E",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]     
    },
    "H2_compressor": {
        "param_type": "sens_E",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]     
    },
    "CO2_liquefaction": {
        "param_type": "sens_E",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]      
    }

}


#For the methanolisation it is assumed that any changes in the electricity input directly affects the heat bus 1-to-1 


sensitivity_dict_cost = {
    "DOC_EC": {
        "param_type": "sens_cost", 
        "values": [1, 1.1, 1.2, 0.9, 0.8]
    },
    "DOC_vacuum": {
        "param_type": "sens_cost",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]     #no resaon to run the firs with 1, since this would be the same as the initial run. 
    },
    "H2_electrolysis": {
        "param_type": "sens_cost", 
        "values": [1, 1.1, 1.2, 0.9, 0.8]     #no resaon to run the firs with 1, since this would be the same as the initial run. 
    },
    "methanolisation": {
        "param_type": "sens_cost", 
        "values": [1, 1.1, 1.2, 0.9, 0.8]     #no resaon to run the firs with 1, since this would be the same as the initial run. 
    },
    "H2_compressor": {
        "param_type": "sens_cost",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]     #no resaon to run the firs with 1, since this would be the same as the initial run. 
    },
    "CO2_liquefaction": {
        "param_type": "sens_cost",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]     #no resaon to run the firs with 1, since this would be the same as the initial run. 
    },
    "offshorewind": {
        "param_type": "sens_cost",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]
    },

}



#Sensitivity analysis for stores and generators

sensitivity_dict_store_cost = {
    "Acid_Base_store": {
        "param_type": "sens_cost_store",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]
    },
    "CO2_stored": {
        "param_type": "sens_cost_store",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]
    },
    "H2_tank": {
        "param_type": "sens_cost_store", 
        "values": [1, 1.1, 1.2, 0.9, 0.8]
    },
    "MeOH_store": {
        "param_type": "sens_cost_store",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]
    },
    "battery": {
        "param_type": "sens_cost_store",  
        "values": [1, 1.1, 1.2, 0.9, 0.8]
    },
}




#sensitivity analysis for the capacity of the technocal stores
sensitivity_dict_store_capacity_limit =  {
    "Acid_Base_store": {
        "param_type": "sens_capacity", 
        "values": [1, 0.9, 0.8]
    },
    "CO2_stored": {
        "param_type": "sens_capacity", 
        "values": [1, 0.8, 0.9]
    },
    "H2_tank": {
        "param_type": "sens_capacity",  
        "values": [1, 0.8, 0.9]
    },
    "MeOH_store": {
        "param_type": "sens_capacity", 
        "values": [1, 0.8, 0.9]
    },
    "battery": {
        "param_type": "sens_capacity",  
        "values": [1, 0.8, 0.9]
    },
}




#Simple versions to test the model

sensitivity_dict_store_capacity_limit_simple =  {
    "CO2_stored": {
        "param_type": "sens_capacity",  # or "sens_cost"
        "values": [1, 0.5]
    },
}


sensitivity_dict_simple_cost = {
    "CO2_liquefaction": {
        "param_type": "sens_cost",  # or "sens_cost"
        "values": [1,0.5]
    }}


sensitivity_dict_simple_E = {
    "DOC_EC": {
        "param_type": "sens_E",  # or "sens_cost"
        "values": [1]
    }}





# Define one sensitivity parameter per technology
sensitivity_dict_E_test = {
    "DOC_EC": {
        "param_type": "sens_E",  
        "values": [1, 5]
    },
    "DOC_vacuum": {
        "param_type": "sens_E",  
        "values": [1.1, 1.2]     #no resaon to run the firs with 1, since this would be the same as the initial run. 
    }

}




# This is to test what happens when cost are changed together
sensitivity_dict_cost_together = {
    "DOC_vacuum": {
        "param_type": "sens_cost",  
        "values": [1, 0.8, 0.6, 0.4, 0.2, 0.1]     #no resaon to run the firs with 1, since this would be the same as the initial run. 
    },
    "H2_electrolysis": {
        "param_type": "sens_cost", 
        "values": [1, 0.8, 0.6, 0.4, 0.2, 0.1]     #no resaon to run the firs with 1, since this would be the same as the initial run. 
    },
    "offshorewind": {
        "param_type": "sens_cost",  
        "values": [1, 0.8, 0.6, 0.4, 0.2, 0.1]
    },
    

}



# Optimal capacities of the technical stores from a optimization with no limit to them.
# Used to make sensitivity analyses for the size of the stores. 
# Must be updated or be made so the capcities are loaded from a run directly
"""
store_limits = {
    'Acid_Base_store': 550,
    'CO2_stored': 918,
    'H2_tank':988,
    'MeOH_store':1427,
    'battery': 40}
"""

"""
store_limits = {
'Acid_Base_store':	12.691613059298234,
'CO2_stored': 1580.0796421109826,
'H2_tank'	:1072.0960013187778,
'MeOH_store'	:2006.8582257890714,
'battery'	:43.44515844210527,
}
"""

store_limits = {
'Acid_Base_store':	1,
'CO2_stored': 1,
'H2_tank'	: 1,
'MeOH_store': 1,
'battery'	: 1,
}


#%%% color dict for plotting

color_dict = {
    "offshorewind":        "#1f77b4",  # blue
    "DOC_vacuum":          "#ff7f0e",  # orange
    "DOC_EC":              "#2ca02c",  # green
    "Acid_Base_store":     "#d62728",  # red
    "Capture_pot":         "#9467bd",  # purple
    "CO2_stored":          "#8c564b",  # brown
    "AC":                  "#e377c2",  # pink
    "H2_tank":             "#7f7f7f",  # gray
    "H2_electrolysis":     "#bcbd22",  # olive
    "H2_Electrolysis":     "#bcbd22",  # olive
    "H2_compressor":       "#17becf",  # cyan
    "H2_HP":               "#1a55FF",  # strong blue
    "H2_LP":               "#ff1493",  # deep pink
    "heat":                "#ffbb78",  # light orange
    "methanolisation":     "#98df8a",  # light green
    "MeOH_store":          "#c5b0d5",  # lavender
    "MeOH":                "#ff9896",  # light red
    "MeOH_plant":          "#aec7e8",  # light blue
    "battery":             "#c49c94",  # beige brown
    "battery_charger":     "#f7b6d2",  # light pink
    "battery_discharger":  "#dbdb8d",  # khaki
    "CO2":                 "#9edae5",  # light cyan
    "curtailment":         "#000000",  # black
    "CO2_liquefaction":    "#00cc96",  # teal
    "CO2_vaporization":    "#ff6361",  # coral red
    "heater":              "#ffa600",  # bright amber
    "heat_to_waste":       "#58508d",  # indigo
}


color_dict_CO2 = {
    'CO2 Storage Discharge': color_dict['CO2_stored'],
    'CO2 Storage Charge': color_dict['CO2_liquefaction'],          
    'CO2 Direct Consumption': color_dict['DOC_vacuum'],         
}


color_dict_H2 = {
    'H2 discharged': color_dict['H2_tank'],  
    'H2 charged':   color_dict['H2_HP'],  
    'H2 direct consumption': color_dict['H2_Electrolysis']
}


#Font sizes

fontsize_title = 20
fontsize_label = 14

# --- Folder to save ---

folder_save_Nopt = 'outputs/single_analysis/' # Where the network is stored
folder_save_opt = 'outputs/run_descriptions/' # Where the information about the run is stored


legend_name_map = {
    "offshorewind":        "Offshore Wind",  
    "DOC_vacuum":          "DOC Vacuum",  
    "DOC_EC":              "DOC EC",  
    "Acid_Base_store":     "Acid & Base Store",  
    "Capture_pot":         "Capture Potential",  
    "CO2_stored":          "CO2 Stored",  
    "AC":                  "AC",  
    "H2_tank":             "H2 Stored",  
    "H2_electrolysis":     "H2 Electrolysis",  
    "H2_Electrolysis":     "H2 Electrolysis",  
    "H2_compressor":       "H2 Compressor",  
    "H2_HP":               "H2 High Pressure",  
    "H2_LP":               "H2 Low Pressure",  
    "heat":                "Heat",  
    "methanolisation":     "Methanolisation",  
    "MeOH_store":          "MeOH Store",  
    "MeOH":                "Meoh",  
    "MeOH_plant":          "Methanolisation",  
    "battery":             "Battery",  
    "battery_charger":     "Battery Charger",  
    "battery_discharger":  "Battery Discharger",  
    "CO2":                 "CO2",  
    "curtailment":         "Curtailment",  
    "CO2_liquefaction":    "CO2 Liquefaction",  
    "CO2_vaporization":    "CO2 Vaporization",  
    "heater":              "Heater",  
    "heat_to_waste":       "Heat to Waste",  
}




#%%% build complete run scenarios

inputs_dict_DNK = {'methanol_demand': methanol_demand,
               'scenario' : 'mpl_50_r_02_r_2',
               'CO2_globalconstraint': 0,
               'natural stores': natural_stores,
               'country': "DNK",
               'CF_wind': NS_CF_wind_2019['CF'],
               'sensitivity_dict' : sensitivity_dict_simple_E,
               }


inputs_dict_DNK_el = inputs_dict_DNK.copy()
inputs_dict_DNK_el['sensitivity_dict'] = sensitivity_dict_E

inputs_dict_DNK_cost = inputs_dict_DNK_el.copy()
inputs_dict_DNK_cost['sensitivity_dict'] = sensitivity_dict_cost

inputs_dict_DNK_store_cost = inputs_dict_DNK_el.copy()
inputs_dict_DNK_store_cost['sensitivity_dict'] = sensitivity_dict_store_cost

inputs_dict_DNK_store_cap_lim = inputs_dict_DNK_el.copy()
inputs_dict_DNK_store_cap_lim['sensitivity_dict'] = sensitivity_dict_store_capacity_limit


inputs_dict_Perfect_draft = {'methanol_demand': methanol_demand,
               'scenario' : 'mpl_50_r_02_r_2',
               'CO2_globalconstraint': 0,
               'natural stores': natural_stores,
               'country': "Perfect_draft",
               'CF_wind': pd.Series(1, index=NS_CF_wind_2019['CF'].index),
               'sensitivity_dict' : sensitivity_dict_simple_E,
               }


inputs_dict_Perfect = {'methanol_demand': methanol_demand,
               'scenario' : 'mpl_50_r_02_r_2',
               'CO2_globalconstraint': 0,
               'natural stores': natural_stores,
               'country': "Perfect",
               'CF_wind': pd.Series(1, index=NS_CF_wind_2019['CF'].index),
               'sensitivity_dict' : sensitivity_dict_simple_E,
               }


#Scenarios to test assumptions for the reference scenario
inputs_dict_DNK_weather_year = {'methanol_demand': methanol_demand,
               'scenario' : 'mpl_50_r_02_r_2',
               'CO2_globalconstraint': 0,
               'natural stores': natural_stores,
               'country': "DNK_weather_year",
               'CF_wind': NS_CF_wind_2021['CF'],            # Uses different weather year
               'sensitivity_dict' : sensitivity_dict_simple_E,
               }

inputs_dict_DNK_no_mpl = {'methanol_demand': methanol_demand,
               'scenario' : 'mpl_0_r_02_r_2',
               'CO2_globalconstraint': 0,
               'natural stores': natural_stores,
               'country': "DNK_no_mpl",
               'CF_wind': NS_CF_wind_2019['CF'],
               'sensitivity_dict' : sensitivity_dict_simple_E,
               }


inputs_dict_DNK_no_ramp_lim = {'methanol_demand': methanol_demand,
               'scenario' : 'mpl_50_r_0_r_0',
               'CO2_globalconstraint': 0,
               'natural stores': natural_stores,
               'country': "DNK_no_ramp_lim",
               'CF_wind': NS_CF_wind_2019['CF'],
               'sensitivity_dict' : sensitivity_dict_simple_E,
               }



# This is to test what happens when cost are changed together
inputs_dict_DNK_together = {'methanol_demand': methanol_demand,
               'scenario' : 'mpl_50_r_02_r_2',
               'CO2_globalconstraint': 0,
               'natural stores': natural_stores,
               'country': "DNK_together",
               'CF_wind': NS_CF_wind_2019['CF'],
               'sensitivity_dict' : sensitivity_dict_cost_together,
               }

