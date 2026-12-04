"""
Aerodynamic heating calculations for reentry vehicles.
All heating returned in W/cm².
"""

import math
from scipy.integrate import trapezoid


def chapman_heating(velocity_ms, density_kgm3, nose_radius_m):
    """
    Chapman heating equation for stagnation point heating.
    Returns: Heat flux in W/cm²
    """
    if velocity_ms <= 0 or density_kgm3 <= 0 or nose_radius_m <= 0:
        return 0.0
    
    velocity_ms = min(velocity_ms, 15000)
    
    # Chapman formula
    q_Wm2 = 1.7415e-4 * math.sqrt(density_kgm3 / nose_radius_m) * (velocity_ms ** 3)
    
    # Convert W/m² to W/cm²
    q_Wcm2 = q_Wm2 / 10000.0
    
    return q_Wcm2


def sutton_graves_heating(velocity_ms, density_kgm3, nose_radius_m):
    """
    Sutton-Graves heating equation.
    Returns: Heat flux in W/cm²
    """
    if velocity_ms <= 0 or density_kgm3 <= 0 or nose_radius_m <= 0:
        return 0.0
    
    velocity_ms = min(velocity_ms, 15000)
    
    try:
        k = 1.83e-4
        q_dot_Wm2 = k * math.sqrt(density_kgm3) * (velocity_ms ** 3) / math.sqrt(nose_radius_m)
        q_dot_Wcm2 = q_dot_Wm2 / 10000.0
        
        return max(q_dot_Wcm2, 0.0)
        
    except (ValueError, ZeroDivisionError, OverflowError):
        return 0.0


def detra_kemp_riddell_heating(velocity_ms, density_kgm3, nose_radius_m, wall_temp=300):
    """
    Detra-Kemp-Riddell heating correlation.
    Returns: Heat flux in W/cm²
    """
    if velocity_ms <= 0 or density_kgm3 <= 0 or nose_radius_m <= 0:
        return 0.0
    
    velocity_ms = min(velocity_ms, 15000)
    
    try:
        enthalpy_ratio = 0.1
        q_dot_Wm2 = 1.1e-4 * math.sqrt(density_kgm3 / nose_radius_m) * (velocity_ms ** 3) * (1 - enthalpy_ratio)
        q_dot_Wcm2 = q_dot_Wm2 / 10000.0
        
        return max(q_dot_Wcm2, 0.0)
        
    except (ValueError, ZeroDivisionError, OverflowError):
        return 0.0


def radiative_heating(velocity_ms, density_kgm3):
    """
    Estimate radiative heating component.
    Radiative heating is significant at hypersonic speeds (> 10 km/s).
    
    This is a VERY simplified model - of course real radiative heating is very complex.
    For most LEO reentries, radiative heating is negligible compared to convective.
    
    Args:
        velocity_ms: Velocity (m/s)
        density_kgm3: Density (kg/m³)
    
    Returns:
        q_rad: Radiative heat flux (W/cm²)
    """
    # Radiative heating only matters at very high speeds
    # Apollo lunar return: ~11 km/s -> some radiative heating
    # LEO return: ~7-8 km/s -> negligible radiative heating
    
    if velocity_ms < 10000:  # Below 10 km/s, ignore radiative
        return 0.0
    
    # For Apollo-level speeds, radiative is still much less than convective
    # Typical ratio: radiative is 10-20% of convective at peak
    
    # Very rough approximation: scale with velocity
    # At 11 km/s, maybe 10-20 W/cm² radiative
    # This is a placeholder - real calculation needs spectral models
    
    if velocity_ms > 11000:
        # Extreme case - cap the contribution
        q_rad = 20.0  # W/cm² (conservative upper bound)
    else:
        # Linear interpolation between 10 km/s (0) and 11 km/s (20)
        q_rad = 20.0 * (velocity_ms - 10000) / 1000.0
    
    return max(q_rad, 0.0)


def total_heating(velocity_ms, density_kgm3, nose_radius_m, method='chapman'):
    """
    Calculate total heating rate.
    Returns: dict with heating in W/cm²
    """
    if method == 'sutton_graves':
        q_conv = sutton_graves_heating(velocity_ms, density_kgm3, nose_radius_m)
    elif method == 'dkr':
        q_conv = detra_kemp_riddell_heating(velocity_ms, density_kgm3, nose_radius_m)
    else:
        q_conv = chapman_heating(velocity_ms, density_kgm3, nose_radius_m)
    
    q_rad = radiative_heating(velocity_ms, density_kgm3)
    q_total = q_conv + q_rad
    
    return {
        'convective': q_conv,
        'radiative': q_rad,
        'total': q_total
    }


def total_heat_load(time_array, heating_rate_array):
    """
    Integrate heating rate over time.
    
    Args:
        time_array: Time in seconds
        heating_rate_array: Heating rate in W/cm²
    
    Returns:
        Total heat load in J/cm² (which equals W·s/cm²)
    """
    if len(time_array) == 0 or len(heating_rate_array) == 0:
        return 0.0
    
    # Trapezoidal integration
    Q_total = trapezoid(heating_rate_array, time_array)
    
    return max(Q_total, 0.0)


def max_heating_altitude_estimate(entry_velocity_ms):
    """
    Estimate altitude of maximum heating.
    """
    if entry_velocity_ms > 10000:
        return 70.0
    elif entry_velocity_ms > 8000:
        return 65.0
    elif entry_velocity_ms > 6000:
        return 60.0
    else:
        return 55.0