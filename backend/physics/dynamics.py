"""
Equations of motion for reentry trajectory simulation.
Includes gravity, drag, lift, and coordinate transformations.
"""

import math
import numpy as np
from .constants import G0, R_EARTH, KM_TO_M, M_TO_KM, MU_EARTH
from .atmosphere import get_density


def gravitational_acceleration(altitude_km):
    """
    Calculate gravitational acceleration at given altitude.
    
    Args:
        altitude_km: Altitude above sea level (km)
    
    Returns:
        g: Gravitational acceleration (m/s²)
    """
    r = (R_EARTH + altitude_km) * KM_TO_M  # Distance from Earth center (m)
    
    # g = mu / r²
    g = MU_EARTH / (r ** 2)
    
    return g


def drag_acceleration(velocity_ms, altitude_km, ballistic_coefficient):
    """
    Calculate drag acceleration.
    
    Args:
        velocity_ms: Velocity magnitude (m/s)
        altitude_km: Altitude (km)
        ballistic_coefficient: m/(Cd*A) in kg/m²
    
    Returns:
        a_drag: Drag acceleration magnitude (m/s²)
    """
    # Get atmospheric density
    rho = get_density(altitude_km, model='standard')
    
    # Drag acceleration: a_D = (1/2) * rho * V² / BC
    # rho in kg/m³, V in m/s, BC in kg/m²
    # Result in m/s²
    
    a_drag = 0.5 * rho * (velocity_ms ** 2) / ballistic_coefficient
    
    return a_drag  # This is already in m/s²!


def lift_acceleration(velocity_ms, altitude_km, lift_coefficient, reference_area, mass, bank_angle=0):
    """
    Calculate lift acceleration.
    
    Args:
        velocity_ms: Velocity magnitude (m/s)
        altitude_km: Altitude (km)
        lift_coefficient: CL (dimensionless)
        reference_area: Reference area (m²)
        mass: Vehicle mass (kg)
        bank_angle: Bank angle (radians), default 0
    
    Returns:
        a_lift: Lift acceleration magnitude (m/s²)
    """
    # Get atmospheric density
    rho = get_density(altitude_km, model='standard')
    
    # Lift acceleration: a_L = (1/2) * rho * V² * CL * A / m
    a_lift = 0.5 * rho * (velocity_ms ** 2) * lift_coefficient * reference_area / mass
    
    return a_lift


def compute_derivatives(t, state, vehicle):
    """
    Compute state derivatives for numerical integration.
    State vector: [x, y, z, vx, vy, vz]
    
    Args:
        t: Time (s)
        state: State vector [x, y, z, vx, vy, vz] (m, m/s)
        vehicle: Vehicle properties dict
    
    Returns:
        derivatives: [dx/dt, dy/dt, dz/dt, dvx/dt, dvy/dt, dvz/dt]
    """
    # Unpack state
    x, y, z, vx, vy, vz = state
    
    # Calculate altitude
    r = math.sqrt(x**2 + y**2 + z**2)  # Distance from Earth center
    altitude_m = r - R_EARTH * KM_TO_M
    altitude_km = altitude_m * M_TO_KM
    
    # Altitude bounds check
    if altitude_km < -0.1:  # Below ground
        return np.zeros(6)
    
    # Velocity magnitude
    v_squared = vx**2 + vy**2 + vz**2
    
    # Safety check for numerical stability
    if v_squared < 0.01:  # Very slow or numerical error
        return np.zeros(6)
    
    v = math.sqrt(v_squared)
    
    if v < 1.0:  # Essentially stopped
        return np.zeros(6)
    
    # Velocity unit vector
    v_unit = np.array([vx, vy, vz]) / v
    
    # Position unit vector (radial direction)
    r_unit = np.array([x, y, z]) / r
    
    # --- Gravitational acceleration ---
    g_mag = MU_EARTH / (r ** 2)
    a_grav = -g_mag * r_unit  # Points toward Earth center
    
    # --- Drag acceleration ---
    BC = vehicle['ballistic_coefficient']
    a_drag_mag = drag_acceleration(v, altitude_km, BC)
    a_drag = -a_drag_mag * v_unit  # Opposes velocity
    
    # --- Lift acceleration (if applicable) ---
    if vehicle.get('lift_coefficient', 0) > 0:
        CL = vehicle['lift_coefficient']
        A = vehicle['reference_area']
        m = vehicle['mass']
        
        a_lift_mag = lift_acceleration(v, altitude_km, CL, A, m)
        
        # Lift direction: perpendicular to velocity, in plane of velocity and vertical
        # Simplified: lift acts perpendicular to velocity, upward
        # L_dir = normalize(v × (v × r_unit))
        
        v_cross_r = np.cross(v_unit, r_unit)
        if np.linalg.norm(v_cross_r) > 1e-10:
            lift_dir = np.cross(v_cross_r, v_unit)
            lift_dir = lift_dir / np.linalg.norm(lift_dir)
        else:
            lift_dir = r_unit  # Default to radial if parallel
        
        a_lift = a_lift_mag * lift_dir
    else:
        a_lift = np.zeros(3)
    
    # --- Total acceleration ---
    a_total = a_grav + a_drag + a_lift
    
    # Derivatives
    derivatives = np.array([
        vx, vy, vz,  # Position derivatives
        a_total[0], a_total[1], a_total[2]  # Velocity derivatives
    ])
    
    return derivatives


def compute_flight_path_angle(state):
    """
    Calculate flight path angle from state vector.
    
    Args:
        state: State vector [x, y, z, vx, vy, vz]
    
    Returns:
        gamma: Flight path angle (degrees), negative = descending
    """
    x, y, z, vx, vy, vz = state
    
    r = math.sqrt(x**2 + y**2 + z**2)
    v = math.sqrt(vx**2 + vy**2 + vz**2)
    
    if v < 0.1 or r < 1.0:  # Safety check
        return 0.0
    
    # Radial velocity (dot product of velocity and position unit vectors)
    v_r = (x*vx + y*vy + z*vz) / r
    
    # Calculate ratio for asin
    ratio = v_r / v
    
    # Clamp ratio to valid range [-1, 1] to prevent math domain errors
    # Due to numerical precision, ratio might be slightly outside [-1, 1]
    ratio = max(-1.0, min(1.0, ratio))
    
    # Flight path angle
    gamma_rad = math.asin(ratio)
    gamma_deg = math.degrees(gamma_rad)
    
    return gamma_deg


def compute_gload(state, vehicle):
    """
    Calculate G-load experienced by vehicle.
    
    Args:
        state: State vector [x, y, z, vx, vy, vz]
        vehicle: Vehicle properties dict
    
    Returns:
        g_load: G-load magnitude (dimensionless, 1g = 9.80665 m/s²)
    """
    x, y, z, vx, vy, vz = state
    
    r = math.sqrt(x**2 + y**2 + z**2)
    altitude_m = r - R_EARTH * KM_TO_M
    altitude_km = altitude_m * M_TO_KM
    
    if altitude_km < 0:
        return 0.0
    
    v = math.sqrt(vx**2 + vy**2 + vz**2)
    
    if v < 1.0:
        return 0.0
    
    # Drag acceleration
    BC = vehicle['ballistic_coefficient']
    
    if BC <= 0:
        return 0.0
    
    a_drag_mag = drag_acceleration(v, altitude_km, BC)
    
    # Lift acceleration
    if vehicle.get('lift_coefficient', 0) > 0:
        CL = vehicle['lift_coefficient']
        A = vehicle['reference_area']
        m = vehicle['mass']
        a_lift_mag = lift_acceleration(v, altitude_km, CL, A, m)
    else:
        a_lift_mag = 0.0
    
    # Total aerodynamic acceleration
    a_aero = math.sqrt(a_drag_mag**2 + a_lift_mag**2)
    
    # G-load = aerodynamic acceleration / standard gravity
    # G0 = 9.80665 m/s²
    g_load = a_aero / G0

    # Sanity check
    if g_load > 50 or g_load < 0:
        return 0.0
    
    return g_load


def latlon_from_cartesian(x, y, z):
    """
    Convert Cartesian coordinates to latitude/longitude.
    
    Args:
        x, y, z: Cartesian coordinates (m)
    
    Returns:
        lat, lon: Latitude and longitude (degrees)
    """
    r = math.sqrt(x**2 + y**2 + z**2)
    
    # Latitude
    lat = math.degrees(math.asin(z / r))
    
    # Longitude
    lon = math.degrees(math.atan2(y, x))
    
    return lat, lon


def cartesian_from_spherical(altitude_km, latitude_deg, longitude_deg):
    """
    Convert spherical coordinates to Cartesian.
    
    Args:
        altitude_km: Altitude (km)
        latitude_deg: Latitude (degrees)
        longitude_deg: Longitude (degrees)
    
    Returns:
        x, y, z: Cartesian coordinates (m)
    """
    r = (R_EARTH + altitude_km) * KM_TO_M  # meters
    
    lat_rad = math.radians(latitude_deg)
    lon_rad = math.radians(longitude_deg)
    
    x = r * math.cos(lat_rad) * math.cos(lon_rad)
    y = r * math.cos(lat_rad) * math.sin(lon_rad)
    z = r * math.sin(lat_rad)
    
    return x, y, z