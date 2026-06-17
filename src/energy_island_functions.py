# -*- coding: utf-8 -*-
"""
Created on Tue Mar 17 12:24:08 2026

@author: FEGU
"""

# -*- coding: utf-8 -*-
"""
Created on Tue May 20 15:37:52 2025

@author: FEGU
"""
#Parameter script

# -*- coding: utf-8 -*-
"""
Created on Mon May 19 13:47:05 2025

@author: FEGU
"""

# -*- coding: utf-8 -*-
"""
Created on Tue May 13 16:18:06 2025

@author: FEGU
"""
#%%% Load packages
import matplotlib.pyplot as plt
import pypsa
import math
import pandas as pd
import numpy as np
import re
import seaborn as sns
import pypsatopo # Topolygy representation of the PyPSA network 

import energy_island_parameters as p # Allows easy import of data and parameters

import load_custom_cost as cc


#%%% Read cost and performance


def annuity_func(r, n):
    return r / (1.0 - 1.0 / (1.0 + r) ** n)



def prepare_cost(): 
    year = 2030
    url = f"https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_{year}.csv"
    costs = pd.read_csv(url)
    costs = pd.read_csv(url, index_col=[0, 1])


    
    # Add costom costs
    cost_custom =cc.CO2_liquefaction_cost(year)
    costs = pd.concat([costs,cost_custom])
   
    
    costs.loc[costs.unit.str.contains("/kW"), "value"] *= 1e3
    costs.unit = costs.unit.str.replace("/kW", "/MW")
    
    
    
    defaults = {
        "FOM": 0,
        "VOM": 0,
        "efficiency": 1,
        "fuel": 0,
        "investment": 0,
        "lifetime": 25,
        "CO2 intensity": 0,
        "discount rate": 0.07,
    }
    costs = costs.value.unstack().fillna(defaults)
    
    costs["marginal_cost"] = costs["VOM"] + costs["fuel"] / costs["efficiency"]     # This model doesn't hold any tachnologies that uses fuel.
    
    
    
    annuity = costs.apply(lambda x: annuity_func(x["discount rate"], x["lifetime"]), axis=1)
    
    costs["capital_cost"] = (annuity + costs["FOM"] / 100) * costs["investment"]
    
    return costs


#%%% Add generator


def add_offshore_wind(n, costs, CF_wind, n_flags, sens_cost_offshorewind=1, SF=1):
    bus_name = 'electricity_bus'

    if n_flags.get('offshorewind', False):

        if bus_name not in n.buses.index:
            n.add("Bus", bus_name, carrier='AC', unit='MW')

        if "offshorewind" not in n.carriers.index:
            n.add("Carrier", name="offshorewind", CO2_emissions=0, color=p.color_dict['offshorewind'])
            
        

        if "offshorewind" not in n.generators.index:
            n.add(
                "Generator",
                "offshorewind",
                bus=bus_name,
                carrier="offshorewind",
                p_max_pu=CF_wind,
                capital_cost= sens_cost_offshorewind*costs.at["offwind", "capital_cost"]*SF,
                marginal_cost=costs.at["offwind", "marginal_cost"],
                efficiency=costs.at["offwind", "efficiency"],
                p_nom_extendable=True,
            )
            
    return n


#%%% 

def tech_DOC(USD_to_EUR=0.91):
   
    """
    Calculate the cost and energy consumption of DOC (Direct Ocean Capture)
    and return results as a Pandas DataFrame.
    
    #DOC   https://github.com/PyPSA/pypsa-eur/blob/master/scripts/prepare_sector_network.py

    # Energy consumptions of DOC from A Direct Coupled Electrochemical System for  Capture and Conversion of CO2 from Oceanwater supplamentary information


    Parameters:
    - USD_to_EUR (float): Currency conversion rate from USD to EUR.
    - cost_factor_step1 (float): Scaling factor for step 1 costs.
    - cost_factor_step2 (float): Scaling factor for step 2 costs.

    Returns:
    - pd.DataFrame: DataFrame with cost and energy data for each step.
    """
   
    
    # --- Energy Consumptions from Digdaya (MWh/t_CO2) and calculations ---
    
    energy_input_DOC = {
       'E_EC_acid'    : 0.0222,   #[MWh/m^3 acid] #Thermodynamic limit for acid production 
       'E_pre_degas'  : 0.014,    #MWh/t_CO2
       'E_intake'     : 2.37,     #MWh/t_CO2
       'E_vacuum'     : 0.059,    #MWh/t_CO2
       'E_PT'         : 1.661,    #MWh/t_CO2
       'E_cooling'    : 0.002,    #MWh/t_CO2
       'E_pump_MPED'  : 3.6e-5,   #Mwh/m^3 acid
       'E_pump_degas' : 0.26      #MWh/t_CO2
       } 
    
   #Calculated cost
   #installed cost are based on a cost factor. 
   # Contingency and owners cost are not included 
   
    # Operation and maintenance is assumed to be 3.12% of capex per year
   
   
    # The two steps
    E_DOC_step1 = energy_input_DOC['E_EC_acid'] + energy_input_DOC['E_pump_MPED'] # MWh/m^3 acid
    E_DOC_step2 = energy_input_DOC['E_intake'] + energy_input_DOC['E_pre_degas'] + energy_input_DOC['E_PT'] + energy_input_DOC['E_vacuum'] + energy_input_DOC['E_cooling'] + energy_input_DOC['E_pump_degas'] #MWh/t_CO2


    cost_input_DOC = {
        'cost_pump_ED'      : 2.968e3,                          #EUR/m3(acid)/h  2020 adjusted include motor
        'cost_pump_plant'   : 3.033e6,                          #EUR/t_CO2/h 2020 adjusted include motor
        'cost_intake'       : 36.352e6,                         #EUR/t_CO2/h 2020 adjusted. Capital cost estimation - no cost factor applied 
        'cost_ED'           : 9.732e4,                          #EUR/m^3(acid)/h
        'cost_membrane'     : (6051701 * USD_to_EUR) / 0.88,    #EUR/t_CO2/h 
        'cost_WC'           : (143917 * USD_to_EUR) / 0.88,     #EUR/t_CO2/h 
        'cost_VP'           : (2430409 * USD_to_EUR) / 0.88,    #EUR/t_CO2/h  
        'cost_VPC'          : (573175 * USD_to_EUR) / 0.88,     #EUR/t_CO2/h 
        }
    
    
    #step 1
    capital_cost_DOC_ED = (annuity_func(0.07,5)+0.0312)*cost_input_DOC['cost_ED']
    capital_cost_pump_ED = (annuity_func(0.07,25)+0.0312)*cost_input_DOC['cost_pump_ED']
    capital_cost_DOC_step_1 = capital_cost_DOC_ED+capital_cost_pump_ED
    cost_DOC_EC_no_annuity = cost_input_DOC['cost_ED']+cost_input_DOC['cost_pump_ED']
    
    
    #step 2
    cost_DOC_step2_no_VP_membrane = (cost_input_DOC['cost_intake'] 
                                     + cost_input_DOC['cost_VPC'] 
                                     + cost_input_DOC['cost_WC'] 
                                     + cost_input_DOC['cost_pump_plant'])
    
    capital_cost_step2_no_VP_membrane = (annuity_func(0.07,25)+0.0312)*cost_DOC_step2_no_VP_membrane
    capital_cost_VP = (annuity_func(0.07,10)+0.0312)*cost_input_DOC['cost_VP']
    capital_cost_membrane = (annuity_func(0.07,5)+0.0312)*cost_input_DOC['cost_membrane']
    capital_cost_DOC_step_2 = capital_cost_step2_no_VP_membrane+capital_cost_VP+capital_cost_membrane
    
    cost_DOC_vacuum_no_annuity = (cost_input_DOC['cost_intake'] 
                                  + cost_input_DOC['cost_VPC'] 
                                  + cost_input_DOC['cost_WC'] 
                                  + cost_input_DOC['cost_pump_plant'] 
                                  + cost_input_DOC['cost_VP'] 
                                  + cost_input_DOC['cost_membrane'])


    # --- Create DataFrame ---
    
    
    df = pd.DataFrame({
        "technology": ["DOC_EC_acid", "DOC_vacuum"],
        "investment": [0, 0], 
        "electricity-input": [E_DOC_step1, E_DOC_step2],
        "FOM": [0, 0],
        "VOM": [0,0],
        "efficiency": [0,0],
        "fuel": [0,0],
        "lifetime": [0,0],
        "CO2 intensity": [0,0],
        "discount rate": [0,0],
        "capital_cost": [capital_cost_DOC_step_1,capital_cost_DOC_step_2]
        
    })
    
    df = df.set_index('technology')
   
    return df



#%%% Add links


def add_DOC(n, n_flags, costs,  DOC_tech, stores_e_nom_max, tech_df,sens_E_CO2_liquefaction=1, sens_E_DOC_EC=1, sens_cost_DOC_EC=1, sens_E_DOC_vacuum=1, sens_cost_DOC_vacuum=1,sens_cost_CO2_liquefaction=1, sens_cost_store_CO2_stored=1, sens_cost_store_Acid_Base_store=1, sens_capacity_CO2_stored=np.inf, sens_capacity_Acid_Base_store=np.inf ):
    
    """
    Adds Direct Ocean Capture to the network.
    """
    
   # costs = pd.concat([costs, DOC_tech], axis=0, sort=True)


    bus_list = ['CO2_stored', 'CO2_atmosphere', 'electricity_bus', 'CO2_captured', 'Acid_Base']
    unit_list = ['t/h', 't/h', 'MW', 't/h', 'm3/h']
    
    carrier_list = ['CO2_stored', 'CO2', 'AC', 'DOC_vacuum', 'DOC_EC', 'CO2_liquefaction', 'Acid_Base_store', 'CO2_vaporization', 'heater']
    carrier_CO2_emission_list = [0, -1.0, 0, 0, 0, 0, 0, 0]  # in t/MWh or t/h, as relevant
    colors = [p.color_dict[carrier] for carrier in carrier_list]
    

    if n_flags.get('DOC', False):
        
        
        # --- Add missing carriers with CO2_emissions and colors ---
        existing_carriers = n.carriers.index.values
        for carrier, co2, color in zip(carrier_list, carrier_CO2_emission_list, colors):
            if carrier not in existing_carriers:
                n.add('Carrier', name=carrier, CO2_emissions=co2, color=color)
        
        
        # add required buses if not in the network
        add_buses = list(set(bus_list) - set(n.buses.index.values))
        idx_add = [bus_list.index(i) for i in add_buses]
        
        if add_buses:
            for i in idx_add:
                n.add('Bus',
                      bus_list[i],
                      carrier=carrier_list[i],
                      unit=unit_list[i])

        
        
        '''   ---   New DOC_vacuum   ---   '''
        E_DOC_vacuum = costs.at["DOC_vacuum", "electricity-input"]*sens_E_DOC_vacuum
        Acid_Base_consumption = 26 # m^3 acid / tonne CO2. See mathcad calculations. Based on extraction at pH 4.6 
        
        cap_cost_DOC_vacuum = costs.at['DOC_vacuum', "capital_cost"]*sens_cost_DOC_vacuum
        # Add the vacuum stripping and compression of CO2 
        n.add(
            "Link",
            "DOC_vacuum",
            bus0="CO2_atmosphere",
            bus1 = "CO2_captured",
            bus2 = "Acid_Base",
            bus3="electricity_bus",
            carrier = "DOC_vacuum",
            efficiency= 1,
            efficiency2 = -Acid_Base_consumption, #m^3 acid / tonne CO2
            efficiency3 = - E_DOC_vacuum,  #MWh / tonne CO2 
            p_nom_extendable=True,
            p_min_pu = tech_df.at['DOC_vacuum','p_min_pu'],
            #p_nom = 0.8,
            capital_cost = cap_cost_DOC_vacuum # [EUR/(tCO2/h)]. Not divided by E_DOC_step2 since capture_pot is bus0
        )
        


        
        '''   ---  New link for DOC_EC   ---   '''
        E_DOC_EC_acid = costs.at["DOC_EC_acid", "electricity-input"]*sens_E_DOC_EC
        cap_cost_DOC_EC_acid = (costs.at["DOC_EC_acid", "capital_cost"]/ costs.at["DOC_EC_acid", "electricity-input"])*sens_cost_DOC_EC  # Divided to reflect the bus 0. EUR/MW_e. Sensitivity only applies to the cost parameter, so a combination of cost and energy consumption not would give a cost increase.
        
        
        # Add the electrochemical part of DOC (DOC_EC).
        n.add(
            "Link",
            "DOC_EC",
            bus0="electricity_bus",
            bus1 = "Acid_Base",
            carrier = "DOC_EC",
            efficiency=1/E_DOC_EC_acid,
            p_nom_extendable=True,
            p_min_pu = tech_df.at['DOC_EC','p_min_pu'],
            capital_cost = cap_cost_DOC_EC_acid  # Divided to reflect the bus 0. EUR/MW_e
        )
        
        
    
        # Add the intermediate acid storage.  
        if n_flags.get('DOC storage', False):
        
            
            '''   ---   New store for acid and base   ---   '''
            
            e_min_pu_CP = 0.01 # The minimum level of stored acid. 0.01 is just set to reflect that it can't be emptied complitly. 
            
            #Setting the maximum stored CO2
            e_nom_max_Capture_pot = stores_e_nom_max['Acid_Base_store']*sens_capacity_Acid_Base_store
            
            #Acid_Base_capital_cost = annuity_func(0.07, 25)*500   #  €/m^3  https://nworbmot.org/energy/brown-ireland.pdf) based on the methanol store cost which conservatively has been converted to volume with HHV. This cost is multiplied with 2 since both an aciad and a base store is needed. See the mathcad calculation
            #n.add("Bus", "Capture_pot", carrier = "Capture_pot")
            #This must have some cost, since this represent both HCL and NaOH storage. 
            
            
            ''' Adjustment of currency '''
            # https://toweringskills.com/financial-analysis/cost-indices/
            CEPCI_2012=584.6
            CEPCI_2020=596.2
            
            Acid_Base_capital_cost_pypsa = 2*costs.at["General liquid hydrocarbon storage (product)", "capital_cost"]*(CEPCI_2020/CEPCI_2012) #EUR/m3 - multiplied with 2 to cover cost for both an acid and base stoarge
            
            n.add("Store", 
                  "Acid_Base_store", 
                  bus="Acid_Base",
                  carrier = "Acid_Base_store",
                  e_nom_extendable=True, 
                  e_nom_max=e_nom_max_Capture_pot,
                  e_cyclic = True, 
                  e_min_pu=e_min_pu_CP,
                  capital_cost= sens_cost_store_Acid_Base_store * Acid_Base_capital_cost_pypsa) 
            

            
        # Add the intermediate CO2 storage.  
        if n_flags.get('CO2 storage', False):
            
            
            CEPCI_2004 = 444.2
            CEPCI_2024 = 799.1 # Average of jan-jun
            #E_CO2_liquefaction=costs.at["CO2 liquefaction", "electricity-input"]*sens_E_CO2_liquefaction
            # cost_CO2_liquefaction = costs_isa.at["CO2 liquefaction small", "capital_cost"]*sens_cost_CO2_liquefaction * (CEPCI_2020/CEPCI_2024)  # PyPSA data has nothing on marginal cost
            
            
            #Cost and consumption from DEA 2030
            inst_cost_liquefaction = 1.33e6  # €/tCO2/h
            cap_cost_CO2_liquefaction = costs.at["Liquefaction biogas plant retrofit", "capital_cost"]*sens_cost_CO2_liquefaction*CEPCI_2020/CEPCI_2024
            E_CO2_liquefaction = 0.129 # MWh/tCO2 includes drying
            

            n.add(
                    "Link",
                    "CO2_liquefaction",
                    bus0="CO2_captured",
                    bus1="CO2_stored",
                    bus2="electricity_bus",
                    bus3="heat_bus",
                    carrier="CO2_liquefaction",
                    efficiency=1, #captured to stored
                    efficiency2=-costs.at["Liquefaction biogas plant retrofit", "electricity-input"]*sens_E_CO2_liquefaction,
                    efficiency3 = costs.at["Liquefaction biogas plant retrofit", "heat-output"],
                    capital_cost=cap_cost_CO2_liquefaction,
                    p_nom_extendable=True,
                    lifetime=20, 
                    
                    
)
            
            #cost are in currency 2015 
            ''' Adjustment of currency '''
            # https://toweringskills.com/financial-analysis/cost-indices/
            CEPCI_2015=556.8
            CEPCI_2020=596.2
            n.add(
                "Link",
                "heater",
                bus0="electricity_bus",
                bus1 = "heat_bus",
                carrier = "heater",
                efficiency= costs.at["central resistive heater", "efficiency"],
                p_nom_extendable=True,
                marginal_cost = costs.at["central resistive heater", "VOM"]*costs.at["central resistive heater", "efficiency"]*(CEPCI_2020/CEPCI_2015), 
                capital_cost = costs.at["central resistive heater", "capital_cost"]*costs.at["central resistive heater", "efficiency"]*(CEPCI_2020/CEPCI_2015) 
            )
            
            
            #Setting the maximum stored CO2
            e_nom_max_CO2_stored = stores_e_nom_max['CO2_stored']*sens_capacity_CO2_stored
            
            
            CEPCI_2013=567.3
            n.add("Store", 
                  "CO2_stored", 
                  bus="CO2_stored",
                  carrier = "CO2_stored",
                  e_nom_extendable=True, 
                  e_nom_max = e_nom_max_CO2_stored,
                  e_cyclic = True, 
                  e_min_pu=0,
                  capital_cost = sens_cost_store_CO2_stored * costs.at["CO2 storage tank", "capital_cost"] * (CEPCI_2020/CEPCI_2013) 
                  )
            
            
            
            ''' vaporization '''
            # It is assumed that the liquid CO2 can be vaporized with heat from the ambient. 
            # Therefore, this process is modelled as free both regarding cost and energy. 
            # In reality a heat exchanger or similar would be installed. 
            # This allow CO2 not to go through the liquefaction.
            
            n.add(
                "Link",
                "CO2_vaporization",
                bus0="CO2_stored",
                bus1 = "CO2_captured",
                carrier = "CO2_vaporization",
                efficiency=1,
                p_nom_extendable=True,
                capital_cost = 0
            )

            

    return n




def add_electrolysis(n, n_flags, costs, tech_df, stores_e_nom_max, sens_E_H2_electrolysis=1, sens_cost_H2_electrolysis=1, sens_cost_H2_compressor= 1,sens_E_H2_compressor=1, sens_cost_store_H2_tank=1, sens_capacity_H2_tank=np.inf):
            

    """
    Adds electrolysis technology parameters and sensitivities to the energy system model.

    Parameters:
    ----------
    n : pypsa.Network
        The PyPSA network object where components are being added or modified.

    n_flags : dict
        Dictionary of boolean flags controlling which components or technologies are included.

    costs : dict or pandas.DataFrame
        Cost parameters for various components in the model.

    ##########tech_df : pandas.DataFrame
    #########    Technology parameters including efficiencies, lifetimes, and other characteristics.

    sens_E_H2_electrolysis : float, optional (default=1)
        Sensitivity factor for electricity consumption of hydrogen electrolysis.
        A value of 1 means no sensitivity applied.

    sens_cost_H2_electrolysis : float, optional (default=1)
        Sensitivity factor for capital cost of hydrogen electrolysis units.
        A value of 1 means no sensitivity applied.

    sens_cost_H2_Tank : float, optional (default=1)
        Sensitivity factor for the capital cost of hydrogen storage tanks.
        A value of 1 means no sensitivity applied.

    sens_capacity_H2_Tank : float, optional (default=np.inf)
        Maximum allowed capacity for hydrogen storage tanks.
        Defaults to unlimited (infinity).

    Returns:
    -------
    None
        Modifies the `n` network object in place by adding or updating components related to hydrogen electrolysis.
    """
    
    bus_list = ['H2_HP', 'H2_LP', 'heat_bus', 'electricity_bus']
    unit_list = ['MW', 'MW', 'MW', 'MW']  
    

    carrier_list = ['H2_HP', 'H2_LP', 'heat', 'AC', 'H2_tank', 'H2_electrolysis','H2_compressor']
    carrier_CO2_emission_list = [0, 0, 0, 0, 0, 0, 0]  # in t/MWh, assumed neutral
    colors = [p.color_dict[carrier] for carrier in carrier_list]
    
    
    if n_flags.get('electrolyzer', False):
    
        # --- Add missing carriers with CO2_emissions and colors ---
        existing_carriers = n.carriers.index.values
        for carrier, co2, color in zip(carrier_list, carrier_CO2_emission_list, colors):
            if carrier not in existing_carriers:
                n.add('Carrier', name=carrier, CO2_emissions=co2, color=color)    
    
        # --- Add missing buses ---
        existing_buses = n.buses.index.values
        add_buses = list(set(bus_list) - set(existing_buses))
        idx_add = [bus_list.index(i) for i in add_buses]
    
        if add_buses:
            for i in idx_add:
                n.add('Bus',
                      name=bus_list[i],
                      carrier=carrier_list[i],
                      unit=unit_list[i])
                
        # Check if the store "heat store" exists; if not, add it
        # the heat needs to go somewhere
        if "heat_store_waste" not in n.stores.index:
            n.add("Store",
                  name="heat_store_waste",
                  e_nom_extendable=True,
                  e_min_pu=-1,
                  bus="heat_bus_waste")

        
        E_H2_compressor = costs.at["hydrogen storage compressor","compression-electricity-input"]*sens_E_H2_compressor
        cost_H2_compressor = costs.at["hydrogen storage compressor", "capital_cost"]*sens_cost_H2_compressor # No marginal cost in PyPSA data
        n.add("Link",
              "H2_compressor",  
              bus0 = "H2_LP",
              bus1 = "H2_HP",
              bus2 = "electricity_bus",
              carrier = "H2_compressor",
              p_nom_extendable = True,
              p_min_pu = tech_df.at['H2_compressor','p_min_pu'],
              efficiency = 1,
              efficiency2 = - E_H2_compressor,
              capital_cost = cost_H2_compressor
              )
        

        # https://pmc.ncbi.nlm.nih.gov/articles/PMC10957409/#bib0039
        electricity_H2 = (1/costs.at["electrolysis", "efficiency"])+0.002
        efficiency_H2 = 1/electricity_H2

        marginal_cost_water = 0.774 # EUR/MWh_H2

         #Electrolysis with heat
        n.add("Link",
              "H2_electrolysis", 
              bus0 = "electricity_bus",
              bus1 = "H2_LP",     
              bus2 = "heat_bus",
              carrier = "H2_Electrolysis",
              p_nom_extendable = True,
              p_min_pu = tech_df.at['H2_electrolysis','p_min_pu'],
              #ramp_limit_start_up = 0.66,   # 20 min. https://ris.utwente.nl/ws/files/249961465/1_s2.0_S036031992034725X_main.pdf
              #ramp_limit_shut_down = 0.66,
              efficiency = min(1, efficiency_H2 / sens_E_H2_electrolysis), #efficiency can't go above 1
              efficiency2 = costs.at["electrolysis","efficiency-heat"]*sens_E_H2_electrolysis,
              capital_cost = costs.at["electrolysis", "capital_cost"]*sens_cost_H2_electrolysis, # No marginal cost in PyPSA data,
              marginal_cost = marginal_cost_water
          )


        
        if n_flags.get('H2 storage', False):
            
            #Setting the maximum stored CO2
            e_nom_max_H2_Tank = stores_e_nom_max['H2_tank']*sens_capacity_H2_tank
            
            n.add("Store",
                  "H2_tank",
                  bus = "H2_HP",
                  carrier = "H2_tank",
                  e_nom_extendable = True,
                  e_nom_max = e_nom_max_H2_Tank,
                  e_cyclic = True,
                  e_min_pu = costs.at["hydrogen storage tank type 1", "min_fill_level"]/100,
                  capital_cost= sens_cost_store_H2_tank * costs.at["hydrogen storage tank type 1", "capital_cost"],
                  marginal_cost= 1 * costs.at["hydrogen storage tank type 1", "marginal_cost"],
                  #efficiency=costs.at["hydrogen storage tank type 1", "efficiency"],
                  )

    return n    


def add_methanol_synthesis(n, n_flags, costs,tech_df, stores_e_nom_max, sens_E_methanolisation=1, sens_cost_methanolisation=1, sens_cost_store_MeOH_store=1, sens_capacity_MeOH_store=np.inf):

    
    bus_list = ['H2_HP', 'MeOH', 'heat_bus', 'electricity_bus', 'CO2_stored', 'heat_bus_waste']
    #carrier_list = ['H2 HP', 'Methanol', 'heat', 'AC', 'CO2 stored']
    #carrier_CO2_emission_list = [0, 0, 0, 0]  # in t/MWh or t/h, as relevant
    unit_list = ['MW', 'MW', 'MW', 'MW', 't/h', 'MW']  

    carrier_list = ['H2_HP', 'MeOH', 'heat', 'AC', 'CO2_stored', 'methanolisation', 'MeOH_store', 'heat_to_waste']
    colors = [p.color_dict[carrier] for carrier in carrier_list]
    carrier_CO2_emission_list = [0, 0, 0, 0, 0, 0, 0]  # in t/MWh or t/h, as relevant
    
           
                
    if n_flags.get('MeOH', False):

        # --- Add missing carriers with CO2_emissions and colors ---
        existing_carriers = n.carriers.index.values
        for carrier, co2, color in zip(carrier_list, carrier_CO2_emission_list, colors):
            if carrier not in existing_carriers:
                n.add('Carrier', name=carrier, CO2_emissions=co2, color=color)            
     
        # --- Add missing buses ---
        existing_buses = n.buses.index.values
        add_buses = list(set(bus_list) - set(existing_buses))
        idx_add = [bus_list.index(i) for i in add_buses]
    
        if add_buses:
            for i in idx_add:
                n.add('Bus',
                      name=bus_list[i],
                      carrier=carrier_list[i],
                      unit=unit_list[i])
                
        # Check if the store "heat store" exists; if not, add it. 
        # the heat needs to go somewhere
        if "heat_store_waste" not in n.stores.index:
            n.add("Store",
                  name="heat_store_waste_waste",
                  e_nom_extendable=True,
                  e_min_pu=-1,
                  bus="heat_bus_waste")
            

        #CEPCI_2017= 567.5
        CEPCI_2020=596.2
        
        cost_inv_2020_meoh = costs.at["methanolisation", "investment"]
        
        #CO2 input in t_CO2 all other in MWh
        # No marginal cost in PyPSA data.
        n.add("Link",
              "MeOH_plant",
              bus0="H2_HP",
              bus1="MeOH",
              bus2='electricity_bus',  # local_EL_bus,
              bus3="CO2_captured",
              bus4 = 'heat_bus',
              carrier = 'methanolisation',
              efficiency= 1/ costs.at["methanolisation","hydrogen-input"] ,
              efficiency2 = - (costs.at["methanolisation","electricity-input"]*sens_E_methanolisation)/costs.at["methanolisation","hydrogen-input"] ,
              efficiency3= - costs.at["methanolisation","carbondioxide-input"] / costs.at["methanolisation","hydrogen-input"],
              efficiency4 = (costs.at["methanolisation","heat-output"]*sens_E_methanolisation)/costs.at["methanolisation","hydrogen-input"],  
              p_nom_extendable=True,
              p_min_pu = tech_df.at['MeOH_plant','p_min_pu'],
              capital_cost= (costs.at["methanolisation", "capital_cost"]*sens_cost_methanolisation)/costs.at["methanolisation","hydrogen-input"] #Not used anymore: https://backend.orbit.dtu.dk/ws/portalfiles/portal/265790401/Efficiency_of_synthesis_and_cost_of_green_fuels.pdf
              )
        
        
        if n_flags.get('MeOH storage', False):
            
            #methanol_store_capacity = p.methanol_demand*p.methanol_store_hours # The methanol tank can hold the production from 24 hours. Not a set capacity this would depend on how it is integrated. Should the methanol be shipped?

            e_min_pu_MeOH_store = 0.01  # Just set so it isn't emptied 
            
            #methanol_store_capital_cost = annuity_func(0.07, 25)*50 #https://nworbmot.org/energy/brown-ireland.pdf
            
            

            ''' Adjustment of currency '''
            # https://toweringskills.com/financial-analysis/cost-indices/
            CEPCI_2012=584.6
            CEPCI_2020=596.2
            methanol_store_capital_cost_pypsa = (costs.at["General liquid hydrocarbon storage (product)", "capital_cost"]/ (15.6 * 1000 / 3600)) * (CEPCI_2020/CEPCI_2012) # EUR/MWh
            
            
            e_nom_max_MeOH = stores_e_nom_max['MeOH_store']*sens_capacity_MeOH_store  # The default sensitivity parameter is inf, so there would be no limit to the capacity
          
            
            n.add('Store',
                  'MeOH_store',
                  bus="MeOH",
                  carrier= 'MeOH_store', 
                  e_nom_extendable = True,
                  e_min_pu= e_min_pu_MeOH_store,  
                  e_nom_max= e_nom_max_MeOH,
                  e_cyclic=True,
                  marginal_cost=0,
                  capital_cost= sens_cost_store_MeOH_store * methanol_store_capital_cost_pypsa)
            
            
            #Free store to allow demand to be met over two weeks
            e_nom_MeOH_free = p.methanol_demand *2*168
            n.add('Store',
                  'MeOH_free_store',
                  bus="MeOH",
                  carrier= 'MeOH_free_store', 
                  e_nom_extendable = False,
                  e_min_pu= 0,  
                  e_nom= e_nom_MeOH_free,
                  e_cyclic=True,
                  marginal_cost=0,
                  capital_cost= 0)
            
            
            
            # Add a free link that convert heat to waste heat that can be added to the waste heat store
            n.add(
                "Link",
                "heat_to_waste",
                bus0="heat_bus",
                bus1 = "heat_bus_waste",
                carrier = "heat_to_waste",
                efficiency=1,
                p_nom_extendable=True,
                capital_cost = 0
            )
            
    return n



    
def add_battery (n, n_flags, costs, tech_df, stores_e_nom_max, sens_cost_battery=1, sens_capacity_battery=np.inf):
    #Is added in the same way as in PyPSA EUR SEC. This means that the charger takes the
    # capital cost and the discharger takes the marginal cost. 
    bus_list = ['battery', 'electricity_bus']
    carrier_list = ['battery', 'battery_charger', 'battery_discharger', 'AC']
    carrier_CO2_emission_list = [0, 0, 0, 0]  # in t/MWh or t/h, as relevant
    colors = [p.color_dict[carrier] for carrier in carrier_list]
    unit_list = ['MW', 'MW', 'MW', 'MW']  
    
    
    
    if n_flags.get('Battery', False):
        
        # --- Add missing carriers with CO2_emissions and colors ---
        existing_carriers = n.carriers.index.values
        for carrier, co2, color in zip(carrier_list, carrier_CO2_emission_list, colors):
            if carrier not in existing_carriers:
                n.add('Carrier', name=carrier, CO2_emissions=co2, color=color) 
    
        # --- Add missing buses ---
        existing_buses = n.buses.index.values
        add_buses = list(set(bus_list) - set(existing_buses))
        idx_add = [bus_list.index(i) for i in add_buses]
    
        if add_buses:
            for i in idx_add:
                n.add('Bus',
                      name=bus_list[i],
                      carrier=carrier_list[i],
                      unit=unit_list[i])
 
    
        #Setting the maximum stored energy 
        e_nom_max_battery = stores_e_nom_max['battery']*sens_capacity_battery
        
        n.add(
            "Store",
            "battery",
            bus="battery",
            e_cyclic=True,
            e_nom_extendable=True,
            e_nom_max = e_nom_max_battery,
            carrier="battery",
            capital_cost= sens_cost_battery*costs.at["battery storage", "capital_cost"],
            lifetime=costs.at["battery storage", "lifetime"],
        )
        
        n.add(
            "Link",
            "battery_charger",
            bus0="electricity_bus",
            bus1="battery",
            carrier="battery_charger",
            efficiency=costs.at["battery inverter", "efficiency"] ** 0.5,  # the loaded efficiency is the round trip efficiency **0.5 takes the sqrt() and therefore splitting the efficiency in charge and discharge 
            capital_cost=costs.at["battery inverter", "capital_cost"], # No marginal cost in PyPSA data
            p_nom_extendable=True,
            p_min_pu = tech_df.at['battery_charger','p_min_pu'],
            lifetime=costs.at["battery inverter", "lifetime"],
        )
        
        
        #Should cost of the discharger be added as inverter in the same way as the charger?
        
        n.add(
            "Link",
            "battery_discharger",
            bus0="battery",
            bus1="electricity_bus",
            carrier="battery_discharger",
            efficiency=costs.at["battery inverter", "efficiency"] ** 0.5,
            marginal_cost=costs.at["battery storage", "marginal_cost"],
            p_nom_extendable=True,
            p_min_pu = tech_df.at['battery_discharger','p_min_pu'],
            lifetime=costs.at["battery inverter", "lifetime"],
        )
        
    return n


def add_battery_constraints(n):
    """
    Add constraint ensuring that charger = discharger, i.e.
    1 * charger_size - efficiency * discharger_size = 0
    """
    if not n.links.p_nom_extendable.any():
        return

    discharger_bool = n.links.index.str.contains("battery_discharger")
    charger_bool = n.links.index.str.contains("battery_charger")

    dischargers_ext = n.links[discharger_bool].query("p_nom_extendable").index
    chargers_ext = n.links[charger_bool].query("p_nom_extendable").index

    eff = n.links.efficiency[dischargers_ext].values
    lhs = (
        n.model["Link-p_nom"].loc[chargers_ext]
        - n.model["Link-p_nom"].loc[dischargers_ext] * eff
    )

    n.model.add_constraints(lhs == 0, name="Link-charger_ratio")
    
    


def build_scenario(inputs_dict):
    
    if inputs_dict['scenario'] =='basic':
        specifications=p.scenario_basic
    elif inputs_dict['scenario'] == 'mpl_10_r_10':
        specifications = p.scenario_mpl_10_r_10
    elif inputs_dict['scenario'] == 'mpl_0_r_0':
        specifications = p.scenario_mpl_10_r_10
    elif inputs_dict['scenario'] == 'mpl_50_r_50':
        specifications = p.scenario_mpl_50_r_50
    elif inputs_dict['scenario'] == 'mpl_50_r_02_r_2':
        specifications = p.scenario_mpl_50_r_02_r_2
    elif inputs_dict['scenario'] == 'mpl_0_r_02_r_2':
        specifications = p.scenario_mpl_0_r_02_r_2
    elif inputs_dict['scenario'] == 'mpl_50_r_0_r_0':
        specifications = p.scenario_mpl_50_r_0_r_0
        
    # Create the DataFrame
    tech_df = pd.DataFrame.from_dict(specifications, orient='index')
    
    return tech_df



def build_network(costs, n_flags, inputs_dict, network_snaps, CF_wind, SF_wind, stores_e_nom_max,**dynamic_params):
    # Create network
    n = pypsa.Network()
    n.set_snapshots(network_snaps)
    n.snapshot_weightings.loc[:, :] = p.RESOLUTION

    # Add the atmosphere storage of CO2
    n.add("Carrier", "CO2", CO2_emissions=-1.0, color=p.color_dict['CO2'])
    n.add("Bus", "CO2_atmosphere", carrier="CO2")
    n.add("Store", 
          "CO2_atmosphere", 
          e_nom_extendable=True, 
          e_min_pu=-1, 
          carrier = 'CO2_atmosphere', 
          bus="CO2_atmosphere")

    # Build scenario
    tech_df = build_scenario(inputs_dict)

    # Add generators
    n = add_offshore_wind(n=n, costs=costs, CF_wind=CF_wind, n_flags=n_flags, sens_cost_offshorewind=dynamic_params.get("sens_cost_offshorewind", 1.0), SF= SF_wind)

    # Add DOC technologies (with sensitivity params if provided)
    DOC_tech = tech_DOC()
    n = add_DOC(
        n=n,
        n_flags=n_flags,
        costs=costs,
        DOC_tech=DOC_tech,
        stores_e_nom_max = stores_e_nom_max,
        tech_df=tech_df,
        sens_E_DOC_EC=dynamic_params.get("sens_E_DOC_EC", 1.0),
        sens_cost_DOC_EC=dynamic_params.get("sens_cost_DOC_EC", 1.0),
        sens_E_DOC_vacuum=dynamic_params.get("sens_E_DOC_vacuum", 1.0),
        sens_cost_DOC_vacuum=dynamic_params.get("sens_cost_DOC_vacuum", 1.0),
        sens_cost_store_CO2_stored=dynamic_params.get("sens_cost_store_CO2_stored", 1.0),
        sens_cost_store_Acid_Base_store=dynamic_params.get("sens_cost_store_Acid_Base_store", 1.0),
        sens_capacity_CO2_stored =dynamic_params.get("sens_capacity_CO2_stored", np.inf),
        sens_capacity_Acid_Base_store = dynamic_params.get("sens_capacity_Acid_Base_store", np.inf),
        sens_E_CO2_liquefaction= dynamic_params.get("sens_E_CO2_liquefaction", 1.0),
        sens_cost_CO2_liquefaction= dynamic_params.get("sens_cost_CO2_liquefaction", 1.0)
    )

    # Add other components
    n = add_electrolysis(n=n, n_flags=n_flags, costs=costs, tech_df=tech_df,
                         stores_e_nom_max = stores_e_nom_max,
                         sens_E_H2_electrolysis=dynamic_params.get("sens_E_H2_electrolysis", 1.0),
                         sens_cost_H2_electrolysis=dynamic_params.get("sens_cost_H2_electrolysis", 1.0),
                         sens_cost_store_H2_tank=dynamic_params.get("sens_cost_store_H2_tank", 1.0),
                         sens_capacity_H2_tank=dynamic_params.get("sens_capacity_H2_tank", np.inf),
                         sens_E_H2_compressor= dynamic_params.get("sens_E_H2_compressor", 1.0),
                         sens_cost_H2_compressor= dynamic_params.get("sens_cost_H2_compressor", 1.0)
                         )
    
    n = add_methanol_synthesis(n=n, n_flags=n_flags, costs=costs, tech_df=tech_df, stores_e_nom_max = stores_e_nom_max,
                               sens_E_methanolisation=dynamic_params.get("sens_E_methanolisation", 1.0),
                               sens_cost_methanolisation=dynamic_params.get("sens_cost_methanolisation", 1.0),
                               sens_cost_store_MeOH_store=dynamic_params.get("sens_cost_store_MeOH_store", 1.0),
                               sens_capacity_MeOH_store=dynamic_params.get("sens_capacity_MeOH_store", np.inf))
    
    n = add_battery(n=n, n_flags=n_flags, costs=costs, tech_df=tech_df, stores_e_nom_max = stores_e_nom_max, sens_cost_battery=dynamic_params.get("sens_cost_store_battery",1.0), sens_capacity_battery=dynamic_params.get("sens_capacity_battery",np.inf) )

    # Add load
    load_series = pd.Series(index=n.snapshots, data=inputs_dict['methanol_demand'])  
    n.add("Load", name="MeOH_demand", bus="MeOH", p_set=load_series)
    
    

    # Add CO2 constraint
    n.add("GlobalConstraint",
          "CO2_limit",
          sense="<=",
          carrier_attribute="CO2_emissions",
          constant=0)

    return n




def file_name_network(inputs_dict, scalars):
    """
    Function that automatically creates a file name given a network.
    
    Args:
        n: Not used in current logic.
        n_flags: Not used in current logic.
        inputs_dict (dict): Dictionary containing at least the 'scenario' key.
                           May optionally include a 'scalars' dict.
        sensitivity_dict (dict, optional): Not used in this version.
        
    Returns:
        str: The generated file name.
    """
    file_name = inputs_dict['scenario']
    
    

    if scalars and isinstance(scalars, dict):
        for key, value in scalars.items():
            if key.startswith('sens'):
                file_name = f"{file_name}_{key}_{value}"
                break  # only use the first matching key


    return file_name



#%%% More simple version of the post proces



def post_proc(n):
    # Sensitivity factors (default to 1.0 if not in dict)
    
    
    """
    sens_E_DOC_EC=dynamic_params.get("sens_E_DOC_EC", 1.0)
    sens_E_H2_electrolysis=dynamic_params.get("sens_E_H2_electrolysis", 1.0)
    
 
    sens_cost_H2_electrolysis=dynamic_params.get("sens_cost_H2_electrolysis", 1.0)
    sens_cost_H2_Tank=dynamic_params.get("sens_cost_H2_Tank", 1.0)
    
    sens_cost_DOC_EC=dynamic_params.get("sens_cost_DOC_EC", 1.0)
    sens_E_DOC_vacuum=dynamic_params.get("sens_E_DOC_vacuum", 1.0)
    sens_cost_DOC_vacuum=dynamic_params.get("sens_cost_DOC_vacuum", 1.0)
    sens_cost_CO2_stored=dynamic_params.get("sens_cost_CO2_stored", 1.0)
    sens_cost_Capture_pot=dynamic_params.get("sens_cost_Capture_pot", 1.0)
    
    
    sens_E_methanolisation=dynamic_params.get("sens_E_methanolisation", 1.0)
    sens_cost_methanolisation=dynamic_params.get("sens_cost_methanolisation", 1.0)
    sens_cost_Methanol=dynamic_params.get("sens_cost_Methanol", 1.0)
    """
    
    #optimal installed capacity of links
    
    p_nom_MeOH_MeOH = n.links.p_nom_opt['MeOH_plant']*n.links.efficiency['MeOH_plant'] # MW MeOH - this must then relate to the output
    p_nom_H2_electrolysis_H2 = n.links.p_nom_opt['H2_electrolysis']*n.links.efficiency['H2_electrolysis'] # MW H2
    p_nom_DOC_vacuum_CO2 = n.links.p_nom_opt['DOC_vacuum'] # tCO2/h - this must then relate to the output
    p_nom_DOC_EC_CO2 = n.links.p_nom_opt['DOC_EC']*n.links.efficiency['DOC_EC']  # tCO2/h
    

    p_nom_H2_compressor_MW_H2 = n.links.p_nom_opt['H2_compressor']
    
    
    
    #Installed electricity capacity 
    p_nom_MeOH_MW_e = n.links.p_nom_opt['MeOH_plant']*(-n.links.efficiency2['MeOH_plant'])
    p_nom_H2_compressor_MW_e = n.links.p_nom_opt['H2_compressor']*(-n.links.efficiency2['H2_compressor'])
    p_nom_DOC_vacuum_MW_e = n.links.p_nom_opt['DOC_vacuum']*(-n.links.efficiency3['DOC_vacuum']) 
    p_nom_battery_charger_MW_e = n.links.p_nom_opt['battery_charger']   
    p_nom_CO2_liquefaction_MW_e = n.links.p_nom_opt['CO2_liquefaction']*(-n.links.efficiency2['CO2_liquefaction'])
    
    
  
    
    
    
    
    maximum_energy_consumption = n.links.p_nom_opt['DOC_EC']+p_nom_DOC_vacuum_MW_e+p_nom_battery_charger_MW_e+n.links.p_nom_opt['H2_electrolysis']+p_nom_H2_compressor_MW_e+p_nom_MeOH_MW_e
    
    
    #operation of links - output
    p_DOC_EC_CO2 = n.links_t.p0['DOC_EC']*n.links.efficiency['DOC_EC']
    p_DOC_vacuum_CO2 = n.links_t.p0['DOC_vacuum']
    p_MeOH_MeOH = n.links_t.p0['MeOH_plant']*n.links.efficiency['MeOH_plant']
    p_H2_electrolysis_H2 = n.links_t.p0['H2_electrolysis']*n.links.efficiency['H2_electrolysis'] # MWh H2
   
    
   
    p_DOC_vacuum_CO2_MW_e = n.links_t.p0['DOC_vacuum']*(-n.links.efficiency3['DOC_vacuum']) 
    p_MeOH_MW_e = n.links_t.p0['MeOH_plant']*(-n.links.efficiency2['MeOH_plant']) 
    p_H2_compressor_MW_e = n.links_t.p0['H2_compressor']*(-n.links.efficiency2['H2_compressor'])
    p_CO2_liquefaction_MW_e = n.links_t.p0['CO2_liquefaction']*(-n.links.efficiency2['CO2_liquefaction'])
 
    
 



    """
    #Capital cost calculated for every technical link and store
    total_cap_cost = pd.DataFrame({
        'Methanol plant': [n.links.p_nom_opt['Methanol plant'] * n.links.capital_cost['Methanol plant']],
        'H2 Compressor': [n.links.p_nom_opt['H2 Compressor'] * n.links.capital_cost['H2 Compressor']],
        'H2 Electrolysis': [n.links.p_nom_opt['H2 Electrolysis'] * n.links.capital_cost['H2 Electrolysis']],
        'DOC_EC': [n.links.p_nom_opt['DOC_EC'] *n.links.capital_cost['DOC_EC']],    
        'DOC_vacuum': [n.links.p_nom_opt['DOC_vacuum'] *n.links.capital_cost['DOC_vacuum']],
        'offshorewind': [n.generators.p_nom_opt['offshorewind']*n.generators.capital_cost['offshorewind']],
        'CO2 stored': [n.stores.e_nom_opt['CO2 stored']*n.stores.capital_cost['CO2 stored']],
        'Capture_pot': [n.stores.e_nom_opt['Capture_pot store']*n.stores.capital_cost['Capture_pot store']],
        'H2 Tank': [n.stores.e_nom_opt['H2 Tank']*n.stores.capital_cost['H2 Tank']],
        'Methanol stored': [n.stores.e_nom_opt['Methanol store']*n.stores.capital_cost['Methanol store']],
        },index=['Capital Cost'])
    """
    
    cap_cost = n.statistics.capex()
    opex_cost = n.statistics.opex()
  
    
    """
    total_marg_cost = pd.DataFrame({
        'Methanol plant': [n.links_t.p0['Methanol plant'].sum() * n.links.marginal_cost['Methanol plant']],
        'H2 Compressor': [n.links_t.p0['H2 Compressor'].sum() * n.links.marginal_cost['H2 Compressor']],
        'H2 Electrolysis': [n.links_t.p0['H2 Electrolysis'].sum() * n.links.marginal_cost['H2 Electrolysis']],
        'DOC_EC': [n.links_t.p0['DOC_EC'].sum() *n.links.marginal_cost['DOC_EC']],    
        'DOC_vacuum': [n.links_t.p0['DOC_vacuum'].sum() *n.links.marginal_cost['DOC_vacuum']],
        'offshorewind': [n.generators_t.p['offshorewind'].sum()*n.generators.marginal_cost['offshorewind']],
        'CO2 stored': [n.stores_t.e['CO2 stored'].sum()*n.stores.marginal_cost['CO2 stored']],
        'Capture_pot store': [n.stores_t.e['Capture_pot store'].sum()*n.stores.marginal_cost['Capture_pot store']],
        'H2 Tank': [n.stores_t.e['H2 Tank'].sum()*n.stores.marginal_cost['H2 Tank']],
        'Methanol stored': [n.stores_t.e['Methanol store'].sum()*n.stores.marginal_cost['Methanol store']],
        },index=['Marginal Cost'])
"""
    
    
    
    #cost of produced/captured goods
    
    lhv_MeOH = 5.54     # MWh/tonne ref: https://platformduurzamebiobrandstoffen.nl/wp-content/uploads/2017/09/2017_F3_Methanol-as-a-renewable-fuel.pdf 
    lhv_H2 = 33.3 # MWh/tonne ref: https://nap.nationalacademies.org/read/10922/chapter/21
    
    prod_H2 = p_H2_electrolysis_H2.sum()/lhv_H2 #tonne
    prod_CO2 = p_DOC_vacuum_CO2.sum()
    prod_MeOH = n.loads_t.p_set['MeOH_demand'].sum()/lhv_MeOH #tonne

    prod_H2O = (prod_H2+prod_CO2)-prod_MeOH
    
    
    eta_p_to_MeOH = n.loads_t.p_set['MeOH_demand'].sum()/n.generators_t.p['offshorewind'].sum()
    
    #cost_MeOH = n.objective/prod_MeOH # €/tonne
    
    cost_MeOH_scaled = ((n.statistics.capex().sum()*(len(n.snapshots)/8760))+n.statistics.opex().sum())/prod_MeOH # the capital cost are scaled with the simulated hours to compensate for the costs being annualized
    
    # Free energy
    cost_cap_CO2 = ((n.links.capital_cost['DOC_EC']*n.links.p_nom_opt['DOC_EC']) + (n.links.capital_cost['DOC_vacuum']*n.links.p_nom_opt['DOC_vacuum']) + (n.stores.capital_cost['Acid_Base_store']*n.stores.e_nom_opt['Acid_Base_store']) + (n.stores.capital_cost['CO2_stored']*n.stores.e_nom_opt['CO2_stored']))/prod_CO2
    
    cost_cap_H2 = ((n.links.capital_cost['H2_electrolysis']*n.links.p_nom_opt['H2_electrolysis']) + (n.links.capital_cost['H2_compressor']*n.links.p_nom_opt['H2_compressor']) + (n.stores.capital_cost['H2_tank']*n.stores.e_nom_opt['H2_tank']))/prod_H2
    
    
    cost_marg_CO2 = (opex_cost.get(('Link','DOC_EC'),0)+opex_cost.get(('Link','DOC_vacuum'),0)+opex_cost.get(('Store', 'Acid_Base_store'),0)+opex_cost.get(('Store','CO2_stored'),0))/prod_CO2
    
    cost_marg_H2 = (opex_cost.get(('Link','H2_compressor'),0) + opex_cost.get(('Link','H2_electrolysis'),0) + opex_cost.get(('Store','H2_tank'),0))/prod_H2
    
    cost_CO2 = cost_cap_CO2 + cost_marg_CO2
    cost_H2 = cost_cap_H2 + cost_marg_H2
    


    stores_e_nom = n.stores.e_nom_opt.drop(['CO2_atmosphere', 'heat_store_waste'], axis=0, errors='ignore')
    
    # Converting the units of the stores
    e_nom_opt_H2_tank_tH2 = (n.stores.e_nom_opt['H2_tank'])/lhv_H2  # tonne
    
    e_nom_opt_Methanol_tMeOH = (n.stores.e_nom_opt['MeOH_store'])/lhv_MeOH # tonne MeOH
    
    
    n.stores.e_nom_opt['MeOH_store']
    
    
    return {'p_nom_MeOH_MW_MeOH':p_nom_MeOH_MeOH,
            'p_nom_MeOH_MW_e': p_nom_MeOH_MW_e,
            'p_nom_battery_charger_MW_e': p_nom_battery_charger_MW_e,
           'p_nom_H2_electrolysis_MW_H2':p_nom_H2_electrolysis_H2,
           'p_nom_H2_electrolysis_MW_e':n.links.p_nom_opt['H2_electrolysis'],
           'p_nom_H2_compressor_MW_e':p_nom_H2_compressor_MW_e,
           'p_nom_H2_compressor_MW_H2': p_nom_H2_compressor_MW_H2, 
           'p_nom_DOC_vacuum_tCO2_h':p_nom_DOC_vacuum_CO2,
           'p_nom_DOC_vacuum_MW_e':p_nom_DOC_vacuum_MW_e,
           'p_nom_CO2_liquefaction_MW_e': p_nom_CO2_liquefaction_MW_e,
           'p_nom_DOC_EC_tCO2_h':p_nom_DOC_EC_CO2, # Should be deleted
           'p_nom_DOC_EC_m3_acid': p_nom_DOC_EC_CO2, 
           'p_nom_DOC_EC_MW_e': n.links.p_nom_opt['DOC_EC'],
           'p_nom_wind_MW_e': n.generators.p_nom_opt['offshorewind'],
           'p_DOC_EC_CO2_tCO2_h':p_DOC_EC_CO2,
           'p_DOC_vacuum_CO2_tCO2_h':p_DOC_vacuum_CO2,
           'p_MeOH_MW_MeOH':p_MeOH_MeOH,
           'p_H2_electrolysis_MW_H2':p_H2_electrolysis_H2,
           'p_DOC_vacuum_CO2_MW_e':p_DOC_vacuum_CO2_MW_e,
           'p_H2_compressor_MW_e':p_H2_compressor_MW_e,
           'p_MeOH_MW_e':p_MeOH_MW_e,
           'p_H2_electrolysis_MW_e': n.links_t.p0['H2_electrolysis'],
           'p_DOC_EC_CO2_MW_e' : n.links_t.p0['DOC_EC'],
           'p_battery_charger_MW_e' : n.links_t.p0['battery_charger'],
           'p_battery_discharger_MW_e' : n.links_t.p0['battery_discharger'],
           'p_CO2_liquefaction_MW_e': p_CO2_liquefaction_MW_e,
           'cost_MeOH':cost_MeOH_scaled, # Uses the scaled version to allow different simulation periods. When reel simulations should be made it should be for whole years to capture all weather changes - then cost shouldn't be scaled.
           'cost_MeOH_scaled': cost_MeOH_scaled,
           'prod_MeOH_tMeOH':prod_MeOH,
           'prod_H2_tH2':prod_H2,
           'prod_CO2_tCO2':prod_CO2,
           'prod_H2O_tCO2':prod_H2O,
           'eta_p_to_MeOH': eta_p_to_MeOH,
           'cost_CO2': cost_CO2,
           'cost_H2': cost_H2,
           #'capital_cost':total_cap_cost,
           'capital_cost_test_from_statistics': cap_cost,
          # 'marginal_cost':total_marg_cost,
           'marg_test_cost': opex_cost,
           'capacity_factor': n.statistics.capacity_factor(),
           'e_nom_stores':stores_e_nom,
           'maximum_energy_consumption': maximum_energy_consumption,
           'e_nom_opt_H2_tank_tH2': e_nom_opt_H2_tank_tH2,
           'e_nom_opt_Methanol_tMeOH':e_nom_opt_Methanol_tMeOH
           }




#%%%

'''   ---   Load data functions   ---   '''

def load_MeOH_price ():
    
    """
    Loads methanol market prices from methanol.org
    
    """
    import pandas as pd
    import requests
    from io import BytesIO
    
    # URL and headers
    #url = "https://www.methanol.org/wp-content/uploads/2025/01/MMSA-Monthly-Historic-Prices-for-Methanol-Institute-1.xlsx"
    url = "https://methanolorg.wpenginepowered.com/wp-content/uploads/2025/01/MMSA-Monthly-Historic-Prices-for-Methanol-Institute-1.xlsx"
    headers = {
        "User-Agent": "Mozilla/5.0"
    }
    
    # Step 1: Download the file
    response = requests.get(url, headers=headers)
    response.raise_for_status()
    
    # Step 2: Read the Excel file
    df = pd.read_excel(
        BytesIO(response.content),
        engine="openpyxl",
        skiprows=10,
        header=[0, 1, 2, 3]
    )
    
    # Step 3: Flatten multi-level column headers
    df.columns = [' | '.join([str(x) for x in col if pd.notna(x)]) for col in df.columns]
    
    # Step 4: Rename first column to 'Date' and convert to datetime
    df.rename(columns={df.columns[0]: "Date"}, inplace=True)
    df["Date"] = pd.to_datetime(df["Date"], errors='coerce')
    
    # Step 5: Set 'Date' as index and drop any rows where date is missing
    df.set_index("Date", inplace=True)
    df = df[~df.index.isna()]
    
    return df


def pretty_name(name, legend_map):
    return legend_map.get(name, name.replace("_", " "))




#%%% Discontinued code


"""
def tech_DOC_old(USD_to_EUR=0.91):
   
    ""
    Calculate the cost and energy consumption of DOC (Direct Ocean Capture)
    and return results as a Pandas DataFrame.
    
    #DOC   https://github.com/PyPSA/pypsa-eur/blob/master/scripts/prepare_sector_network.py

    # Energy consumptions of DOC from A Direct Coupled Electrochemical System for  Capture and Conversion of CO2 from Oceanwater supplamentary information


    Parameters:
    - USD_to_EUR (float): Currency conversion rate from USD to EUR.
    - cost_factor_step1 (float): Scaling factor for step 1 costs.
    - cost_factor_step2 (float): Scaling factor for step 2 costs.

    Returns:
    - pd.DataFrame: DataFrame with cost and energy data for each step.
    ""
   
    # --- Energy Consumptions from Digdaya (MWh/t_CO2) ---
    #E_EC = 1.22
    
    E_EC_acid = 0.0222 # [MWh/m^3 acid] #Thermodynamic limit for acid production
    
    E_pre_degas = 0.014 #MWh/t_CO2
    E_intake = 2.37 #MWh/t_CO2
    E_vacuum = 0.059 #MWh/t_CO2
    E_PT = 1.661 #MWh/t_CO2
    E_cooling = 0.002 # MWh/t_CO2
    
    
    
    
    # E_pump = 0.495 old value from paper
    
    
    '''   ---   New pumping energy consumption   ---   '''
    #The pumping energy should be splitted between the bipolar membran (step1) and step 2
    E_pump_MPED = 3.6e-5 #Mwh/m^3 acid
    E_pump_degas = 0.26 # MWh/t_CO2
    
    
   #Calculated cost
   #installed cost are based on a cost factor. 
   # Contingency and owners cost are not included 
   
  
   
    cost_pump_ED = 2.02e3 * USD_to_EUR  # EUR/m3(acid)/h  2020 adjusted
    
    
    cost_pump_plant = 3.441e6 * USD_to_EUR # EUR/t_CO2/h 2020 adjusted
    
    
    
    cost_intake = 39.948e6 * USD_to_EUR #  EUR/t_CO2/h 2020 adjusted. Capital cost estimation - no cost factor applied 
    
    
    #cost_ED_5 = 5.347e5 * USD_to_EUR #EUR/m^3(acid)/h # Based on cost from 2020. Assumes lifetime of 5 years for the stacks. This cost is installation 5 times for a lifetime of 25 year. 
    cost_ED = 1.069e5 * USD_to_EUR #EUR/m^3(acid)/h
    
    # Operation and maintenance is assumed to be 3.12% of capex per year
    


    # The two steps
    E_DOC_step1 = E_EC_acid + E_pump_MPED # MWh/m^3 acid
    E_DOC_step2 = E_intake + E_pre_degas + E_PT + E_vacuum + E_cooling + E_pump_degas #MWh/t_CO2

    # --- Capital Costs (converted to EUR/(t_CO2/h)) ---
    cost_membrane = (6051701 * USD_to_EUR) / 0.88
    
    
    #cost_ED = (2457925 * USD_to_EUR) / 0.88
    cost_WC = (143917 * USD_to_EUR) / 0.88
    
    
    cost_VP = (2430409 * USD_to_EUR) / 0.88         
    
    
    cost_VPC = (573175 * USD_to_EUR) / 0.88
    
    
    #step 1
    capital_cost_DOC_ED = (annuity_func(0.07,5)+0.0312)*cost_ED
    capital_cost_pump_ED = (annuity_func(0.07,25)+0.0312)*cost_pump_ED
    capital_cost_DOC_step_1 = capital_cost_DOC_ED+capital_cost_pump_ED
    cost_DOC_EC_no_annuity = cost_ED+cost_pump_ED
    
    
    #step 2
    cost_DOC_step2_no_VP_membrane = (cost_intake + cost_VPC + cost_WC + cost_pump_plant)
    capital_cost_step2_no_VP_membrane = (annuity_func(0.07,25)+0.0312)*cost_DOC_step2_no_VP_membrane
    capital_cost_VP = (annuity_func(0.07,10)+0.0312)*cost_VP
    capital_cost_membrane = (annuity_func(0.07,5)+0.0312)*cost_membrane
    capital_cost_DOC_step_2 = capital_cost_step2_no_VP_membrane+capital_cost_VP+capital_cost_membrane
    cost_DOC_vacuum_no_annuity = cost_intake + cost_VPC + cost_WC + cost_pump_plant + cost_VP + cost_membrane


    # --- Create DataFrame ---
    
    
    df = pd.DataFrame({
        "technology": ["DOC_EC_acid", "DOC_vacuum"],
        "investment": [0, 0], 
        "electricity-input": [E_DOC_step1, E_DOC_step2],
        "FOM": [0, 0],
        "VOM": [0,0],
        "efficiency": [0,0],
        "fuel": [0,0],
        "lifetime": [0,0],
        "CO2 intensity": [0,0],
        "discount rate": [0,0],
        "capital_cost": [capital_cost_DOC_step_1,capital_cost_DOC_step_2]
        
    })
    
    df = df.set_index('technology')
   
    return df

"""