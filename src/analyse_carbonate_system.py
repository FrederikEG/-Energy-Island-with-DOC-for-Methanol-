# -*- coding: utf-8 -*-
"""
Created on Wed Nov 25 16:42:39 2026

@author: FEGU
"""

import numpy as np
import matplotlib.pyplot as plt
import PyCO2SYS as pyco2


from pathlib import Path

# Path to the directory containing this script
script_dir = Path(__file__).resolve().parent

plot = True

temp_start = 11.3   # °C – used by EVERY pyco2.sys call below (sweep, process, grid)

pH_start = 8.06
rho_seawater = 1.025 #kg/L 
DIC_start = 2113


# --------------------------------
# Initial ocean conditions
# --------------------------------
OceanParams_start = {
    'par1': DIC_start,    # DIC (µmol/kg)
    'par2': pH_start,     # pH
    'par1_type': 2,  # par1 is DIC
    'par2_type': 3,  # par2 is pH
    'temperature': temp_start
}

results_start = pyco2.sys(**OceanParams_start)
    
if plot == True:   
    # --------------------------------
    # Parameter ranges (axes)
    # --------------------------------
    nx = 50  # pCO2 steps
    ny = 50  # pH steps
    
    pCO2_values = np.linspace(0.001e6, 0.08e6, nx)  # µatm
    pH_acid_values = np.linspace(0,14 , ny)
    
    # Storage for results
    
    CO2_converted_series = np.zeros((ny))
    CO2_series = np.zeros((ny))
    carbonate_series = np.zeros((ny))
    bicarbonate_series = np.zeros((ny))
    H_free = np.zeros((ny))
    TA_series = np.zeros((ny))
    
    # --------------------------------
    # Main calculation loop
    # --------------------------------
    for i, ph_acid in enumerate(pH_acid_values):
    
        # Acidified seawater
        OceanParams_acid = {
            'par1': DIC_start,
            'par2': ph_acid,
            'par1_type': 2,
            'par2_type': 3,
            'temperature': temp_start
        }
    
        results_acid = pyco2.sys(**OceanParams_acid)
        acid_alkalinity = results_acid['alkalinity']
        
        CO2_converted = results_acid['CO2']- results_start['CO2']
        CO2_converted_series[i] = CO2_converted
        CO2_series[i] = results_acid['CO2'] 
        H_free[i] = results_acid['Hfree']
        carbonate_series[i] = results_acid['carbonate'] 
        bicarbonate_series[i] = results_acid['bicarbonate'] 
        TA_series[i] = results_acid['alkalinity']
        
import matplotlib.pyplot as plt

# --------------------------------
# CO2 conversion per acid/base equivalent
# --------------------------------

H_added_TA = results_start['alkalinity'] - TA_series

CO2_release = (
    CO2_series - results_start['CO2']
) / H_added_TA

# Exclude points very close to zero acid/base addition
# Here the ratio becomes numerically unstable (approximately 0/0)
tol = 5.0  # µmol/kg

valid = np.abs(H_added_TA) > tol

# Create filtered arrays
pH_plot = pH_acid_values[valid]
CO2_release_plot = CO2_release[valid]

# --------------------------------
# Find maximum
# --------------------------------

imax = np.argmax(CO2_release_plot)

pH_max = pH_plot[imax]
CO2_max = CO2_release_plot[imax]

print(f"Maximum CO2/H+: {CO2_max:.4f}")
print(f"Optimal pH: {pH_max:.2f}")


# --------------------------------
# Plot
# --------------------------------

plt.figure(figsize=(8, 5))

plt.plot(
    pH_plot,
    CO2_release_plot,
    label='CO₂-release',
    linewidth=2
)

# Mark maximum
plt.scatter(
    pH_max,
    CO2_max,
    color='red',
    zorder=5
)

plt.annotate(
    f"Max = {CO2_max:.3f}\n(pH = {pH_max:.2f})",
    xy=(pH_max, CO2_max),
    xytext=(pH_max + 0.5, CO2_max),
    arrowprops=dict(arrowstyle='->')
)

plt.xlabel('pH')
plt.ylabel('CO₂ / H⁺')
plt.ylim(0, 1.1)
plt.title(f'CO₂ release vs pH at {temp_start} °C')
plt.legend()
plt.grid(True, alpha=0.3)

plt.tight_layout()
plt.show()



#%%% Process plot

# temp_start is set at the top of the script

# --------------------------------
# Initial ocean conditions
# --------------------------------
OceanParams_process_start = {
    'par1': DIC_start,    # DIC (µmol/kg)
    'par2': pH_start,     # pH
    'par1_type': 2,  # par1 is DIC
    'par2_type': 3,  # par2 is pH
    'temperature': temp_start
}

results_process_start = pyco2.sys(**OceanParams_process_start)


# Acidified seawater
OceanParams_process_acid = {
    'par1': DIC_start,
    'par2': pH_max,
    'par1_type': 2,
    'par2_type': 3,
    'temperature': temp_start
}


results_process_acid = pyco2.sys(**OceanParams_process_acid)

eta_capture = 0.7891  # digdaya
eta_membrane = 0.8 # digday. They state it for pH 4. Here we use it for the optimal pH. 


CO2_process_remaining = results_process_acid['CO2']*(1-eta_membrane)
CO2_process_captured = results_process_acid['CO2']*eta_membrane


DIC_3 = results_process_start['dic']-CO2_process_captured
alkalinity_process_captured = results_process_acid['alkalinity'] 


# CO2 depleted seawater
OceanParams_process_depleted = {
    'par1': DIC_3,
    'par2': alkalinity_process_captured,
    'par1_type': 2,
    'par2_type': 1,
    'temperature': temp_start
}


results_process_depleted = pyco2.sys(**OceanParams_process_depleted)


# alkalinity restored 
OceanParams_process_alkalinity_restored = {
    'par1': DIC_3,
    'par2': results_process_start['alkalinity'],
    'par1_type': 2,
    'par2_type': 1,
    'temperature': temp_start
}


results_process_alkalinity_restored = pyco2.sys(**OceanParams_process_alkalinity_restored)

#%%%

#calculate the added H+ ions

h_plus_start = results_process_start['Hfree'] # μmol·kg−1.
h_plus_acid = results_process_acid['Hfree'] #μmol·kg−1.

h_plus_added = h_plus_acid-h_plus_start #μmol·kg−1.


#%%% Carbonate speciation pie charts for the four process stages (standalone cell)
# Paste at the END of the script. Reads only results already computed above:
# results_process_start / _acid / _depleted / _alkalinity_restored, temp_start.
# All new variable names start with "pie_" so nothing above is overwritten.

def pie_val(r, key):
    return float(np.squeeze(r[key]))

pie_states = [
    ('Open sea: atmosphere/\nsurface water equilibrium',               results_process_start),
    ('Acidified',           results_process_acid),
    ('CO$_2$ depleted',     results_process_depleted),
    ('Alkalinity restored', results_process_alkalinity_restored),
]
pie_species = [('CO$_2$ (aq)', 'CO2',         'tab:red'),
               ('HCO$_3^-$',   'bicarbonate', 'tab:blue'),
               ('CO$_3^{2-}$', 'carbonate',   'tab:green')]

# Hide percentage text for slivers < 1 % so labels don't pile up
def pie_autopct(pct):
    return f'{pct:.1f} %' if pct >= 1 else ''

print(f"\nCarbonate speciation at {temp_start} °C (µmol/kg)")
print(f"{'Stage':<22}{'CO2':>8}{'HCO3-':>8}{'CO3--':>8}{'DIC':>8}{'pH':>7}")

fig_pie, axes_pie = plt.subplots(1, 4, figsize=(14, 4.2))

for ax_p, (lab, r) in zip(axes_pie, pie_states):
    pie_conc = [pie_val(r, key) for _, key, _ in pie_species]
    pie_dic  = pie_val(r, 'dic')
    pie_pH   = pie_val(r, 'pH')

    ax_p.pie(pie_conc,
             colors=[c for _, _, c in pie_species],
             autopct=pie_autopct, pctdistance=0.7, startangle=90,
             wedgeprops=dict(edgecolor='white', linewidth=1.2),
             textprops=dict(fontsize=9, color='white', fontweight='bold'))
    ax_p.set_title(f'{lab}\nDIC {pie_dic:.0f} µmol/kg, pH {pie_pH:.2f}', fontsize=10)
    ax_p.set_aspect('equal')

    print(f"{lab.replace('$_2$', '2'):<22}"
          f"{pie_conc[0]:>8.0f}{pie_conc[1]:>8.0f}{pie_conc[2]:>8.0f}"
          f"{pie_dic:>8.0f}{pie_pH:>7.2f}")

fig_pie.legend([n for n, _, _ in pie_species], loc='lower center', ncol=3,
               fontsize=10, frameon=False)
fig_pie.suptitle(f'Carbonate speciation (share of DIC) at each process stage ({temp_start} °C)',
                 fontsize=12)
plt.tight_layout(rect=(0, 0.08, 1, 0.95))
plt.show()


#%%% Process plot in DIC–TA space with isolines + acid/base equivalents (standalone cell)
# Paste at the END of the script (replaces the previous "eqp_" cell).
# Reads only results already computed above:
# results_process_start / _acid / _depleted / _alkalinity_restored,
# CO2_process_captured, rho_seawater, temp_start.
# All new variable names start with "eqp_" so nothing above is overwritten.

def eqp_val(r, key):
    return float(np.squeeze(r[key]))

EQP_START_LABEL = 'Open sea: atmosphere/\nsurface water equilibrium'
EQP_UNIT = 'µmol kg$^{-1}$ seawater'          # used in axes + info box

eqp_states = [
    (EQP_START_LABEL,       results_process_start),
    ('Acidified',           results_process_acid),
    ('CO$_2$ depleted',     results_process_depleted),
    ('Alkalinity restored', results_process_alkalinity_restored),
]
eqp_labels = [s[0] for s in eqp_states]
eqp_dic = np.array([eqp_val(r, 'dic')        for _, r in eqp_states])
eqp_ta  = np.array([eqp_val(r, 'alkalinity') for _, r in eqp_states])

# --------------------------------
# Acid / base equivalents
# Strong acid lowers TA 1:1, strong base raises TA 1:1, CO2 stripping leaves TA unchanged
# --------------------------------
eqp_acid = eqp_ta[0] - eqp_ta[1]                       # µmol H+  per kg seawater
eqp_base = eqp_ta[3] - eqp_ta[2]                       # µmol OH- per kg seawater
eqp_CO2  = float(np.squeeze(CO2_process_captured))     # µmol CO2 per kg seawater
eqp_drawdown = eqp_dic[0] - eqp_dic[3]                 # DIC re-taken up from the air
eqp_acid_cum = [0.0, eqp_acid, eqp_acid, eqp_acid]
eqp_base_cum = [0.0, 0.0, 0.0, eqp_base]

print(f"\nAcid/base equivalents at {temp_start} °C (cumulative, µmol per kg seawater)")
print(f"{'Point':<30}{'DIC':>8}{'TA':>8}{'Acid':>8}{'Base':>8}")
for lab, d, t, a, b in zip(['Open sea (equilibrium)', 'Acidified', 'CO2 depleted',
                            'Alkalinity restored'],
                           eqp_dic, eqp_ta, eqp_acid_cum, eqp_base_cum):
    print(f"{lab:<30}{d:>8.0f}{t:>8.0f}{a:>8.0f}{b:>8.0f}")
print(f"Acid added:   {eqp_acid:.0f} µmol/kg seawater = {eqp_acid*rho_seawater/1000:.2f} mol/m³")
print(f"Base added:   {eqp_base:.0f} µmol/kg seawater = {eqp_base*rho_seawater/1000:.2f} mol/m³")
print(f"CO2 captured: {eqp_CO2:.0f} µmol/kg seawater")
print(f"Atmospheric CO2 drawdown to re-equilibrate: {eqp_drawdown:.0f} µmol/kg seawater")
print(f"H+ per CO2 captured: {eqp_acid/eqp_CO2:.2f} mol/mol")

# --------------------------------
# DIC–TA grid for isolines (one vectorised call). TA axis starts at 0.
# --------------------------------
eqp_n = 60
eqp_pad_dic = 0.15 * (eqp_dic.max() - eqp_dic.min()) + 50
eqp_dic_grid = np.linspace(eqp_dic.min() - eqp_pad_dic, eqp_dic.max() + eqp_pad_dic, eqp_n)
eqp_ta_top   = eqp_ta.max() + 0.12 * (eqp_ta.max() - eqp_ta.min()) + 50
eqp_ta_grid  = np.linspace(0, eqp_ta_top, eqp_n)
eqp_DIC_g, eqp_TA_g = np.meshgrid(eqp_dic_grid, eqp_ta_grid)

eqp_grid = pyco2.sys(
    par1=eqp_DIC_g.ravel(), par2=eqp_TA_g.ravel(),
    par1_type=2, par2_type=1,
    temperature=temp_start,
)
eqp_pH_g   = np.ma.masked_invalid(np.reshape(eqp_grid['pH'],   eqp_DIC_g.shape))
eqp_pCO2_g = np.ma.masked_invalid(np.reshape(eqp_grid['pCO2'], eqp_DIC_g.shape))

# --------------------------------
# Plot (larger fonts / thicker lines only inside this cell)
# --------------------------------
with plt.rc_context({'font.size': 13, 'axes.titlesize': 15, 'axes.labelsize': 14,
                     'xtick.labelsize': 12, 'ytick.labelsize': 12,
                     'legend.fontsize': 12, 'axes.linewidth': 1.2}):

    fig_eqp, ax_eqp = plt.subplots(figsize=(11, 10))

    # pH isolines
    eqp_pH_lo = float(np.nanmin(eqp_pH_g.filled(np.nan)))
    eqp_pH_hi = float(np.nanmax(eqp_pH_g.filled(np.nan)))
    eqp_pH_levels = np.arange(np.floor(eqp_pH_lo), np.ceil(eqp_pH_hi) + 0.01, 0.5)
    if len(eqp_pH_levels) > 0:
        eqp_cs_pH = ax_eqp.contour(eqp_DIC_g, eqp_TA_g, eqp_pH_g, levels=eqp_pH_levels,
                                   colors='slategrey', linewidths=1.2)
        ax_eqp.clabel(eqp_cs_pH, fmt='pH %.1f', fontsize=10.5)

    # pCO2 isolines (log-spaced)
    eqp_p_lo = float(np.nanmin(eqp_pCO2_g.filled(np.nan)))
    eqp_p_hi = float(np.nanmax(eqp_pCO2_g.filled(np.nan)))
    eqp_cand = np.array([50, 100, 200, 500, 1000, 2000, 5000,
                         1e4, 2e4, 5e4, 1e5, 2e5, 5e5])
    eqp_pCO2_levels = eqp_cand[(eqp_cand > eqp_p_lo) & (eqp_cand < eqp_p_hi)]
    if len(eqp_pCO2_levels) > 0:
        eqp_cs_p = ax_eqp.contour(eqp_DIC_g, eqp_TA_g, eqp_pCO2_g, levels=eqp_pCO2_levels,
                                  colors='peru', linestyles='--', linewidths=1.2)
        ax_eqp.clabel(eqp_cs_p, fmt='%g µatm', fontsize=10.5)

    # Atmospheric equilibrium (~420 µatm)
    if eqp_p_lo < 420 < eqp_p_hi:
        eqp_cs_atm = ax_eqp.contour(eqp_DIC_g, eqp_TA_g, eqp_pCO2_g, levels=[420],
                                    colors='black', linewidths=2.2)
        ax_eqp.clabel(eqp_cs_atm, fmt='420 µatm (atm.)', fontsize=10.5)

    # Process path arrows (engineered steps)
    eqp_arrow = dict(arrowstyle='-|>', color='black', lw=2.6, mutation_scale=22,
                     shrinkA=7, shrinkB=7)
    for i in range(len(eqp_dic) - 1):
        ax_eqp.annotate('', xy=(eqp_dic[i+1], eqp_ta[i+1]),
                        xytext=(eqp_dic[i], eqp_ta[i]),
                        arrowprops=eqp_arrow, zorder=4)

    # Closing arrow: alkalinity restored -> open sea (natural air-sea re-equilibration)
    eqp_drawdown_col = 'tab:green'
    ax_eqp.annotate('', xy=(eqp_dic[0], eqp_ta[0]), xytext=(eqp_dic[3], eqp_ta[3]),
                    arrowprops=dict(arrowstyle='-|>', color=eqp_drawdown_col, lw=2.6,
                                    ls='--', mutation_scale=22, shrinkA=7, shrinkB=7),
                    zorder=4)
    ax_eqp.annotate(f'Atmospheric CO$_2$ drawdown\n(+{eqp_drawdown:.0f} µmol/kg DIC)',
                    (0.5 * (eqp_dic[3] + eqp_dic[0]), eqp_ta[3]),
                    textcoords='offset points', xytext=(0, 10), ha='center', va='bottom',
                    fontsize=12, color=eqp_drawdown_col, fontweight='bold', zorder=6,
                    bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none', alpha=0.9))

    # Step labels at arrow midpoints: what each step adds/removes
    eqp_step_text = [
        f'+{eqp_acid:.0f} µmol/kg H$^+$',
        f'−{eqp_CO2:.0f} µmol/kg CO$_2$',
        f'+{eqp_base:.0f} µmol/kg OH$^-$',
    ]
    eqp_step_offset = [(-12, 0), (0, -16), (12, 0)]   # left of drop, under strip, right of rise
    eqp_step_ha     = ['right', 'center', 'left']
    for i, (txt, off, ha) in enumerate(zip(eqp_step_text, eqp_step_offset, eqp_step_ha)):
        mx = 0.5 * (eqp_dic[i] + eqp_dic[i+1])
        my = 0.5 * (eqp_ta[i]  + eqp_ta[i+1])
        ax_eqp.annotate(txt, (mx, my), textcoords='offset points', xytext=off,
                        ha=ha, va='center' if i != 1 else 'top',
                        fontsize=12, color='dimgrey', zorder=6,
                        bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none',
                                  alpha=0.9))

    # Points + labels (offsets chosen so labels sit away from arrows and the plot edge)
    eqp_colors = ['tab:blue', 'tab:red', 'tab:orange', 'tab:green']
    eqp_lab_pos = [((-12, -14), 'right', 'top'),      # open sea: below-left
                   ((-12,  12), 'right', 'bottom'),   # acidified: above-left
                   (( 12,  12), 'left',  'bottom'),   # depleted: above-right
                   (( 12, -14), 'left',  'top')]      # restored: below-right
    for x, y, lab, c, a, b, (off, ha, va) in zip(eqp_dic, eqp_ta, eqp_labels, eqp_colors,
                                                 eqp_acid_cum, eqp_base_cum, eqp_lab_pos):
        ax_eqp.scatter(x, y, s=150, color=c, edgecolor='black', linewidth=1.2,
                       zorder=5, label=lab.replace('/\n', '/').replace('\n', ' '))
        ax_eqp.annotate(f'{lab}\nDIC {x:.0f}, TA {y:.0f}\nacid {a:.0f} / base {b:.0f}',
                        (x, y), textcoords='offset points', xytext=off, ha=ha, va=va,
                        fontsize=11.5, zorder=6,
                        bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none',
                                  alpha=0.9))

    # Legend entries for line styles
    ax_eqp.plot([], [], color='slategrey', lw=1.2, label='pH isolines')
    ax_eqp.plot([], [], color='peru', ls='--', lw=1.2, label='pCO$_2$ isolines')
    ax_eqp.plot([], [], color='black', lw=2.2, label='420 µatm (atm. equilibrium)')
    ax_eqp.plot([], [], color=eqp_drawdown_col, ls='--', lw=2.6,
                label='Atmospheric CO$_2$ drawdown')

    ax_eqp.set_xlabel(f'DIC ({EQP_UNIT})')
    ax_eqp.set_ylabel(f'Total alkalinity ({EQP_UNIT})')
    ax_eqp.set_title(f'Direct ocean capture: process path with acid/base equivalents '
                     f'({temp_start} °C)')
    ax_eqp.set_xlim(eqp_dic_grid[0], eqp_dic_grid[-1])
    ax_eqp.set_ylim(0, eqp_ta_grid[-1])

    # Legend + summary box underneath the axes
    eqp_leg = ax_eqp.legend(loc='upper center', bbox_to_anchor=(0.5, -0.09),
                            ncol=2, frameon=False)
    fig_eqp.canvas.draw()                                  # need legend extent
    eqp_leg_bb = eqp_leg.get_window_extent().transformed(ax_eqp.transAxes.inverted())
    ax_eqp.text(0.5, eqp_leg_bb.y0 - 0.02,
                f'H$^+$ per CO$_2$ captured: {eqp_acid/eqp_CO2:.2f} mol mol$^{{-1}}$   |   '
                f'acid/base values cumulative\n'
                f'All concentrations in µmol per kg seawater (ρ = {rho_seawater} kg L$^{{-1}}$)',
                transform=ax_eqp.transAxes, ha='center', va='top', fontsize=12,
                bbox=dict(boxstyle='round,pad=0.4', fc='white', ec='lightgrey'))

    plt.tight_layout()
    plt.show()


#%% Calculate capture efficiency and seawater requirement

# Initial DIC and captured CO2 [µmol/kg seawater]
DIC_initial = float(np.squeeze(results_process_start['dic']))
CO2_captured = float(np.squeeze(CO2_process_captured))

# --------------------------------
# Capture efficiency
# --------------------------------
eta_capture_calculated = CO2_captured / DIC_initial

# --------------------------------
# CO2 captured per m3 seawater
# --------------------------------
# µmol/kg * kg/L * 1000 L/m3 * 1e-6 mol/µmol
CO2_captured_mol_m3 = (
    CO2_captured
    * rho_seawater
    * 1000
    * 1e-6
)

# Convert mol CO2/m3 to kg CO2/m3
M_CO2 = 44.01e-3  # kg/mol

CO2_captured_kg_m3 = (
    CO2_captured_mol_m3 * M_CO2
)

# --------------------------------
# Seawater requirement
# --------------------------------
# m3 seawater required per tonne CO2 captured
water_flow_m3_tCO2 = 1000 / CO2_captured_kg_m3

print("\n--- DOC performance ---")
print(f"Initial DIC:          {DIC_initial:.2f} µmol/kg")
print(f"CO2 captured:         {CO2_captured:.2f} µmol/kg")
print(f"Capture efficiency:   {eta_capture_calculated*100:.2f} %")
print(f"CO2 captured:         {CO2_captured_kg_m3:.5f} kg/m3 seawater")
print(f"Seawater requirement: {water_flow_m3_tCO2:.0f} m3/tCO2")
