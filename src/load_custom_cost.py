# -*- coding: utf-8 -*-
"""
Created on Mon Nov 17 13:01:06 2025

@author: FEGU
"""


''' Load custom cost from DEA '''

import pandas as pd

def annuity_func(r, n):
    return r / (1.0 - 1.0 / (1.0 + r) ** n)


def prepare_cost():
    year = 2030
    url = f"https://raw.githubusercontent.com/PyPSA/technology-data/master/outputs/costs_{year}.csv"

    costs = pd.read_csv(url)
    costs = pd.read_csv(url, index_col=[0, 1])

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

    costs["marginal_cost"] = (
        costs["VOM"] + costs["fuel"] / costs["efficiency"]
    )  # This model doesn't hold any tachnologies that uses fuel.

    annuity = costs.apply(
        lambda x: annuity_func(x["discount rate"], x["lifetime"]), axis=1
    )

    costs["capital_cost"] = (annuity + costs["FOM"] / 100) * costs["investment"]

    return costs


def CO2_liquefaction_cost(year_input=2030):
    url = "https://ens.dk/media/5729/download"
    sheet_name = "411 Liquefaction biogas"

    costs = pd.read_excel(url, sheet_name=sheet_name, header=[1, 2])

    desc_cols = pd.read_excel(
        url,
        sheet_name=sheet_name,
        usecols=[0, 1],
        skiprows=3,
        nrows=costs.shape[0],
        header=None,
    )

    costs.insert(0, "Category", desc_cols[0])
    costs.insert(1, "Description", desc_cols[1])

    electricity_rows = costs[costs["Description"].str.contains(r"\[Electricity\]", na=False)]
    investment_rows = costs[costs["Description"].str.contains(r"Investment", na=False)]
    FOM_rows = costs[costs["Description"].str.contains(r"Fixed O&M 2 t", na=False)]
    district_heating_rows = costs[costs["Description"].str.contains(
        r"Heat output from from liquefaction", na=False
    )]

    selected_cols = [
        col for col in costs.columns
        if (isinstance(col, tuple) and col[0] == year_input and col[1] == "Est")
    ]

    total_electricity = electricity_rows[selected_cols].sum().sum()*1e-3
    investment = investment_rows[selected_cols].sum().sum() * 1e6
    district_heating = district_heating_rows[selected_cols].sum().sum()*1e-3
    FOM = FOM_rows[selected_cols].sum().sum()
    

    print("Total electricity input for year", year_input, "is:", total_electricity)
    
    df = pd.DataFrame(columns=[
    "technology",
    "parameter",
    "value",
    "unit",
    "source",
    "further description"
])

    # 1) electricity-input
    df = pd.concat([
        df,
        pd.DataFrame({
            "technology": ["Liquefaction biogas plant retrofit"],
            "parameter": ["electricity-input"],
            "value": [total_electricity],
            "unit": ["MWh_e/t_CO2"],
            "source": ["ENS report"],
            "further description": [f"Estimated electricity input in {year_input}"],
        })
    ])

    # 2) investment
    df = pd.concat([
        df,
        pd.DataFrame({
            "technology": ["Liquefaction biogas plant retrofit"],
            "parameter": ["investment"],
            "value": [investment],
            "unit": ["EUR/t_CO2/h"],
            "source": ["ENS report"],
            "further description": [f"Estimated investment input in {year_input}"],
        })
    ])

    # 3) heat-out
    df = pd.concat([
        df,
        pd.DataFrame({
            "technology": ["Liquefaction biogas plant retrofit"],
            "parameter": ["heat-out"],
            "value": [district_heating],
            "unit": ["MWh_th/t_CO2"],
            "source": ["ENS report"],
            "further description": ["Only heat directly usable for district heating"],
        })
    ])

    # 4) FOM
    df = pd.concat([
        df,
        pd.DataFrame({
            "technology": ["Liquefaction biogas plant retrofit"],
            "parameter": ["FOM"],
            "value": [4],
            "unit": ["%"],
            "source": ["ENS report"],
            "further description": ["Manual read"],
        })
    ])

    df = df.set_index(["technology", "parameter"])

    return df


cos = CO2_liquefaction_cost(2030)