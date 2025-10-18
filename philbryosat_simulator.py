"""
PhilBryoSat Dynamic Simulation
Interactive Bokeh-based ecosystem simulator
"""
from bokeh.plotting import figure
from bokeh.models import ColumnDataSource, Slider, CustomJS
from bokeh.layouts import column, row
from bokeh.resources import INLINE
from bokeh.embed import file_html
import numpy as np
import time as _time_mod
import webbrowser
import os
import sys

def run_simulation():
    # Initial simulation parameters
    days = 30
    dt = 0.1
    n = int(days / dt) + 1
    
    # Initialize arrays
    time_vals = np.linspace(0, days, n)
    moss_biomass = np.zeros(n)
    fungal_biomass = np.zeros(n)
    aphid_count = np.zeros(n)
    o2_percent = np.zeros(n)
    co2_percent = np.zeros(n)
    cum_dose_gy = np.zeros(n)
    
    # Initial conditions
    moss_biomass[0] = 0.1
    fungal_biomass[0] = 0.05
    aphid_count[0] = 20.0
    o2_percent[0] = 21.0
    co2_percent[0] = 0.04
    cum_dose_gy[0] = 0.0
    
    # Run initial simulation
    for i in range(1, n):
        # Simple forward Euler integration with basic dynamics
        moss_biomass[i] = max(moss_biomass[i-1] + 0.01 * dt, 0.0)
        fungal_biomass[i] = max(fungal_biomass[i-1] + 0.005 * dt, 0.0)
        aphid_count[i] = max(aphid_count[i-1] + 0.5 * dt, 0.0)
        o2_percent[i] = 21.0 + 0.1 * np.sin(i * dt * 0.1)
        co2_percent[i] = 0.04 + 0.01 * np.sin(i * dt * 0.1)
        cum_dose_gy[i] = cum_dose_gy[i-1] + 0.0005 * dt
    
    # Prepare initial data
    init_data = {
        'day': time_vals.tolist(),
        'moss': moss_biomass.tolist(),
        'fungus': fungal_biomass.tolist(),
        'aphids': aphid_count.tolist(),
        'o2': o2_percent.tolist(),
        'co2': co2_percent.tolist(),
        'dose': cum_dose_gy.tolist()
    }
    
    source = ColumnDataSource(data=init_data)
    
    # Create figures
    p1 = figure(height=300, width=750, title='Biomass and Population')
    p1.line('day', 'moss', source=source, color='green', line_width=3, legend_label='Moss')
    p1.line('day', 'fungus', source=source, color='sienna', line_width=2, legend_label='Fungus')
    p1.line('day', 'aphids', source=source, color='steelblue', line_width=2, line_dash='dashed', legend_label='Aphids')
    p1.xaxis.axis_label = 'Day'
    p1.yaxis.axis_label = 'Biomass / Count'
    p1.legend.location = "top_left"
    
    p2 = figure(height=300, width=750, title='Gas Dynamics')
    p2.line('day', 'o2', source=source, color='darkgreen', line_width=2, legend_label='O2 %')
    p2.line('day', 'co2', source=source, color='darkred', line_width=2, legend_label='CO2 %')
    p2.xaxis.axis_label = 'Day'
    p2.yaxis.axis_label = 'Percent'
    p2.legend.location = "top_left"
    
    p3 = figure(height=260, width=750, title='Cumulative Effective Dose')
    p3.line('day', 'dose', source=source, color='black', line_width=2)
    p3.xaxis.axis_label = 'Day'
    p3.yaxis.axis_label = 'Gy'
    
    # Sliders for key parameters and initial conditions
    s_light = Slider(start=0.05, end=2.0, step=0.05, value=1.0, title='Light level (relative)')
    s_shield = Slider(start=0.1, end=1.0, step=0.05, value=0.5, title='Passive shield factor (0-1)')
    s_mu_f = Slider(start=0.0, end=0.6, step=0.01, value=0.15, title='Fungal attenuation mu (1/a.u.)')
    s_days = Slider(start=10, end=120, step=5, value=30, title='Simulation days')
    s_m0 = Slider(start=0.01, end=1.0, step=0.01, value=0.1, title='Initial moss biomass')
    s_f0 = Slider(start=0.0, end=1.0, step=0.01, value=0.05, title='Initial fungal biomass')
    s_a0 = Slider(start=0.0, end=200.0, step=1.0, value=20.0, title='Initial aphid count')
    s_pmax = Slider(start=0.1, end=2.0, step=0.05, value=0.8, title='Max photosynthesis (p_max)')
    
    # Constants passed into JS
    consts = dict(
        k_light=0.3,
        k_co2=0.02,
        T_opt=22.0,
        T_c=22.0,
        sigma_T=5.0,
        micro_g=0.85,
        r_moss=0.6,
        k_moss=5.0,
        resp_m=0.05,
        pmax=0.8,
        r_f=0.4,
        m_f=0.05,
        resp_f=0.03,
        k_res=0.2,
        exu=0.05,
        honey=0.02,
        k_rad_boost=1.5,
        r_a=0.8,
        m_a=0.1,
        resp_a=0.005,
        sugar_feed=1.0,
        k_feed=0.5,
        dose_rate=0.0005,
        alpha_m=40.0,
        alpha_f=10.0,
        alpha_a=60.0
    )
    
    callback = CustomJS(args=dict(src=source,
                                  s_light=s_light,
                                  s_shield=s_shield,
                                  s_mu_f=s_mu_f,
                                  s_days=s_days,
                                  s_m0=s_m0,
                                  s_f0=s_f0,
                                  s_a0=s_a0,
                                  s_pmax=s_pmax,
                                  **consts), code="""
        function f_light(L, k){ return L / (L + k); }
        function f_co2(C, k){ return C / (C + k); }
        function f_temp(T, Topt, sigma){ var z = (T - Topt) / sigma; return Math.exp(-0.5 * z * z); }
    
        var L = s_light.value;
        var shield = s_shield.value;
        var mu_f = s_mu_f.value;
        var days = s_days.value;
        var m0 = s_m0.value;
        var f0 = s_f0.value;
        var a0 = s_a0.value;
        var pmax = s_pmax.value;
    
        var dt = 0.1;
        var n = Math.floor(days / dt) + 1;
    
        var t = new Array(n);
        var M = new Array(n);
        var F = new Array(n);
        var A = new Array(n);
        var O2 = new Array(n);
        var CO2 = new Array(n);
        var D = new Array(n);
    
        t[0] = 0.0; M[0] = m0; F[0] = f0; A[0] = a0; O2[0] = 21.0; CO2[0] = 0.04; D[0] = 0.0;
    
        var phiL = f_light(L, k_light);
        var phiT = f_temp(T_c, T_opt, sigma_T);
    
        for (var i = 1; i < n; i++){
            var dose_eff = dose_rate * shield * Math.exp(-mu_f * F[i-1]);
            D[i] = D[i-1] + dose_eff * dt;
    
            var phiC = f_co2(Math.max(CO2[i-1], 0.0), k_co2);
            var photos = pmax * phiL * phiC * phiT * micro_g * M[i-1];
    
            var moss_pen = Math.exp(-alpha_m * dose_eff * dt);
            var dmoss = (r_moss * M[i-1] * (1.0 - M[i-1] / k_moss)) * phiL * phiT * micro_g;
            dmoss = dmoss * moss_pen + photos * 0.1;
    
            var resource = exu * M[i-1] + honey * A[i-1];
            var fboost = 1.0 + k_rad_boost * dose_eff;
            var dfungus = (r_f * resource / (resource + k_res + 1e-9)) * F[i-1] * fboost - m_f * F[i-1];
            dfungus = dfungus * Math.exp(-alpha_f * dose_eff * dt);
    
            var feed = sugar_feed * M[i-1] / (k_feed + M[i-1] + 1e-9);
            var ap_pen = Math.exp(-alpha_a * dose_eff * dt);
            var daphid = (r_a * feed * A[i-1] - m_a * A[i-1]) * ap_pen;
    
            var o2_prod = photos * 0.8;
            var o2_cons = resp_m * M[i-1] + resp_f * F[i-1] + resp_a * A[i-1];
            var dO2 = (o2_prod - o2_cons) * dt;
    
            var co2_prod = o2_cons * 0.7;
            var co2_cons = photos * 0.6;
            var dCO2 = (co2_prod - co2_cons) * dt;
    
            M[i] = Math.max(M[i-1] + dmoss * dt, 0.0);
            F[i] = Math.max(F[i-1] + dfungus * dt, 0.0);
            A[i] = Math.max(A[i-1] + daphid * dt, 0.0);
    
            O2[i] = O2[i-1] + dO2; if (O2[i] < 0.0) { O2[i] = 0.0; } if (O2[i] > 21.0) { O2[i] = 21.0; }
            CO2[i] = Math.max(CO2[i-1] + dCO2, 0.0);
            t[i] = i * dt;
        }
    
        src.data = { day: t, moss: M, fungus: F, aphids: A, o2: O2, co2: CO2, dose: D };
        src.change.emit();
    """)
    
    for w in [s_light, s_shield, s_mu_f, s_days, s_m0, s_f0, s_a0, s_pmax]:
        w.js_on_change('value', callback)
    
    layout = column(p1, p2, p3, row(s_light, s_shield, s_mu_f), row(s_days, s_m0, s_f0), row(s_a0, s_pmax))
    html = file_html(layout, resources=INLINE, title='PhilBryoSat Dynamic Simulation')
    
    # Determine output path
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        base_path = os.path.dirname(sys.executable)
    else:
        # Running as script
        base_path = os.path.dirname(os.path.abspath(__file__))
    
    fname = os.path.join(base_path, 'philbryosat_simulation.html')
    
    with open(fname, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f'Saved interactive simulation to {fname}')
    
    # Open in default browser
    webbrowser.open('file://' + os.path.abspath(fname))
    
    return fname

if __name__ == '__main__':
    try:
        output_file = run_simulation()
        print(f'\nSimulation opened in your default browser.')
        print(f'File saved at: {output_file}')
        input('\nPress Enter to exit...')
    except Exception as e:
        print(f'Error: {e}')
        input('\nPress Enter to exit...')