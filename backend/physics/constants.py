"""
Physical constants for reentry simulation.
All values in SI units unless otherwise specified.
"""

import math

# Earth properties
R_EARTH = 6371.0  # Earth radius (km)
G0 = 9.80665  # Standard gravity at sea level (m/s²)
MU_EARTH = 3.986004418e14  # Earth gravitational parameter (m³/s²)
OMEGA_EARTH = 7.2921159e-5  # Earth rotation rate (rad/s)

# Atmospheric properties
R_GAS = 287.05  # Specific gas constant for air (J/kg·K)
GAMMA = 1.4  # Ratio of specific heats for air

# US Standard Atmosphere 1976 - Sea level
RHO_0 = 1.225  # Sea level density (kg/m³)
T_0 = 288.15  # Sea level temperature (K)
P_0 = 101325.0  # Sea level pressure (Pa)

# Atmospheric layers (altitude in km, temperature gradient in K/km)
ATMOSPHERIC_LAYERS = [
    {"h_base": 0.0, "T_base": 288.15, "lapse_rate": -6.5, "h_top": 11.0},
    {"h_base": 11.0, "T_base": 216.65, "lapse_rate": 0.0, "h_top": 20.0},
    {"h_base": 20.0, "T_base": 216.65, "lapse_rate": 1.0, "h_top": 32.0},
    {"h_base": 32.0, "T_base": 228.65, "lapse_rate": 2.8, "h_top": 47.0},
    {"h_base": 47.0, "T_base": 270.65, "lapse_rate": 0.0, "h_top": 51.0},
    {"h_base": 51.0, "T_base": 270.65, "lapse_rate": -2.8, "h_top": 71.0},
    {"h_base": 71.0, "T_base": 214.65, "lapse_rate": -2.0, "h_top": 84.852},
]

# Unit conversions
KM_TO_M = 1000.0
M_TO_KM = 0.001
DEG_TO_RAD = math.pi / 180.0
RAD_TO_DEG = 180.0 / math.pi

# Heating constants
CHAPMAN_CONST = 1.7415e-4  # Chapman heating constant (kg^0.5/m)
SUTTON_GRAVES_CONST = 1.83e-4  # Sutton-Graves heating constant

# Numerical integration
DEFAULT_MAX_STEP = 1.0  # Maximum integration step (seconds)
MIN_ALTITUDE = 10.0  # Stop at 10km (parachute deployment altitude)  
MAX_TIME = 3600.0  # Maximum simulation time (seconds)