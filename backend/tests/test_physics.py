"""
Physics validation tests for reentry simulation.
Tests atmospheric models, heating, and trajectory integration.
"""

import os
import sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from physics.constants import MIN_ALTITUDE
from physics.atmosphere import standard_atmosphere, exponential_density, get_density
from physics.heating import chapman_heating, total_heating
from physics.dynamics import gravitational_acceleration, drag_acceleration
from physics.vehicle import create_vehicle
from physics.integrator import integrate_trajectory
from physics.dynamics import cartesian_from_spherical
import numpy as np
import math

def test_atmosphere():
    """Test atmospheric models against known values."""
    print("\n=== Testing Atmospheric Models ===")
    
    # Test sea level
    atm_0 = standard_atmosphere(0)
    print(f"Sea level density: {atm_0['density']:.3f} kg/m³ (expected ~1.225)")
    print(f"Sea level temp: {atm_0['temperature']:.2f} K (expected 288.15)")
    assert abs(atm_0['density'] - 1.225) < 0.01, "Sea level density incorrect"
    
    # Test at 50 km
    atm_50 = standard_atmosphere(50)
    print(f"50 km density: {atm_50['density']:.6f} kg/m³ (expected ~0.001)")
    assert abs(atm_50['density'] - 0.001) < 1e-4, "50 km density incorrect"
    
    # Test at 100 km (edge of space)
    atm_100 = standard_atmosphere(100)
    print(f"100 km density: {atm_100['density']:.9f} kg/m³ (expected ~5e-7)")
    
    # Test exponential model
    exp_50 = exponential_density(50)
    print(f"50 km exponential: {exp_50:.6f} kg/m³")
    
    print("Atmospheric model tests passed")


def test_gravity():
    """Test gravitational acceleration."""
    print("\n=== Testing Gravity ===")
    
    # Sea level
    g_0 = gravitational_acceleration(0)
    print(f"Sea level g: {g_0:.3f} m/s² (expected ~9.81)")
    assert abs(g_0 - 9.81) < 0.1, "Sea level gravity incorrect"
    
    # ISS altitude (~400 km)
    g_400 = gravitational_acceleration(400)
    print(f"400 km g: {g_400:.3f} m/s² (expected ~8.7)")
    assert abs(g_400 - 8.7) < 0.3, "High altitude gravity incorrect"
    
    print("Gravity tests passed")


def test_heating():
    """Test heating calculations."""
    print("\n=== Testing Aerodynamic Heating ===")
    
    # Typical reentry conditions at peak heating
    velocity = 7000  # m/s
    altitude = 65    # km
    density = get_density(altitude)
    nose_radius = 3.0  # m
    
    heating = total_heating(velocity, density, nose_radius, method='chapman')
    print(f"Heating at peak: {heating['total']:.1f} W/cm²")
    print(f"  Convective: {heating['convective']:.1f} W/cm²")
    print(f"  Radiative: {heating['radiative']:.1f} W/cm²")
    
    # Expect tens of W/cm² at these conditions
    assert 10 < heating['total'] < 200, "Heating value unreasonable"
    
    print("Heating tests passed")


def test_vehicle_models():
    """Test vehicle configurations."""
    print("\n=== Testing Vehicle Models ===")
    
    vehicles = ['apollo', 'shuttle', 'soyuz', 'dragon', 'varda']
    
    for v_type in vehicles:
        vehicle = create_vehicle(v_type)
        print(f"\n{vehicle['name']}:")
        print(f"  Mass: {vehicle['mass']} kg")
        print(f"  Drag coefficient: {vehicle['drag_coefficient']}")
        print(f"  Ballistic coefficient: {vehicle['ballistic_coefficient']:.1f} kg/m²")
        
        # Validate ballistic coefficient calculation
        expected_bc = vehicle['mass'] / (vehicle['drag_coefficient'] * vehicle['reference_area'])
        assert abs(vehicle['ballistic_coefficient'] - expected_bc) < 1, "BC calculation error"
    
    print("\n Vehicle model tests passed")


def test_simple_trajectory():
    """Test a simple trajectory integration."""
    print("\n=== Testing Trajectory Integration ===")
    
    # Apollo-like reentry
    vehicle = create_vehicle('apollo')
    
    # Initial conditions
    altitude = 120  # km
    latitude = 0
    longitude = 0
    velocity = 7800  # m/s
    gamma = -1.5  # degrees
    
    # Convert to Cartesian
    x, y, z = cartesian_from_spherical(altitude, latitude, longitude)
    
    # Velocity components (simplified - eastward velocity)
    gamma_rad = math.radians(gamma)
    v_horizontal = velocity * math.cos(gamma_rad)
    v_radial = velocity * math.sin(gamma_rad)
    
    r = (6371 + altitude) * 1000  # m
    vx = 0
    vy = v_horizontal
    vz = v_radial
    
    initial_state = np.array([x, y, z, vx, vy, vz])
    
    print(f"Initial altitude: {altitude} km")
    print(f"Initial velocity: {velocity} m/s")
    print(f"Flight path angle: {gamma}°")
    
    # Integrate
    result = integrate_trajectory(
        initial_state,
        vehicle,
        max_time=1800,  # 30 minutes
        dt_output=10.0   # 10 second intervals
    )
    
    assert result['success'], f"Integration failed: {result['message']}"
    print(f"Trajectory integration successful")
    print(f"Flight time: {result['time'][-1]:.1f} seconds ({result['time'][-1]/60:.1f} minutes)")
    print(f"Final altitude: {result['altitude'][-1]:.3f} km")
    print(f"Final velocity: {result['velocity'][-1]:.1f} m/s")
    print(f"Data points: {len(result['time'])}")

    # Sanity checks (integration stops at MIN_ALTITUDE; output is every 10 s)
    assert result['time'][-1] > 0, "No time elapsed"
    assert result['altitude'][-1] < MIN_ALTITUDE + 1, "Did not descend to MIN_ALTITUDE"
    assert len(result['time']) > 10, "Too few data points"


def test_extreme_conditions():
    """Test edge cases."""
    print("\n=== Testing Extreme Conditions ===")
    
    # Very steep entry
    print("Testing steep entry (-20°)...")
    vehicle = create_vehicle('apollo')
    altitude = 120
    x, y, z = cartesian_from_spherical(altitude, 0, 0)
    
    gamma_rad = math.radians(-20)
    velocity = 7800
    v_h = velocity * math.cos(gamma_rad)
    v_r = velocity * math.sin(gamma_rad)
    
    initial_state = np.array([x, y, z, 0, v_h, v_r])
    
    result = integrate_trajectory(initial_state, vehicle, max_time=1200, dt_output=5.0)
    
    if result['success']:
        print(f"Steep entry: {result['time'][-1]/60:.1f} min, final velocity: {result['velocity'][-1]:.1f} m/s")
    
    # Shallow entry
    print("Testing shallow entry (-0.5°)...")
    gamma_rad = math.radians(-0.5)
    v_h = velocity * math.cos(gamma_rad)
    v_r = velocity * math.sin(gamma_rad)
    initial_state = np.array([x, y, z, 0, v_h, v_r])
    
    result = integrate_trajectory(initial_state, vehicle, max_time=3000, dt_output=10.0)
    
    if result['success']:
        print(f"Shallow entry: {result['time'][-1]/60:.1f} min, final velocity: {result['velocity'][-1]:.1f} m/s")


def run_all_tests():
    """Run all validation tests."""
    print("="*60)
    print("REENTRY PHYSICS VALIDATION TEST SUITE")
    print("="*60)
    
    try:
        test_atmosphere()
        test_gravity()
        test_heating()
        test_vehicle_models()
        test_simple_trajectory()
        test_extreme_conditions()
        
        print("\n" + "="*60)
        print("ALL TESTS PASSED")
        print("="*60)
        return True
        
    except AssertionError as e:
        print(f"\nTEST FAILED: {e}")
        return False
    except Exception as e:
        print(f"\n ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)