"""
Configuration and settings for the Sonar Radar Emulator.
Adjust these values to customize the radar behavior.
"""

# ============================================================================
# RADAR DISPLAY SETTINGS
# ============================================================================

# Default radar range in nautical miles (visible scope)
RADAR_RANGE_NM = 100

# Radial sweep rotation speed in degrees per second
SWEEP_SPEED_DEG_PER_SEC = 60

# Width and height of the radar window in pixels
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 1000

# ============================================================================
# API & DATA SETTINGS
# ============================================================================

# How often to fetch new aircraft data from FlightRadar24 (milliseconds)
# Smaller interval = more frequent updates = smoother animation
# Note: OpenSky free tier has rate limits (~4-10 req/sec depending on authentication)
UPDATE_INTERVAL_MS = 3000  # Fetch every 3 seconds to respect rate limits

# Maximum altitude to display on radar (feet)
# Filters out aircraft above this altitude
MAX_ALTITUDE_FILTER = 45000

# Minimum altitude to display (feet)
# Filters out aircraft below this altitude
MIN_ALTITUDE_FILTER = 0

# ============================================================================
# FLIGHTRADAR24 API SETTINGS
# ============================================================================

# FlightRadar24 API base URL
FR24_API_BASE = "https://api.flightradar24.com/common/v1"

# Timeout for API requests (seconds)
API_TIMEOUT_SEC = 10

# ============================================================================
# DISPLAY STYLING
# ============================================================================

# Background color (RGB)
BACKGROUND_COLOR = (0, 0, 0)  # Black

# Radar sweep line color (RGB)
SWEEP_LINE_COLOR = (0, 255, 0)  # Neon green

# Sweep line width in pixels
SWEEP_LINE_WIDTH = 2

# Aircraft square size in pixels
AIRCRAFT_SIZE = 8

# Default aircraft color (RGB) - can vary by altitude
AIRCRAFT_COLOR_LOW = (0, 255, 255)  # Cyan for low altitude
AIRCRAFT_COLOR_MID = (0, 255, 0)    # Green for medium
AIRCRAFT_COLOR_HIGH = (255, 0, 0)   # Red for high altitude

# Altitude thresholds for color transitions (feet)
ALTITUDE_MID_THRESHOLD = 15000
ALTITUDE_HIGH_THRESHOLD = 30000

# Tooltip background color (RGB)
TOOLTIP_BG_COLOR = (30, 30, 30)  # Dark gray
TOOLTIP_TEXT_COLOR = (0, 255, 0)  # Green text
TOOLTIP_BORDER_COLOR = (0, 255, 0)  # Green border

# ============================================================================
# LOCATION SETTINGS
# ============================================================================

# Use IP-based geolocation (automatic) or manual location
USE_IP_GEOLOCATION = False

# Manual location (lat, lon) - only used if USE_IP_GEOLOCATION is False
# YQG Windsor International Airport, Ontario, Canada
MANUAL_LOCATION = (42.2736, -82.9545)

# ============================================================================
# PERFORMANCE SETTINGS
# ============================================================================

# Update display refresh rate (Hz)
DISPLAY_FPS = 60

# Maximum number of aircraft to render
# Limiting this improves performance on slower systems
MAX_AIRCRAFT_DISPLAY = 500
