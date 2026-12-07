# 🌊 Can the Ocean Fuel Energy Islands?

## Techno-Economic Assessment of Direct Ocean Capture for e-Methanol

This repository contains the modelling framework, data-processing scripts, and analysis supporting the study:

**“Can the Ocean Fuel Energy Islands? A Techno-Economic Assessment of Direct Ocean Capture for e-Methanol”**

Frederik Erhard Gullach, Mahdi Abkar, Mads Borgbjerg Jensen, Mads Heuckendorff, and Marta Victoria

---

## 📖 Overview

This study investigates the integration of **Direct Ocean Capture (DOC)** with an **off-grid offshore energy island** for the production of green e-methanol.

The model combines:

- Offshore wind generation
- Hydrogen production via alkaline electrolysis
- CO₂ extraction from seawater using DOC
- Methanol synthesis
- Battery, H₂, CO₂, methanol, and acid/base storage

The energy island is modelled as an integrated linear optimisation problem with hourly resolution over one year. Technology capacities and hourly operation are co-optimised to minimise total annualised system cost while supplying **42,000 tMeOH/year**.

Two electricity-supply scenarios are considered:

1. **Energy Island** – variable offshore wind generation at the proposed Danish North Sea energy-island location.
2. **Constant Operation** – an idealised constant-electricity counterfactual with the same levelised cost of electricity as the Energy Island scenario.

This comparison isolates the system-level cost and design consequences associated with accommodating variable wind generation.

---

## 🔑 Key Findings

- **DOC operates near-continuously**, with an average utilisation factor of approximately **0.92**, reflecting its high capital cost.
- Moving from constant to variable electricity increases optimal DOC capacity by only **9.1%**, compared with **41.1% for electrolysis** and **20.0% for methanolisation**.
- **Electrolysis is the dominant electricity consumer**, while **DOC vacuum stripping is the main capital-cost driver**.
- Splitting DOC into electrochemical acid/base generation and CO₂ extraction provides little additional flexibility under the investigated assumptions. Optimal acid/base storage is negligible.
- **Methanol, CO₂, and H₂ storage provide the principal balancing functions** in the optimised system.
- The Energy Island scenario gives a partial-system, screening-level **LCoM of approximately 2.7 €/kg MeOH (484 €/MWh)**.
- Constant electricity at the same LCoE reduces the LCoM to approximately **2.4 €/kg**, indicating that the high cost is primarily associated with the investigated production pathway rather than the additional cost of accommodating wind variability.
- DOC vacuum-stripping cost is the most influential techno-economic parameter in the sensitivity analysis, highlighting the importance of seawater intake infrastructure and its associated cost uncertainty.

---

## ⚙️ Model Description

The system is formulated as a linear **capacity-and-dispatch optimisation model**.

**Temporal resolution:** Hourly  
**Optimisation horizon:** 1 year  
**Objective:** Minimise total annualised system cost  
**Methanol production:** 42,000 tMeOH/year  
**Electricity supply:** Off-grid offshore wind

### System components

#### Electricity supply
- Offshore wind turbines

#### Direct Ocean Capture
DOC is represented as two sequential processes:

1. **DOC EC**
   - Bipolar-membrane electrochemical water dissociation
   - Production of acid and base

2. **DOC Vacuum**
   - Seawater acidification
   - CO₂ conversion and vacuum stripping
   - Restoration of seawater alkalinity

Separating these processes allows acid and base storage to be selected endogenously if temporal decoupling is economically beneficial.

#### Hydrogen
- Alkaline electrolysis
- H₂ compression
- H₂ storage

#### Methanol
- Methanol synthesis
- Physical methanol storage
- Two-week methanol offtake flexibility

#### Other storage
- Battery storage
- CO₂ storage
- Acid/base storage

---

## 📊 Main Results

### Capacity and operation

Relative to constant operation, variable offshore wind increases optimal installed capacity by:

- **Offshore wind:** 56.2%
- **Hydrogen electrolysis:** 41.1%
- **Methanolisation:** 20.0%
- **DOC:** 9.1%

DOC vacuum operates close to full capacity for much of the year. In contrast, electrolysis responds more strongly to wind availability.

The DOC electrochemical and vacuum stages operate almost synchronously. Consequently, the optimisation selects only negligible acid/base storage, indicating limited system-level value from temporal decoupling of the two DOC stages under the assumptions of this study.

### Storage

In the Energy Island scenario, the optimised stores correspond approximately to:

- **Methanol:** 362 h of downstream supply
- **CO₂:** 181 h
- **H₂:** 27 h
- **Battery:** short-duration electricity balancing
- **Acid/base:** negligible capacity

CO₂ storage allows highly utilised DOC to supply a more variable methanol synthesis process. Hydrogen storage operates more frequently but over a considerably shorter storage duration.

---

## 💸 Key Metrics

| Metric | Value |
|---|---:|
| Methanol production | 42,000 tMeOH/year |
| Energy Island LCoM | ~2.7 €/kg MeOH |
| Energy Island LCoM | 484 €/MWh MeOH |
| Constant-operation LCoM | ~2.4 €/kg MeOH |
| Offshore-wind LCoE | 39 €/MWh |
| European fossil methanol benchmark (2024) | ~0.50 €/kg |
| Energy Island / fossil benchmark | ~5× |
| Indicative CO₂ abatement cost vs HFO | ~1,500 €/tCO₂ |
| DOC average utilisation factor | ~0.92 |
| DOC CO₂ output capacity | 7.17 tCO₂/h |

The LCoM reported here is a **partial-system, screening-level estimate**. It should not be interpreted as a complete project-level cost for an offshore methanol facility.

---

## 🌊 Seawater Data from Copernicus Marine

The DOC carbonate-system assumptions are derived from seawater conditions at the same North Sea location used for the wind-resource analysis, approximately 100 km west of Thorsminde.

The script:

`DIC_copernicus_script_updated.py`

retrieves surface-ocean data through the **Copernicus Marine Toolbox**.

### Data retrieved

The analysis uses:

- Dissolved inorganic carbon (DIC)
- pH on the total scale
- Sea-surface temperature

from the Copernicus Marine North-West Shelf products:

- `NWSHELF_ANALYSISFORECAST_BGC_004_002`
- `NWSHELF_ANALYSISFORECAST_PHY_004_013`

The extraction point is:

```python
LAT = 56.373
LON = 6.657
```

The script automatically identifies the appropriate dataset for each variable, selects the nearest grid point, and extracts the surface layer (0–5 m).

Forecast time steps beyond the latest completed day are removed so that the analysis uses only historical/analysis data.

DIC is converted from volumetric concentration to **µmol/kg seawater** where required, assuming a seawater density of:

```text
1025 kg/m³
```

The time series are resampled to daily values and combined over their common period. The values used in the manuscript correspond to the common period **29 November 2024 to 28 November 2026**.

The resulting mean seawater conditions are:

| Property | Value |
|---|---:|
| DIC | 2113 µmol/kg |
| pH | 8.06 |
| Temperature | 11.3 °C |

The script also optionally retrieves longer pH and temperature reanalysis records for comparison.

### Running the Copernicus extraction

Install the Copernicus Marine Toolbox:

```bash
pip install copernicusmarine
```

Authenticate once:

```bash
copernicusmarine login
```

Then run:

```bash
python DIC_copernicus_script_updated.py
```

The script generates CSV files containing the extracted daily data, reanalysis series, and summary of the common period.

**Do not store Copernicus credentials in the version-controlled script.**

---

## 🧪 Carbonate-System and DIC Analysis

The script:

`bjerrum_plot_python_process_plot_cleaned_version.py`

uses **PyCO2SYS** to translate the site-specific seawater conditions into the carbonate-system properties required for the DOC model.

It reproduces the carbonate-system analysis presented in Appendix E of the paper.

### 1. Optimal acidification pH

Starting from:

```text
DIC = 2113 µmol/kg
pH = 8.06
temperature = 11.3 °C
```

the script evaluates seawater carbonate chemistry across a range of pH values.

For each pH, it calculates the increase in dissolved CO₂ relative to the required acid addition. The selected acidification point maximises:

```text
CO₂ released / H⁺ added
```

The resulting optimum is approximately:

```text
pH = 4.86
CO₂/H⁺ = 0.895 mol/mol
```

This relationship is shown in the manuscript as the CO₂-release-versus-pH plot.

### 2. DOC process states

The script then calculates four carbonate-system states representing the DOC cycle:

1. **Initial seawater**  
   Untreated seawater in equilibrium with the atmosphere.

2. **Acidified seawater**  
   Acid addition decreases total alkalinity and shifts DIC towards dissolved CO₂.

3. **CO₂-depleted seawater**  
   Dissolved CO₂ is removed using a membrane contactor/vacuum process.

4. **Alkalinity-restored seawater**  
   The corresponding base stream is added to restore the original total alkalinity.

The CO₂-depleted water is subsequently assumed to re-equilibrate with the atmosphere and absorb CO₂ until the initial carbonate-system state is restored.

### 3. Deffeyes/DIC–TA plot

The script generates a **DIC–total alkalinity (DIC–TA) diagram** showing these four states.

The diagram includes:

- DIC on the x-axis
- Total alkalinity on the y-axis
- pH isolines
- pCO₂ isolines
- The atmospheric-equilibrium pCO₂ contour (~420 µatm)
- Acid and base additions
- CO₂ extraction
- Atmospheric CO₂ drawdown during re-equilibration

The process trajectory makes the chemistry of the DOC cycle explicit:

- **Acid addition** primarily decreases total alkalinity.
- **CO₂ extraction** decreases DIC while approximately maintaining total alkalinity.
- **Base addition** restores total alkalinity.
- **Atmospheric re-equilibration** restores DIC through net atmospheric CO₂ uptake.

### 4. Carbonate speciation

The script also generates carbonate-speciation plots for the four process states, showing the distribution of DIC between:

- CO₂(aq)
- HCO₃⁻
- CO₃²⁻

Acidification shifts the carbonate system strongly towards dissolved CO₂, enabling its subsequent extraction.

### Derived DOC parameters

With an assumed membrane CO₂ extraction efficiency of 0.8, the carbonate-system calculation gives approximately:

| Parameter | Value |
|---|---:|
| Initial DIC | 2113 µmol/kg |
| CO₂ captured | 1572 µmol/kg |
| CO₂ capture efficiency | 74.4% |
| Seawater requirement | 14,105 m³/tCO₂ |

These values provide the link between the carbonate chemistry and the techno-economic DOC model.

---

## 🔍 Sensitivity Analysis

The model evaluates sensitivity to:

- Technology capital costs
- Technology electricity consumption
- Methanolisation minimum part load
- Wind-resource year
- Storage availability

For ±20% variations in individual technology costs and energy requirements, the LCoM ranges approximately from:

```text
2.44 to 2.92 €/kg MeOH
```

The strongest sensitivities are associated with:

1. DOC vacuum investment cost
2. Offshore-wind investment cost
3. Electrolysis electricity consumption
4. Electrolyser investment cost
5. DOC vacuum electricity consumption

Conversion-process capacities remain comparatively robust, while optimal storage capacities are more sensitive to techno-economic assumptions.

---

## 🔬 Research Contributions

This work:

- Integrates DOC into an off-grid offshore e-methanol system
- Co-optimises technology capacity and hourly dispatch
- Explicitly represents indirect DOC as separate electrochemical and CO₂-extraction processes
- Allows acid/base storage to be selected endogenously
- Quantifies the system-level consequences of variable offshore wind
- Links site-specific Copernicus Marine seawater data to DOC carbonate-system calculations
- Identifies DOC seawater-intake and vacuum-stripping infrastructure as an important cost and uncertainty driver

---

## 🚧 Scope and Limitations

The model is intended as a **screening-level system analysis**, not a detailed offshore engineering design.

Important limitations include:

- Off-grid operation with no surrounding electricity-system interaction
- Offshore installation and supporting-platform costs are excluded
- Some balance-of-plant and interconnection infrastructure is excluded
- DOC seawater-intake and pretreatment costs are screening-level estimates
- Offshore maintenance and accessibility costs are not explicitly represented
- DOC and large-scale electrolysis remain subject to technology-cost uncertainty
- Start-up and transient operation are simplified by the linear hourly formulation
- A uniform discount rate is applied across technologies

The results should therefore be interpreted primarily in terms of **system configuration, operational behaviour, sensitivities, and cost order of magnitude**, rather than as a complete project-level estimate.

---

## 🔮 Future Work

The results indicate that future DOC research should investigate:

- More detailed engineering and costing of seawater-intake systems
- Reduced DOC capital and electricity requirements
- Co-location with desalination plants
- Co-location with seawater heat pumps
- Reuse of seawater-intake infrastructure at retiring coastal power plants
- Integration of DOC into broader electricity, hydrogen, heat, and CO₂ systems
- Alternative DOC applications beyond stand-alone offshore e-methanol production

---

## 📂 Repository Structure

```text
Energy-Island-with-DOC-for-Methanol/
│
├── src/
│   ├── download_wind_data.py
│   ├── energy_island_functions.py
│   ├── energy_island_load_networks.py
│   ├── energy_island_parameters.py
│   ├── energy_island_save_results_for_overleaf.py
│   └── load_custom_cost.py
│
├── main.py
│
├── DIC_copernicus_script_updated.py
├── bjerrum_plot_python_process_plot_cleaned_version.py
│
├── pyproject.toml
├── requirements.txt
├── README.md
├── LICENSE
├── .gitignore
│
├── data/       # Generated/downloaded input data
└── outputs/    # Generated model results and figures
```

> The exact paths above should be adjusted if the Copernicus and carbonate-system scripts are stored in a subdirectory in the final repository.

---

## ♻️ Reproducibility Workflow

A typical workflow is:

```text
Copernicus Marine
       │
       ▼
DIC / pH / temperature extraction
       │
       ▼
PyCO2SYS carbonate-system analysis
       │
       ▼
DOC process parameters
       │
       ▼
Energy-island optimisation
       │
       ▼
Capacity, dispatch, cost and sensitivity results
```

The Copernicus/PyCO2SYS analysis determines the seawater and carbonate-system assumptions used by DOC. The optimisation model then uses the resulting DOC techno-economic parameters together with offshore wind, electrolysis, methanol synthesis, and storage assumptions.

---

## 📚 Citation

If you use this code or data, please cite the associated publication.

Citation details will be added following publication.

---

## 📄 Licence

See `LICENSE` for the licence applying to this repository.
