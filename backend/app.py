"""
Reentry Trajectory Simulator - FastAPI Backend
Main application with API endpoints for trajectory simulation.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
import numpy as np
import math

# Import physics modules
from physics.constants import R_EARTH, KM_TO_M, DEG_TO_RAD
from physics.dynamics import cartesian_from_spherical
from physics.integrator import integrate_trajectory, compute_trajectory_metrics
from physics.vehicle import create_vehicle, get_vehicle_list, validate_vehicle_params

app = FastAPI(
    title="Reentry Trajectory Simulator API",
    description="Simulate atmospheric reentry trajectories with physics-based models",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Request/Response Models ---

class InitialConditions(BaseModel):
    altitude: float = Field(..., ge=50, le=500, description="Initial altitude (km)")
    velocity: float = Field(..., ge=1000, le=15000, description="Initial velocity (m/s)")
    flight_path_angle: float = Field(..., ge=-90, le=0, description="Flight path angle (degrees, negative = descending)")
    latitude: float = Field(default=0, ge=-90, le=90, description="Initial latitude (degrees)")
    longitude: float = Field(default=0, ge=-180, le=180, description="Initial longitude (degrees)")


class VehicleParams(BaseModel):
    vehicle_type: str = Field(default="apollo", description="Predefined vehicle type or 'custom'")
    mass: Optional[float] = Field(None, gt=0, description="Vehicle mass (kg)")
    reference_area: Optional[float] = Field(None, gt=0, description="Reference area (m²)")
    drag_coefficient: Optional[float] = Field(None, gt=0, description="Drag coefficient")
    lift_coefficient: Optional[float] = Field(None, ge=0, description="Lift coefficient")
    nose_radius: Optional[float] = Field(None, gt=0, description="Nose radius (m)")


class SimulationRequest(BaseModel):
    initial_conditions: InitialConditions
    vehicle: VehicleParams
    max_time: float = Field(default=3600, ge=60, le=7200, description="Maximum simulation time (s)")
    output_interval: float = Field(default=1.0, ge=0.1, le=10.0, description="Output time interval (s)")


class TrajectoryPoint(BaseModel):
    time: float
    altitude: float
    velocity: float
    latitude: float
    longitude: float


class SimulationResponse(BaseModel):
    success: bool
    message: str
    trajectory: Optional[List[List[float]]] = None
    time: Optional[List[float]] = None
    altitude: Optional[List[float]] = None
    velocity: Optional[List[float]] = None
    heating_rate: Optional[List[float]] = None
    g_load: Optional[List[float]] = None
    flight_path_angle: Optional[List[float]] = None
    metrics: Optional[dict] = None


# --- API Endpoints ---

@app.get("/")
def root():
    """Root endpoint with API information."""
    return {
        "name": "Reentry Trajectory Simulator API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "simulate": "POST /simulate - Run trajectory simulation",
            "vehicles": "GET /vehicles - List available vehicles",
            "presets": "GET /presets - Get preset scenarios",
            "health": "GET /health - Health check"
        }
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "reentry-simulator"}


@app.get("/vehicles")
def list_vehicles():
    """Get list of available predefined vehicles."""
    return {
        "vehicles": get_vehicle_list()
    }


@app.get("/presets")
def get_presets():
    """Get predefined reentry scenarios."""
    presets = [
        {
            "name": "Apollo 11 Return",
            "description": "Apollo 11 lunar return trajectory (1969)",
            "initial_conditions": {
                "altitude": 122.0,
                "velocity": 11000.0,
                "flight_path_angle": -6.5,
                "latitude": 0.0,
                "longitude": 165.0
            },
            "vehicle": {
                "vehicle_type": "apollo"
            }
        },
        {
            "name": "Space Shuttle Entry",
            "description": "Typical Space Shuttle reentry from ISS orbit",
            "initial_conditions": {
                "altitude": 120.0,
                "velocity": 7800.0,
                "flight_path_angle": -1.5,
                "latitude": 28.5,
                "longitude": -80.0
            },
            "vehicle": {
                "vehicle_type": "shuttle"
            }
        },
        {
            "name": "Soyuz Return",
            "description": "Soyuz ISS return trajectory",
            "initial_conditions": {
                "altitude": 115.0,
                "velocity": 7600.0,
                "flight_path_angle": -1.35,
                "latitude": 51.6,
                "longitude": 60.0
            },
            "vehicle": {
                "vehicle_type": "soyuz"
            }
        },
        {
            "name": "Dragon ISS Return",
            "description": "SpaceX Dragon return from ISS",
            "initial_conditions": {
                "altitude": 120.0,
                "velocity": 7800.0,
                "flight_path_angle": -1.2,
                "latitude": 28.5,
                "longitude": -80.0
            },
            "vehicle": {
                "vehicle_type": "dragon"
            }
        },
        {
            "name": "Varda Capsule Entry",
            "description": "Varda small capsule reentry (estimated)",
            "initial_conditions": {
                "altitude": 120.0,
                "velocity": 7800.0,
                "flight_path_angle": -2.0,
                "latitude": 35.0,
                "longitude": -117.0
            },
            "vehicle": {
                "vehicle_type": "varda"
            }
        },
        {
            "name": "Steep Entry",
            "description": "Steep ballistic entry (high g-load)",
            "initial_conditions": {
                "altitude": 120.0,
                "velocity": 7800.0,
                "flight_path_angle": -15.0,
                "latitude": 0.0,
                "longitude": 0.0
            },
            "vehicle": {
                "vehicle_type": "apollo"
            }
        }
    ]
    
    return {"presets": presets}


@app.post("/simulate", response_model=SimulationResponse)
def simulate_reentry(request: SimulationRequest):
    """
    Simulate atmospheric reentry trajectory.
    
    Returns complete trajectory with heating, g-loads, and landing location.
    """
    try:
        # Create vehicle
        vehicle_params = request.vehicle.dict(exclude_none=True)
        vehicle = create_vehicle(**vehicle_params)
        
        # Validate vehicle
        is_valid, error_msg = validate_vehicle_params(vehicle)
        if not is_valid:
            raise HTTPException(status_code=400, detail=f"Invalid vehicle parameters: {error_msg}")
        
        # Initial conditions
        ic = request.initial_conditions
        
        # Validate flight path angle
        if ic.flight_path_angle > 0:
            raise HTTPException(status_code=400, detail="Flight path angle must be negative (descending)")
        
        # Convert to Cartesian coordinates
        x, y, z = cartesian_from_spherical(
            ic.altitude,
            ic.latitude,
            ic.longitude
        )
        
        # Calculate initial velocity components
        # Velocity is in the direction of flight path angle
        gamma_rad = ic.flight_path_angle * DEG_TO_RAD
        lat_rad = ic.latitude * DEG_TO_RAD
        lon_rad = ic.longitude * DEG_TO_RAD
        
        # Local horizontal velocity (tangent to sphere)
        v_horizontal = ic.velocity * math.cos(gamma_rad)
        # Radial velocity (toward/away from Earth center)
        v_radial = ic.velocity * math.sin(gamma_rad)
        
        # Velocity components in Cartesian frame
        # Assume velocity is eastward in local horizontal
        r = (R_EARTH + ic.altitude) * KM_TO_M
        
        vx = -v_horizontal * math.sin(lon_rad) + v_radial * math.cos(lat_rad) * math.cos(lon_rad)
        vy = v_horizontal * math.cos(lon_rad) + v_radial * math.cos(lat_rad) * math.sin(lon_rad)
        vz = v_radial * math.sin(lat_rad)
        
        initial_state = np.array([x, y, z, vx, vy, vz])
        
        # Integrate trajectory
        result = integrate_trajectory(
            initial_state,
            vehicle,
            max_time=request.max_time,
            dt_output=request.output_interval
        )
        
        if not result['success']:
            raise HTTPException(status_code=500, detail=result['message'])
        
        # Compute metrics
        metrics = compute_trajectory_metrics(result, vehicle)
        
        # Extract trajectory for 3D visualization
        from physics.dynamics import latlon_from_cartesian
        
        trajectory_3d = []
        latitude_list = []
        longitude_list = []
        
        for i, state in enumerate(result['state']):
            x, y, z = state[0:3]
            lat, lon = latlon_from_cartesian(x, y, z)
            
            trajectory_3d.append([
                result['time'][i],
                result['altitude'][i],
                lat,
                lon
            ])
            latitude_list.append(lat)
            longitude_list.append(lon)
        
        # Prepare response
        response = SimulationResponse(
            success=True,
            message="Simulation completed successfully",
            trajectory=trajectory_3d,
            time=result['time'].tolist(),
            altitude=result['altitude'].tolist(),
            velocity=result['velocity'].tolist(),
            heating_rate=metrics['heating_rate'],
            g_load=metrics['g_load'],
            flight_path_angle=metrics['flight_path_angle'],
            metrics={
                'flight_time': float(metrics['flight_time']),
                'landing_velocity': float(metrics['landing_velocity']),
                'landing_velocity_note': 'Velocity at parachute deployment altitude (not final touchdown)',
                'landing_latitude': float(metrics['landing_latitude']),
                'landing_longitude': float(metrics['landing_longitude']),
                'max_heating_rate': float(metrics['max_heating_rate']),
                'max_heating_time': float(metrics['max_heating_time']),
                'max_heating_altitude': float(metrics['max_heating_altitude']),
                'max_g_load': float(metrics['max_g_load']),
                'max_g_load_time': float(metrics['max_g_load_time']),
                'max_g_load_altitude': float(metrics['max_g_load_altitude']),
                'total_heat_load': float(metrics['total_heat_load']),
                'vehicle_name': vehicle['name']
            }
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        print("="*80)
        print("FULL ERROR TRACEBACK:")
        traceback.print_exc()
        print("="*80)
        raise HTTPException(status_code=500, detail=f"Simulation error: {str(e)}")


@app.post("/validate")
def validate_inputs(request: SimulationRequest):
    """
    Validate simulation inputs without running simulation.
    """
    try:
        vehicle_params = request.vehicle.dict(exclude_none=True)
        vehicle = create_vehicle(**vehicle_params)
        
        is_valid, error_msg = validate_vehicle_params(vehicle)
        
        if not is_valid:
            return {
                "valid": False,
                "errors": [error_msg]
            }
        
        errors = []
        
        ic = request.initial_conditions
        
        if ic.flight_path_angle > 0:
            errors.append("Flight path angle must be negative (descending)")
        
        if ic.altitude < 50:
            errors.append("Initial altitude too low (< 50 km)")
        
        if ic.velocity < 1000:
            errors.append("Initial velocity too low (< 1000 m/s)")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "vehicle": vehicle
        }
        
    except Exception as e:
        return {
            "valid": False,
            "errors": [str(e)]
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)