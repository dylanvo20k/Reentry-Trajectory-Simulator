// API Communication Module
// Handles all backend communication for reentry simulation

const API_URL = 'http://localhost:8000';

class ReentryAPI {
    constructor(baseURL = API_URL) {
        this.baseURL = baseURL;
    }

    async fetchJSON(endpoint, options = {}) {
        try {
            const response = await fetch(`${this.baseURL}${endpoint}`, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || `HTTP error! status: ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    async simulate(simulationParams) {
        return this.fetchJSON('/simulate', {
            method: 'POST',
            body: JSON.stringify(simulationParams)
        });
    }

    async getVehicles() {
        return this.fetchJSON('/vehicles');
    }

    async getPresets() {
        return this.fetchJSON('/presets');
    }

    async validate(simulationParams) {
        return this.fetchJSON('/validate', {
            method: 'POST',
            body: JSON.stringify(simulationParams)
        });
    }

    async healthCheck() {
        return this.fetchJSON('/health');
    }
}

// Create global API instance
const reentryAPI = new ReentryAPI();

// Helper function to build simulation request
function buildSimulationRequest(formData) {
    const request = {
        initial_conditions: {
            altitude: parseFloat(formData.altitude),
            velocity: parseFloat(formData.velocity),
            flight_path_angle: parseFloat(formData.flightPathAngle),
            latitude: parseFloat(formData.latitude),
            longitude: parseFloat(formData.longitude)
        },
        vehicle: {
            vehicle_type: formData.vehicleType
        },
        max_time: 3600,
        output_interval: 1.0
    };

    // Add custom vehicle parameters if applicable
    if (formData.vehicleType === 'custom') {
        request.vehicle.mass = parseFloat(formData.mass);
        request.vehicle.reference_area = parseFloat(formData.referenceArea);
        request.vehicle.drag_coefficient = parseFloat(formData.dragCoefficient);
        request.vehicle.lift_coefficient = parseFloat(formData.liftCoefficient);
        request.vehicle.nose_radius = parseFloat(formData.noseRadius);
    }

    return request;
}