# Reentry Trajectory Simulator

Simulates a vehicle's atmospheric reentry from a given altitude, speed, and flight path angle down to 10 km, and reports altitude, velocity, stagnation-point heating rate, and g-load over time. A FastAPI backend (`backend/`) runs the physics. A static web page (`frontend/`) plots the results with Plotly.js, including a 3D view of the path colored by heating rate.

![Altitude, velocity, heating rate, and g-load vs time for the Apollo 11 Return and Varda Capsule Entry presets](docs/images/apollo-varda-profiles.png)

*The Apollo 11 Return and Varda Capsule Entry presets, computed with the backend's `/simulate` handler. [Limitations](#limitations) explains the Apollo loft, the jumps at each 86 km crossing, and Apollo's heating at the start.*

## Running

Backend, with the packages pinned in `backend/requirements.txt` (they install on Python 3.9 to 3.12):

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py    # API on port 8000, bound to 0.0.0.0
```

Frontend, in a second terminal:

```bash
cd frontend
python -m http.server 3000
```

Open http://localhost:3000, pick a preset, click **Load Preset**, then **Simulate Reentry**. The page calls the API at `http://localhost:8000` (set in `frontend/js/api.js`) and loads Plotly.js from a CDN.

## Tests

```bash
cd backend
pip install pytest    # not in requirements.txt
python -m pytest
```

`tests/test_physics.py` checks the atmosphere, gravity, heating, preset vehicles, and trajectory integration. It also runs as a script: `python tests/test_physics.py`.

## API

| Method | Path | Returns |
|---|---|---|
| GET | `/` | API name, version, and endpoint list |
| GET | `/health` | `{"status": "healthy", "service": "reentry-simulator"}` |
| GET | `/vehicles` | The five preset vehicles |
| GET | `/presets` | The six preset scenarios |
| POST | `/simulate` | Time series of altitude, velocity, heating rate, g-load, flight path angle, and position, plus peak, total, and end-of-run metrics |
| POST | `/validate` | Input checks without running a simulation |

The interactive docs at http://localhost:8000/docs list the request fields and their allowed ranges.

```bash
curl -s -X POST http://localhost:8000/simulate \
  -H 'Content-Type: application/json' \
  -d '{"initial_conditions": {"altitude": 120, "velocity": 7800, "flight_path_angle": -2.0},
       "vehicle": {"vehicle_type": "varda"}}'
```

## Physics (`backend/physics/`)

- **Motion** (`dynamics.py`): a point mass over a non-rotating spherical Earth (radius 6371 km) under inverse-square gravity, drag from the ballistic coefficient m/(C_D·A), and, when C_L > 0, lift perpendicular to the velocity and pointing up.
- **Atmosphere** (`atmosphere.py`): the seven US Standard Atmosphere 1976 temperature layers below 86 km. Above that, an exponential profile from sea-level density with a 7.5 km scale height.
- **Integration** (`integrator.py`): `scipy.integrate.solve_ivp` with RK45 (rtol 1e-6, atol 1e-8, max step 10 s). A terminal event stops the run at 10 km (`MIN_ALTITUDE`); otherwise it ends at `max_time`.
- **Heating** (`heating.py`): convective stagnation-point heating 1.7415e-4 · √(ρ/R_n) · V³ W/m² (`chapman_heating`), plus a radiative term that depends only on speed: 0 below 10 km/s, rising linearly to 20 W/cm² at 11 km/s and above. Total heat load is the heating rate integrated over time, in J/cm². The file's Sutton-Graves and Detra-Kemp-Riddell functions are unused.
- **G-load**: drag and lift acceleration divided by g0 = 9.80665 m/s².

## Vehicles and presets

| `vehicle_type` | Name | Mass (kg) | Area (m²) | C_D | C_L | Nose radius (m) | m/(C_D·A) (kg/m²) |
|---|---|---|---|---|---|---|---|
| `apollo` | Apollo Command Module | 5560 | 12.02 | 1.3 | 0.3 | 4.7 | 356 |
| `shuttle` | Space Shuttle Orbiter | 104000 | 249.9 | 1.5 | 0.8 | 0.3 | 277 |
| `soyuz` | Soyuz Descent Module | 2900 | 3.5 | 1.35 | 0.25 | 2.2 | 614 |
| `dragon` | SpaceX Dragon 2 | 12520 | 10.0 | 1.4 | 0.2 | 3.7 | 894 |
| `varda` | Varda Reentry Capsule (W-Series) | 90 | 0.636 | 1.4 | 0.0 | 0.45 | 101 |
| `custom` | Custom Vehicle | 5000 | 10.0 | 1.3 | 0.2 | 3.0 | 385 |

`custom` starts from the defaults shown. Any `vehicle_type` accepts `mass`, `reference_area`, `drag_coefficient`, `lift_coefficient`, and `nose_radius` overrides.

`GET /presets` returns six scenarios: Apollo 11 Return, Space Shuttle Entry, Soyuz Return, Dragon ISS Return, Varda Capsule Entry, and Steep Entry (Apollo at −15°). Every run starts with the velocity pointing due east at the given flight path angle.

## Limitations

- The vehicle never banks, so its lift always points up. That is why Apollo climbs back to 119 km in the figure.
- The two atmosphere models don't meet at 86 km: density jumps 2.25x going up through it, so heating and g-load jump at every crossing.
- The radiative term ignores density, so Apollo's heating starts near 23 W/cm² at 122 km, where there is almost no air.
- There is no parachute or landing phase. The `landing_*` metrics are the values at the end of the run.
- `compute_gload` returns 0 for any value above 50 g.

## License

MIT. See [LICENSE](LICENSE).
