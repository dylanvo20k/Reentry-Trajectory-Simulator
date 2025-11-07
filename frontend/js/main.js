// Main Application Logic
// Handles UI interactions, form submission, and result display

// State
let currentPresets = [];
let simulationRunning = false;

// DOM Elements
const elements = {
    presetSelect: document.getElementById('preset-select'),
    loadPresetBtn: document.getElementById('load-preset-btn'),
    vehicleSelect: document.getElementById('vehicle-select'),
    altitude: document.getElementById('altitude'),
    velocity: document.getElementById('velocity'),
    flightPathAngle: document.getElementById('flight-path-angle'),
    latitude: document.getElementById('latitude'),
    longitude: document.getElementById('longitude'),
    customVehicleParams: document.getElementById('custom-vehicle-params'),
    mass: document.getElementById('mass'),
    refArea: document.getElementById('ref-area'),
    dragCoeff: document.getElementById('drag-coeff'),
    liftCoeff: document.getElementById('lift-coeff'),
    noseRadius: document.getElementById('nose-radius'),
    simulateBtn: document.getElementById('simulate-btn'),
    resetBtn: document.getElementById('reset-btn'),
    statusMessage: document.getElementById('status-message'),
    loading: document.getElementById('loading'),
    metricsSummary: document.getElementById('metrics-summary'),
    visualizations: document.getElementById('visualizations')
};

// Initialize
async function init() {
    await loadPresets();
    setupEventListeners();
    checkBackendConnection();
}

// Load presets from API
async function loadPresets() {
    try {
        const response = await reentryAPI.getPresets();
        currentPresets = response.presets;
        
        // Populate dropdown
        elements.presetSelect.innerHTML = '<option value="">-- Select a preset --</option>';
        currentPresets.forEach((preset, idx) => {
            const option = document.createElement('option');
            option.value = idx;
            option.textContent = preset.name;
            elements.presetSelect.appendChild(option);
        });
    } catch (error) {
        showStatus('Failed to load presets: ' + error.message, 'error');
    }
}

// Setup event listeners
function setupEventListeners() {
    elements.loadPresetBtn.addEventListener('click', loadPreset);
    elements.vehicleSelect.addEventListener('change', toggleCustomVehicleParams);
    elements.simulateBtn.addEventListener('click', runSimulation);
    elements.resetBtn.addEventListener('click', resetForm);
}

// Check backend connection
async function checkBackendConnection() {
    try {
        await reentryAPI.healthCheck();
        showStatus(' Connected to simulation backend', 'success');
        setTimeout(() => {
            elements.statusMessage.style.display = 'none';
        }, 3000);
    } catch (error) {
        showStatus(' Cannot connect to backend. Make sure the API is running on ' + API_URL, 'error');
    }
}

// Load preset scenario
function loadPreset() {
    const selectedIdx = elements.presetSelect.value;
    if (selectedIdx === '') return;
    
    const preset = currentPresets[selectedIdx];
    
    // Load initial conditions
    elements.altitude.value = preset.initial_conditions.altitude;
    elements.velocity.value = preset.initial_conditions.velocity;
    elements.flightPathAngle.value = preset.initial_conditions.flight_path_angle;
    elements.latitude.value = preset.initial_conditions.latitude;
    elements.longitude.value = preset.initial_conditions.longitude;
    
    // Load vehicle
    elements.vehicleSelect.value = preset.vehicle.vehicle_type;
    toggleCustomVehicleParams();
    
    showStatus(`Loaded preset: ${preset.name}`, 'success');
}

// Toggle custom vehicle parameters
function toggleCustomVehicleParams() {
    const isCustom = elements.vehicleSelect.value === 'custom';
    elements.customVehicleParams.style.display = isCustom ? 'block' : 'none';
}

// Get form data
function getFormData() {
    return {
        altitude: elements.altitude.value,
        velocity: elements.velocity.value,
        flightPathAngle: elements.flightPathAngle.value,
        latitude: elements.latitude.value,
        longitude: elements.longitude.value,
        vehicleType: elements.vehicleSelect.value,
        mass: elements.mass.value,
        referenceArea: elements.refArea.value,
        dragCoefficient: elements.dragCoeff.value,
        liftCoefficient: elements.liftCoeff.value,
        noseRadius: elements.noseRadius.value
    };
}

// Run simulation
async function runSimulation() {
    if (simulationRunning) return;
    
    simulationRunning = true;
    elements.simulateBtn.disabled = true;
    elements.simulateBtn.textContent = 'Simulating...';
    
    // Hide previous results
    elements.metricsSummary.style.display = 'none';
    elements.visualizations.style.display = 'none';
    elements.loading.style.display = 'block';
    
    try {
        // Build request
        const formData = getFormData();
        const request = buildSimulationRequest(formData);
        
        // Run simulation
        const response = await reentryAPI.simulate(request);
        
        if (response.success) {
            displayResults(response);
            showStatus('Simulation completed successfully!', 'success');
        } else {
            throw new Error(response.message);
        }
        
    } catch (error) {
        showStatus('Simulation failed: ' + error.message, 'error');
        console.error('Simulation error:', error);
    } finally {
        simulationRunning = false;
        elements.simulateBtn.disabled = false;
        elements.simulateBtn.textContent =  'Simulate Reentry';
        elements.loading.style.display = 'none';
    }
}

// Display results
function displayResults(data) {
    // Show results sections
    elements.metricsSummary.style.display = 'block';
    elements.visualizations.style.display = 'block';
    
    // Update metrics
    const metrics = data.metrics;
    
    document.getElementById('metric-flight-time').textContent = 
        `${(metrics.flight_time / 60).toFixed(1)} min`;
    
    document.getElementById('metric-landing-vel').textContent = 
        `${(metrics.landing_velocity).toFixed(1)} m/s`;
    
    document.getElementById('metric-max-heating').textContent = 
        `${metrics.max_heating_rate.toFixed(1)} W/cm²`;
    
    document.getElementById('metric-max-gload').textContent = 
        `${metrics.max_g_load.toFixed(2)}g`;
    
    document.getElementById('metric-landing-loc').textContent = 
        `${metrics.landing_latitude.toFixed(2)}°, ${metrics.landing_longitude.toFixed(2)}°`;
    
    document.getElementById('metric-total-heat').textContent = 
        `${(metrics.total_heat_load / 1000).toFixed(1)} kJ/cm²`;
    
    // Create visualizations
    createAllVisualizations(data);
    
    // Scroll to results
    elements.metricsSummary.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Show status message
function showStatus(message, type) {
    elements.statusMessage.textContent = message;
    elements.statusMessage.className = `status-message ${type}`;
    elements.statusMessage.style.display = 'block';
    
    if (type === 'success') {
        setTimeout(() => {
            elements.statusMessage.style.display = 'none';
        }, 5000);
    }
}

// Reset form
function resetForm() {
    elements.altitude.value = '120';
    elements.velocity.value = '7800';
    elements.flightPathAngle.value = '-1.5';
    elements.latitude.value = '28.5';
    elements.longitude.value = '-80.0';
    elements.vehicleSelect.value = 'apollo';
    elements.presetSelect.value = '';
    toggleCustomVehicleParams();
    
    elements.metricsSummary.style.display = 'none';
    elements.visualizations.style.display = 'none';
    elements.statusMessage.style.display = 'none';
    
    showStatus('Form reset to default values', 'success');
}

// Format numbers for display
function formatNumber(num, decimals = 2) {
    return num.toFixed(decimals);
}

function formatScientific(num) {
    return num.toExponential(2);
}

// Initialize app when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}