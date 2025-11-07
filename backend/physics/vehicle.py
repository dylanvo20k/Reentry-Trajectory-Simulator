"""
Reentry vehicle models and configurations.
Includes Apollo, Space Shuttle, Soyuz, and custom capsule models.
"""

import math


def create_vehicle(vehicle_type='apollo', **kwargs):
    """
    Create a vehicle configuration.
    
    Args:
        vehicle_type: 'apollo', 'shuttle', 'soyuz', 'dragon', 'varda', or 'custom'
        **kwargs: Override default parameters
    
    Returns:
        dict: Vehicle properties
    """
    vehicles = {
        'apollo': apollo_capsule(),
        'shuttle': space_shuttle(),
        'soyuz': soyuz_capsule(),
        'dragon': dragon_capsule(),
        'varda': varda_capsule(),
        'custom': custom_vehicle(**kwargs)
    }
    
    vehicle = vehicles.get(vehicle_type, apollo_capsule())
    
    # Apply overrides
    vehicle.update(kwargs)
    
    # Calculate derived properties
    vehicle['ballistic_coefficient'] = vehicle['mass'] / (vehicle['drag_coefficient'] * vehicle['reference_area'])
    
    return vehicle


def apollo_capsule():
    """
    Apollo Command Module configuration.
    Based on historical Apollo mission data.
    """
    return {
        'name': 'Apollo Command Module',
        'mass': 5560,  # kg (without crew)
        'reference_area': 12.02,  # m² (heat shield area)
        'drag_coefficient': 1.3,  # Typical for blunt body
        'lift_coefficient': 0.3,  # Slight lift from offset CG
        'nose_radius': 4.7,  # m (heat shield radius)
        'ballistic_coefficient': 0,  # Calculated later
    }


def space_shuttle():
    """
    Space Shuttle Orbiter configuration.
    """
    return {
        'name': 'Space Shuttle Orbiter',
        'mass': 104000,  # kg (empty orbiter)
        'reference_area': 249.9,  # m² (wing planform area)
        'drag_coefficient': 1.5,  # High drag for reentry
        'lift_coefficient': 0.8,  # Significant lift capability
        'nose_radius': 0.3,  # m (nose cap radius)
        'ballistic_coefficient': 0,
    }


def soyuz_capsule():
    """
    Soyuz descent module configuration.
    """
    return {
        'name': 'Soyuz Descent Module',
        'mass': 2900,  # kg
        'reference_area': 3.5,  # m² (heat shield area)
        'drag_coefficient': 1.35,  # Blunt body
        'lift_coefficient': 0.25,  # Slight lift
        'nose_radius': 2.2,  # m
        'ballistic_coefficient': 0,
    }


def dragon_capsule():
    """
    SpaceX Dragon 2 configuration.
    """
    return {
        'name': 'SpaceX Dragon 2',
        'mass': 12520,  # kg (with cargo)
        'reference_area': 10.0,  # m² (approximate)
        'drag_coefficient': 1.4,
        'lift_coefficient': 0.2,
        'nose_radius': 3.7,  # m
        'ballistic_coefficient': 0,
    }


def varda_capsule():
    """
    Varda Space capsule configuration (actual specifications).
    Small reentry capsule for in-space pharmaceutical manufacturing.
    
    Real specs:
    - Diameter: 90 cm (3 feet)
    - Height: 74 cm
    - Mass: < 90 kg (< 200 lbs)
    - Reentry speed: Up to Mach 25 (~7,600 m/s)
    - Heat shield: C-PICA (Conformal Phenolic Impregnated Carbon Ablator)
    - Max reentry temp: >7,000°F (3,870°C)
    """
    # Actual measurements
    diameter_m = 0.90  # 90 cm
    radius_m = diameter_m / 2.0  # 0.45 m
    reference_area = 3.14159 * (radius_m ** 2)  # π × r² = 0.636 m²
    
    return {
        'name': 'Varda Reentry Capsule (W-Series)',
        'mass': 90,  # kg (conservative estimate, < 90 kg actual)
        'reference_area': reference_area,  # 0.636 m² (calculated from 90cm diameter)
        'drag_coefficient': 1.4,  # Typical blunt body capsule
        'lift_coefficient': 0.0,  # Ballistic entry (no lift)
        'nose_radius': radius_m,  # 0.45 m (heat shield radius)
        'ballistic_coefficient': 0,  # Calculated: ~95 kg/m²
    }


def custom_vehicle(mass=5000, reference_area=10.0, drag_coefficient=1.3,
                   lift_coefficient=0.2, nose_radius=3.0):
    """
    Create a custom vehicle with specified parameters.
    """
    return {
        'name': 'Custom Vehicle',
        'mass': mass,
        'reference_area': reference_area,
        'drag_coefficient': drag_coefficient,
        'lift_coefficient': lift_coefficient,
        'nose_radius': nose_radius,
        'ballistic_coefficient': 0,
    }


def get_vehicle_list():
    """
    Get list of available predefined vehicles.
    """
    return [
        {
            'id': 'apollo',
            'name': 'Apollo Command Module',
            'description': 'NASA Apollo lunar return capsule (1960s-70s)',
            'mass': 5560,
            'typical_entry_velocity': 11000,
        },
        {
            'id': 'shuttle',
            'name': 'Space Shuttle Orbiter',
            'description': 'NASA Space Shuttle (1981-2011)',
            'mass': 104000,
            'typical_entry_velocity': 7800,
        },
        {
            'id': 'soyuz',
            'name': 'Soyuz Descent Module',
            'description': 'Russian Soyuz crew capsule',
            'mass': 2900,
            'typical_entry_velocity': 7600,
        },
        {
            'id': 'dragon',
            'name': 'SpaceX Dragon 2',
            'description': 'SpaceX crew and cargo capsule',
            'mass': 12520,
            'typical_entry_velocity': 7800,
        },
        {
            'id': 'varda',
            'name': 'Varda Reentry Capsule',
            'description': 'Small capsule for in-space manufacturing (estimated)',
            'mass': 90,
            'typical_entry_velocity': 7800,
        },
    ]


def validate_vehicle_params(params):
    """
    Validate vehicle parameters are physically reasonable.
    
    Args:
        params: Vehicle parameters dict
    
    Returns:
        tuple: (is_valid, error_message)
    """
    errors = []
    
    if params.get('mass', 0) <= 0:
        errors.append('Mass must be positive')
    
    if params.get('reference_area', 0) <= 0:
        errors.append('Reference area must be positive')
    
    if params.get('drag_coefficient', 0) <= 0:
        errors.append('Drag coefficient must be positive')
    
    if params.get('lift_coefficient', -1) < 0:
        errors.append('Lift coefficient cannot be negative')
    
    if params.get('nose_radius', 0) <= 0:
        errors.append('Nose radius must be positive')
    
    # Reasonable ranges
    if params.get('mass', 0) > 500000:
        errors.append('Mass unreasonably large (>500,000 kg)')
    
    if params.get('drag_coefficient', 0) > 5:
        errors.append('Drag coefficient unreasonably high (>5)')
    
    if params.get('lift_coefficient', 0) > 2:
        errors.append('Lift coefficient unreasonably high (>2)')
    
    if len(errors) > 0:
        return False, '; '.join(errors)
    
    return True, 'Valid'