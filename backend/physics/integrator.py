"""
Numerical integration for reentry trajectory simulation.
Uses scipy.integrate.solve_ivp (RK45) for adaptive integration.
"""

import numpy as np
from scipy.integrate import solve_ivp, trapezoid
import math
from .constants import R_EARTH, KM_TO_M, M_TO_KM, MIN_ALTITUDE, MAX_TIME
from .dynamics import compute_derivatives, latlon_from_cartesian
from .constants import MIN_ALTITUDE


def altitude_event(t, state):
    """
    Event function for detecting ground impact or minimum altitude.
    Integration terminates when this returns 0.
    """
    x, y, z = state[0:3]
    r = math.sqrt(x**2 + y**2 + z**2)
    altitude_m = r - R_EARTH * KM_TO_M
    altitude_km = altitude_m * M_TO_KM
    
    return altitude_km - MIN_ALTITUDE


altitude_event.terminal = True
altitude_event.direction = -1


def integrate_trajectory(initial_state, vehicle, max_time=MAX_TIME, dt_output=1.0):
    """
    Integrate reentry trajectory using adaptive ODE solver.
    
    Args:
        initial_state: Initial state [x, y, z, vx, vy, vz] (m, m/s)
        vehicle: Vehicle properties dict
        max_time: Maximum simulation time (s)
        dt_output: Output time step (s)
    
    Returns:
        dict: {
            'time': time array (s),
            'state': state array [N x 6],
            'altitude': altitude array (km),
            'velocity': velocity magnitude array (m/s),
            'success': bool,
            'message': str
        }
    """
    t_span = (0, max_time)
    t_eval = np.arange(0, max_time, dt_output)
    
    try:
        sol = solve_ivp(
            fun=lambda t, y: compute_derivatives(t, y, vehicle),
            t_span=t_span,
            y0=initial_state,
            method='RK45',
            t_eval=t_eval,
            events=altitude_event,
            dense_output=True,
            max_step=10.0,
            rtol=1e-6,
            atol=1e-8
        )
        
        if not sol.success:
            return {
                'success': False,
                'message': f'Integration failed: {sol.message}'
            }
        
        time = sol.t
        state = sol.y.T
        
        altitude = np.zeros(len(time))
        velocity = np.zeros(len(time))
        
        for i in range(len(time)):
            x, y, z, vx, vy, vz = state[i]
            
            r = math.sqrt(x**2 + y**2 + z**2)
            altitude[i] = (r - R_EARTH * KM_TO_M) * M_TO_KM
            velocity[i] = math.sqrt(vx**2 + vy**2 + vz**2)
        
        return {
            'success': True,
            'message': 'Integration completed successfully',
            'time': time,
            'state': state,
            'altitude': altitude,
            'velocity': velocity
        }
        
    except Exception as e:
        return {
            'success': False,
            'message': f'Integration error: {str(e)}'
        }


def compute_trajectory_metrics(result, vehicle):
    """
    Calculate key trajectory metrics from integration result.
    Uses NaN-based filtering to remove numerical artifacts.
    
    Args:
        result: Integration result dict
        vehicle: Vehicle properties
    
    Returns:
        dict: Trajectory metrics including heating, g-loads, and landing info
    """
    from .heating import total_heating
    from .dynamics import compute_gload, compute_flight_path_angle
    from .atmosphere import get_density
    
    time = result['time']
    state = result['state']
    altitude = result['altitude']
    velocity = result['velocity']
    
    n = len(time)
    
    # Initialize arrays with NaN
    heating_rate = np.full(n, np.nan)
    g_load = np.full(n, np.nan)
    flight_path_angle = np.full(n, np.nan)
    density = np.full(n, np.nan)
    
    for i in range(n):
        try:
            h = altitude[i]
            v = velocity[i]
            
            # Ignore data outside valid range
            if h < MIN_ALTITUDE or h > 500:
                continue
            
            if v <= 0:
                continue
            
            rho = get_density(h, model='standard')
            density[i] = rho
            
            # Heating rate calculation
            if h > 0 and v > 100:
                heating = total_heating(
                    v, rho,
                    vehicle['nose_radius'],
                    method='chapman'
                )
                heat_val = heating['total']
                
                # Filter unphysical heating spikes
                if heat_val > 200.0:
                    print(f"WARNING: Heating spike filtered: t={time[i]:.1f}s, {heat_val:.1f} W/cm²")
                    heating_rate[i] = np.nan
                elif rho > 0.1 and v > 3000:
                    print(f"WARNING: Unphysical state filtered: rho={rho:.3f}, v={v:.0f}, h={h:.1f}km")
                    heating_rate[i] = np.nan
                else:
                    heating_rate[i] = heat_val
            
            # G-load calculation
            g_val = compute_gload(state[i], vehicle)
            
            # Filter unrealistic g-loads
            if g_val > 9.0:
                print(f"WARNING: G-load filtered: t={time[i]:.1f}s, {g_val:.1f}g")
                g_load[i] = np.nan
            else:
                g_load[i] = g_val
            
            # Flight path angle
            flight_path_angle[i] = compute_flight_path_angle(state[i])
            
        except Exception as e:
            continue
    
    # Find maximum values using NaN-aware functions
    if np.any(~np.isnan(heating_rate)) and np.nanmax(heating_rate) > 0:
        max_heating_idx = np.nanargmax(heating_rate)
    else:
        max_heating_idx = 0
    
    if np.any(~np.isnan(g_load)) and np.nanmax(g_load) > 0:
        max_gload_idx = np.nanargmax(g_load)
    else:
        max_gload_idx = 0
    
    # Landing location
    final_state = state[-1]
    landing_lat, landing_lon = latlon_from_cartesian(
        final_state[0], final_state[1], final_state[2]
    )
    
    # Total heat load
    try:
        valid_mask = ~np.isnan(heating_rate)
        if np.any(valid_mask):
            total_heat = trapezoid(heating_rate[valid_mask], time[valid_mask])
        else:
            total_heat = 0.0
    except:
        total_heat = 0.0
    
    # Convert NaN to 0 for JSON serialization
    heating_rate_clean = np.nan_to_num(heating_rate, nan=0.0)
    g_load_clean = np.nan_to_num(g_load, nan=0.0)
    flight_path_angle_clean = np.nan_to_num(flight_path_angle, nan=0.0)
    density_clean = np.nan_to_num(density, nan=0.0)
    
    # Get max values safely
    max_heating_value = heating_rate[max_heating_idx] if not np.isnan(heating_rate[max_heating_idx]) else 0.0
    max_gload_value = g_load[max_gload_idx] if not np.isnan(g_load[max_gload_idx]) else 0.0
    
    metrics = {
        'flight_time': time[-1],
        'landing_velocity': velocity[-1],
        'landing_latitude': landing_lat,
        'landing_longitude': landing_lon,
        'max_heating_rate': float(max_heating_value),
        'max_heating_time': float(time[max_heating_idx]),
        'max_heating_altitude': float(altitude[max_heating_idx]),
        'max_g_load': float(max_gload_value),
        'max_g_load_time': float(time[max_gload_idx]),
        'max_g_load_altitude': float(altitude[max_gload_idx]),
        'total_heat_load': float(total_heat),
        'heating_rate': heating_rate_clean.tolist(),
        'g_load': g_load_clean.tolist(),
        'flight_path_angle': flight_path_angle_clean.tolist(),
        'density': density_clean.tolist()
    }
    
    return metrics