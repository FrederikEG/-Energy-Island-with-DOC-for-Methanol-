# -*- coding: utf-8 -*-
"""
Created on Thu Apr 30 11:08:41 2026

@author: FEGU
"""

import requests
import os


token = 'a3d8318474b1b5a52565f2937c2801e8f7af460a'

api_base = "https://www.renewables.ninja/api/"

# Ensure data directory exists
data_dir = "data"
os.makedirs(data_dir, exist_ok=True)

s = requests.session()
s.headers = {"Authorization": f"Token {token}"}

url = api_base + "data/wind"

years = [2019, 2021]

for year in years:
    args = {
        "lat": 56.3732,
        "lon": 6.6566,
        "date_from": f"{year}-01-01",
        "date_to": f"{year}-12-31",
        "capacity": 1.0,
        "height": 150,
        "turbine": "Vestas V172 7200",
        "format": "csv"
    }

    r = s.get(url, params=args)
    r.raise_for_status()

    filepath = os.path.join(data_dir, f"wind_{year}.csv")

    with open(filepath, "w", newline="") as f:
        f.write(r.text)

    print(f"Saved {filepath}")
        