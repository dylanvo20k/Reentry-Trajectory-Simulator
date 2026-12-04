"""
Atmospheric density, temperature, and pressure models.
Implements US Standard Atmosphere 1976 and exponential approximation.
"""

import math
import numpy as np
from .constants import (
    RHO_0, T_0, P_0, R_GAS, G0, R_EARTH, KM_TO_M,
    ATMOSPHERIC_LAYERS
)


def exponential_density(altitude_km):
    """
    Simple exponential atmospheric density model.
    Good approximation for quick calculations.
    
    Args:
        altitude_km: Altitude above sea level (km)
    
    Returns:
        density: Atmospheric density (kg/m³)
    """
    h = altitude_km * KM_TO_M  # Convert to meters
    
    # Scale height (meters)
    H = 7500.0
    
    # Exponential decay
    density = RHO_0 * math.exp(-h / H)
    
    return density


def standard_atmosphere(altitude_km):
    """
    US Standard Atmosphere 1976 model.
    Returns atmospheric properties at given altitude.
    
    Args:
        altitude_km: Altitude above sea level (km)
    
    Returns:
        dict: {
            'density': density (kg/m³),
            'temperature': temperature (K),
            'pressure': pressure (Pa)
        }
    """
    h = altitude_km  # Work in km
    
    # Above 86 km, use exponential approximation
    if h > 86.0:
        T = 186.87  # Constant temperature
        rho = exponential_density(h)
        P = rho * R_GAS * T
        return {'density': rho, 'temperature': T, 'pressure': P}
    
    # Below sea level
    if h < 0:
        h = 0
    
    # Find the appropriate atmospheric layer
    layer = None
    for lyr in ATMOSPHERIC_LAYERS:
        if lyr['h_base'] <= h <= lyr['h_top']:
            layer = lyr
            break
    
    if layer is None:
        layer = ATMOSPHERIC_LAYERS[-1]
    
    h_base = layer['h_base']
    T_base = layer['T_base']
    L = layer['lapse_rate']  # Temperature lapse rate (K/km)
    
    # Temperature at altitude
    T = T_base + L * (h - h_base)
    
    # Pressure calculation depends on lapse rate
    if abs(L) < 1e-6:  # Isothermal layer
        # Get pressure at base of layer
        P_base = _get_pressure_at_layer_base(h_base)
        exponent = -G0 * (h - h_base) * KM_TO_M / (R_GAS * T_base)
        P = P_base * math.exp(exponent)
    else:  # Gradient layer
        P_base = _get_pressure_at_layer_base(h_base)
        exponent = -G0 / (R_GAS * L / KM_TO_M)
        P = P_base * (T / T_base) ** exponent
    
    # Density from ideal gas law
    rho = P / (R_GAS * T)
    
    return {
        'density': rho,
        'temperature': T,
        'pressure': P
    }


def _get_pressure_at_layer_base(h_base):
    """
    Calculate pressure at the base of an atmospheric layer.
    Uses recursive calculation through layers.
    """
    if h_base == 0:
        return P_0
    
    # Find all layers below this one
    P = P_0
    prev_h = 0
    
    for layer in ATMOSPHERIC_LAYERS:
        if layer['h_top'] <= h_base:
            h_b = layer['h_base']
            h_t = layer['h_top']
            T_b = layer['T_base']
            L = layer['lapse_rate']
            
            if abs(L) < 1e-6:  # Isothermal
                exponent = -G0 * (h_t - h_b) * KM_TO_M / (R_GAS * T_b)
                P = P * math.exp(exponent)
            else:  # Gradient
                T_t = T_b + L * (h_t - h_b)
                exponent = -G0 / (R_GAS * L / KM_TO_M)
                P = P * (T_t / T_b) ** exponent
        elif layer['h_base'] < h_base <= layer['h_top']:
            h_b = layer['h_base']
            T_b = layer['T_base']
            L = layer['lapse_rate']
            
            if abs(L) < 1e-6:  # Isothermal
                exponent = -G0 * (h_base - h_b) * KM_TO_M / (R_GAS * T_b)
                P = P * math.exp(exponent)
            else:  # Gradient
                T = T_b + L * (h_base - h_b)
                exponent = -G0 / (R_GAS * L / KM_TO_M)
                P = P * (T / T_b) ** exponent
            break
    
    return P


def get_density(altitude_km, model='standard'):
    """
    Get atmospheric density at altitude using specified model.
    
    Args:
        altitude_km: Altitude (km)
        model: 'standard' or 'exponential'
    
    Returns:
        density: Atmospheric density (kg/m³)
    """
    if model == 'exponential':
        return exponential_density(altitude_km)
    else:
        return standard_atmosphere(altitude_km)['density']


def speed_of_sound(altitude_km):
    """
    Calculate speed of sound at given altitude.
    
    Args:
        altitude_km: Altitude (km)
    
    Returns:
        speed: Speed of sound (m/s)
    """
    atm = standard_atmosphere(altitude_km)
    T = atm['temperature']
    
    # a = sqrt(gamma * R * T)
    a = math.sqrt(1.4 * R_GAS * T)
    
    return a


def mach_number(velocity_ms, altitude_km):
    """
    Calculate Mach number.
    
    Args:
        velocity_ms: Velocity magnitude (m/s)
        altitude_km: Altitude (km)
    
    Returns:
        mach: Mach number
    """
    a = speed_of_sound(altitude_km)
    return velocity_ms / a