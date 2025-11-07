// Visualization Module
// Creates all Plotly.js visualizations for trajectory data

const EARTH_RADIUS_KM = 6371;

// Common plot layout configuration
const commonLayout = {
    paper_bgcolor: '#1a2238',
    plot_bgcolor: '#141b2d',
    font: {
        color: '#e8eaf6',
        family: 'Segoe UI, Tahoma, Geneva, Verdana, sans-serif'
    },
    xaxis: {
        gridcolor: '#2d3748',
        zerolinecolor: '#2d3748'
    },
    yaxis: {
        gridcolor: '#2d3748',
        zerolinecolor: '#2d3748'
    },
    hovermode: 'closest'
};

const plotConfig = {
    responsive: true,
    displayModeBar: true,
    modeBarButtonsToRemove: ['lasso2d', 'select2d'],
    displaylogo: false
};

function plot3DTrajectory(data) {
    // Extract trajectory data
    const trajectory = data.trajectory;
    const time = trajectory.map(p => p[0]);
    const altitude = trajectory.map(p => p[1]);
    const lat = trajectory.map(p => p[2]);
    const lon = trajectory.map(p => p[3]);

    // Color scale based on heating
    const heatingColors = data.heating_rate;

    // Create Earth sphere
    const theta = [];
    const phi = [];
    for (let i = 0; i <= 50; i++) {
        for (let j = 0; j <= 50; j++) {
            theta.push((i / 50) * 2 * Math.PI);
            phi.push((j / 50) * Math.PI);
        }
    }

    const earthX = theta.map((t, i) => EARTH_RADIUS_KM * Math.sin(phi[i]) * Math.cos(t));
    const earthY = theta.map((t, i) => EARTH_RADIUS_KM * Math.sin(phi[i]) * Math.sin(t));
    const earthZ = phi.map(p => EARTH_RADIUS_KM * Math.cos(p));

    // Convert lat/lon/alt to Cartesian
    const trajX = lat.map((la, i) => {
        const r = EARTH_RADIUS_KM + altitude[i];
        const latRad = la * Math.PI / 180;
        const lonRad = lon[i] * Math.PI / 180;
        return r * Math.cos(latRad) * Math.cos(lonRad);
    });

    const trajY = lat.map((la, i) => {
        const r = EARTH_RADIUS_KM + altitude[i];
        const latRad = la * Math.PI / 180;
        const lonRad = lon[i] * Math.PI / 180;
        return r * Math.cos(latRad) * Math.sin(lonRad);
    });

    const trajZ = lat.map((la, i) => {
        const r = EARTH_RADIUS_KM + altitude[i];
        const latRad = la * Math.PI / 180;
        return r * Math.sin(latRad);
    });

    // Earth surface
    const earthTrace = {
        type: 'scatter3d',
        mode: 'markers',
        x: earthX,
        y: earthY,
        z: earthZ,
        marker: {
            size: 2,
            color: '#1e3a8a',
            opacity: 0.3
        },
        hoverinfo: 'skip',
        showlegend: false
    };

    // Trajectory
    const trajectoryTrace = {
        type: 'scatter3d',
        mode: 'lines+markers',
        x: trajX,
        y: trajY,
        z: trajZ,
        line: {
            width: 6,
            color: heatingColors,
            colorscale: 'Hot',
            showscale: true,
            colorbar: {
                title: 'Heating<br>(W/cm²)',
                thickness: 15,
                len: 0.7
            }
        },
        marker: {
            size: 3,
            color: heatingColors,
            colorscale: 'Hot'
        },
        name: 'Trajectory',
        hovertemplate: 'Alt: %{text} km<br>Time: %{customdata}s<extra></extra>',
        text: altitude.map(a => a.toFixed(1)),
        customdata: time.map(t => t.toFixed(1))
    };

    // Start and end markers
    const startMarker = {
        type: 'scatter3d',
        mode: 'markers',
        x: [trajX[0]],
        y: [trajY[0]],
        z: [trajZ[0]],
        marker: {
            size: 10,
            color: '#2ecc71',
            symbol: 'diamond'
        },
        name: 'Entry',
        hovertemplate: 'Entry Point<extra></extra>'
    };

    const endMarker = {
        type: 'scatter3d',
        mode: 'markers',
        x: [trajX[trajX.length - 1]],
        y: [trajY[trajY.length - 1]],
        z: [trajZ[trajZ.length - 1]],
        marker: {
            size: 10,
            color: '#ff6b35',
            symbol: 'x'
        },
        name: 'Landing',
        hovertemplate: 'Landing Point<extra></extra>'
    };

    const layout = {
        ...commonLayout,
        scene: {
            xaxis: { title: 'X (km)', gridcolor: '#2d3748', backgroundcolor: '#141b2d' },
            yaxis: { title: 'Y (km)', gridcolor: '#2d3748', backgroundcolor: '#141b2d' },
            zaxis: { title: 'Z (km)', gridcolor: '#2d3748', backgroundcolor: '#141b2d' },
            aspectmode: 'data',
            camera: {
                eye: { x: 1.5, y: 1.5, z: 1.2 }
            }
        },
        showlegend: true,
        legend: {
            x: 0.02,
            y: 0.98
        },
        margin: { l: 0, r: 0, t: 0, b: 0 }
    };

    Plotly.newPlot('plot-3d-trajectory', [earthTrace, trajectoryTrace, startMarker, endMarker], layout, plotConfig);
}

function plotAltitude(data) {
    const trace = {
        x: data.time,
        y: data.altitude,
        type: 'scatter',
        mode: 'lines',
        line: {
            color: '#4a9eff',
            width: 3
        },
        fill: 'tozeroy',
        fillcolor: 'rgba(74, 158, 255, 0.2)',
        name: 'Altitude'
    };

    const layout = {
        ...commonLayout,
        title: 'Altitude vs Time',
        xaxis: { ...commonLayout.xaxis, title: 'Time (s)' },
        yaxis: { ...commonLayout.yaxis, title: 'Altitude (km)' }
    };

    Plotly.newPlot('plot-altitude', [trace], layout, plotConfig);
}

function plotVelocity(data) {
    const velocityKms = data.velocity.map(v => v / 1000);

    const trace = {
        x: data.time,
        y: velocityKms,
        type: 'scatter',
        mode: 'lines',
        line: {
            color: '#ff6b35',
            width: 3
        },
        name: 'Velocity'
    };

    const layout = {
        ...commonLayout,
        title: 'Velocity vs Time',
        xaxis: { ...commonLayout.xaxis, title: 'Time (s)' },
        yaxis: { ...commonLayout.yaxis, title: 'Velocity (km/s)' }
    };

    Plotly.newPlot('plot-velocity', [trace], layout, plotConfig);
}

function plotHeating(data) {
    const trace = {
        x: data.time,
        y: data.heating_rate,
        type: 'scatter',
        mode: 'lines',
        line: {
            color: '#e74c3c',
            width: 3
        },
        fill: 'tozeroy',
        fillcolor: 'rgba(231, 76, 60, 0.2)',
        name: 'Heating Rate'
    };

    const maxHeating = Math.max(...data.heating_rate);
    const maxIdx = data.heating_rate.indexOf(maxHeating);

    const maxMarker = {
        x: [data.time[maxIdx]],
        y: [maxHeating],
        type: 'scatter',
        mode: 'markers',
        marker: {
            size: 12,
            color: '#f39c12',
            symbol: 'star'
        },
        name: 'Max Heating',
        hovertemplate: 'Max: %{y:.1f} W/cm²<br>Time: %{x:.1f}s<extra></extra>'
    };

    const layout = {
        ...commonLayout,
        title: 'Aerodynamic Heating',
        xaxis: { ...commonLayout.xaxis, title: 'Time (s)' },
        yaxis: { ...commonLayout.yaxis, title: 'Heating Rate (W/cm²)' }
    };

    Plotly.newPlot('plot-heating', [trace, maxMarker], layout, plotConfig);
}

function plotGLoad(data) {
    const trace = {
        x: data.time,
        y: data.g_load,
        type: 'scatter',
        mode: 'lines',
        line: {
            color: '#9b59b6',
            width: 3
        },
        fill: 'tozeroy',
        fillcolor: 'rgba(155, 89, 182, 0.2)',
        name: 'G-Load'
    };

    const maxG = Math.max(...data.g_load);
    const maxIdx = data.g_load.indexOf(maxG);

    const maxMarker = {
        x: [data.time[maxIdx]],
        y: [maxG],
        type: 'scatter',
        mode: 'markers',
        marker: {
            size: 12,
            color: '#e67e22',
            symbol: 'star'
        },
        name: 'Max G-Load',
        hovertemplate: 'Max: %{y:.1f}g<br>Time: %{x:.1f}s<extra></extra>'
    };

    const layout = {
        ...commonLayout,
        title: 'G-Load Profile',
        xaxis: { ...commonLayout.xaxis, title: 'Time (s)' },
        yaxis: { ...commonLayout.yaxis, title: 'G-Load (g)' }
    };

    Plotly.newPlot('plot-gload', [trace, maxMarker], layout, plotConfig);
}

function createAllVisualizations(data) {
    plot3DTrajectory(data);
    plotAltitude(data);
    plotVelocity(data);
    plotHeating(data);
    plotGLoad(data);
}