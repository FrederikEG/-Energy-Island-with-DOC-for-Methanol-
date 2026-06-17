# 🌊 Can the Ocean Fuel Energy Islands?
## Techno-Economic Assessment of Direct Ocean Capture for e-Methanol

This repository contains the modelling framework, data, and analysis supporting the study:

> **“Can the Ocean Fuel Energy Islands? A Techno-Economic Assessment of Direct Ocean Capture for e-Methanol”**  
> Frederik Erhard Gullach et al.

---

## 📖 Overview

This project investigates the integration of **Direct Ocean Capture (DOC)** with **offshore energy islands (OEIs)** for the production of **green e-methanol**.

The system combines:
- Offshore wind energy  
- Hydrogen production via electrolysis  
- CO₂ extraction from seawater (DOC)  
- Methanol synthesis (Power-to-X)  
- Multi-vector storage (electricity, H₂, CO₂, methanol)

The goal is to evaluate:
- Optimal **system design (capacity & dispatch)**
- **Cost drivers** of e-methanol production  
- The role of DOC in offshore carbon sourcing  

---

## 🔑 Key Findings

- **Near-continuous DOC operation** (~91% utilization) is optimal due to high capital cost  
- **CO₂ storage** plays a critical role in balancing system dynamics  
- **e-Methanol cost (~2.64 €/kg)** is driven primarily by technology costs—not wind variability  
- DOC **vacuum stripping is the dominant cost and energy driver**  
- The concept is currently **not cost-competitive** with fossil methanol (~5× higher cost)  

---

## ⚙️ Model Description

The system is modeled as an **integrated techno-economic optimization problem**:

- **Temporal resolution:** Hourly (1 year)
- **Objective:** Minimize total system cost
- **Method:** Linear optimization (capacity + dispatch co-optimization)

### System Components



- Offshore wind turbines (electricity supply)
- Direct Ocean Capture:
  - Electrochemical pH swing
  - Vacuum stripping
- Hydrogen electrolysis (AEC)
- Methanol synthesis
- Storage systems:
  - Batteries
  - Hydrogen
  - CO₂
  - Methanol
  - Acid/base (DOC flexibility)

---

## 📊 Results Snapshot

### Capacity & Operation

- Wind capacity increases significantly to handle variability
- Electrolysis is oversized to follow renewable generation
- DOC operates **almost flat at full load**

### Storage Role

- **CO₂ storage**: long-term balancing (~172 hours supply)
- **H₂ storage**: medium-term balancing
- **Batteries**: short-term balancing

### Cost Breakdown



- DOC vacuum dominates CAPEX (~45%)
- Electrolysis and wind also significant contributors

---

## 💸 Key Metrics

| Metric | Value |
|------|------|
| Levelized Cost of Methanol (LCoM) | **~2.64 €/kg** |
| Fossil Methanol (EU avg 2024) | ~0.50 €/kg |
| Cost increase vs fossil | ~5.25× |
| CO₂ abatement cost | ~1,500 €/tCO₂ |
| Constant electricity scenario | 2.31 €/kg |

---

## 🔍 Research Contributions

This work contributes by:

1. **Integrating DOC into offshore e-fuel systems**
2. Performing **capacity + dispatch optimization**
3. Introducing **indirect DOC (acid/base storage)**
4. Quantifying **cost and flexibility trade-offs**
5. Identifying **technology bottlenecks for scalability**

---

## 🚧 Limitations

- Off-grid system (no grid interaction)
- No offshore installation costs included
- Emerging technologies with uncertain cost projections
- Linear modelling simplifications

---

## 🔮 Future Work

- Co-location of DOC with:
  - Desalination plants  
  - Seawater heat pumps  
- Integration with broader energy systems
- Reduction of DOC capital costs
- Hybrid offshore energy hubs

---

## 📂 Repository Structure

```bash
.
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
├── pyproject.toml
├── requirements.txt
│
├── README.md
├── LICENSE
├── .gitignore
│
├── data/        # (generated at runtime)
└── outputs/     # (generated at runtime)
