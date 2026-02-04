# Sonar Radar Emulator

A real-time flight radar emulator that displays live aircraft positions near your location on a radar-style display. Uses FlightRadar24's API to fetch aircraft data and renders them as squares on a black screen with an animated radial sweep line.

## What It Does

- **Live Aircraft Tracking**: Fetches real-time aircraft positions from FlightRadar24 API centered on your current location
- **Radar Display**: Black screen with rotating sweep line scanning for aircraft (like sonar/radar in movies)
- **Visual Representation**: Aircraft displayed as colored squares, positioned relative to your location
- **Interactive Tooltips**: Hover over any plane to see flight details (callsign, altitude, speed, aircraft type, heading)
- **Configurable Range**: Adjust radar scope radius (default: 100 nautical miles)
- **Customizable Updates**: Adjust sweep speed and API polling frequency

## Requirements

- Python 3.11+
- PyQt6 6.8.0
- Internet connection (for FlightRadar24 API access)
- Geolocation capability (GPS/IP-based location detection)

## Installation & Setup

### 1. Clone/Navigate to Project
```bash
cd sonar-radar-emulator
```

### 2. Create Virtual Environment (Recommended)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

## Running the Application

```bash
python src/main.py
```

The application will:
1. Detect your current location (using IP geolocation)
2. Launch the radar display window
3. Begin fetching aircraft data and displaying them on the radar
4. Show an animated sweep line rotating across the screen

## How to Use

- **View Aircraft**: Watch the radar sweep for aircraft symbols (colored squares)
- **Hover Over Planes**: Position your mouse over any square to see:
  - Flight Callsign
  - Altitude (feet)
  - Ground Speed (knots)
  - Aircraft Type
  - Heading (degrees)
  - Distance from your location
- **Adjust Range**: Use settings panel to change radar range (50-300 nm)
- **Close App**: Close the window to exit

## Configuration

Edit `config/settings.py` to customize:
- **RADAR_RANGE_NM**: Default radar range in nautical miles (default: 100)
- **SWEEP_SPEED**: Radial sweep rotation speed in degrees/second (default: 60)
- **UPDATE_INTERVAL_MS**: API polling interval in milliseconds (default: 2000)
- **MAX_ALTITUDE_FILTER**: Maximum altitude to display, in feet (default: 45000)

## Project Structure

```
sonar-radar-emulator/
├── src/
│   ├── main.py              # Application entry point
│   ├── radar_display.py     # PyQt6 radar widget & rendering
│   ├── flightradar_api.py   # FlightRadar24 API integration
│   └── __init__.py
├── config/
│   ├── settings.py          # Configuration constants
│   └── __init__.py
├── tests/                    # Unit tests
├── requirements.txt          # Python dependencies
└── README.md                 # This file
```

## Architecture

- **main.py**: Creates PyQt6 window and manages application lifecycle
- **radar_display.py**: PyQt6 QWidget that renders the radar (black background, sweep line, aircraft squares)
- **flightradar_api.py**: Handles FlightRadar24 API calls, authentication, data parsing
- **settings.py**: Centralized configuration for all tunable parameters

## Known Limitations

- FlightRadar24 free tier has rate limits (~30 calls/min) and data retention of 30 days
- IP-based geolocation is approximate; accuracy varies by ISP
- Animation smoothness depends on system performance (CPU-based rendering)
- Some aircraft may not be displayed if they're not transmitting ADS-B signals

## Future Enhancements

- 3D altitude visualization
- Historical flight tracking
- Custom location selection
- Export radar screenshots
- Multiple radar overlays (weather, terrain)
- FlightRadar24 authentication for premium data

## License

MIT License - Feel free to use and modify for educational/personal projects.
