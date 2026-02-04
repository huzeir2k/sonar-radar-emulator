"""
Main application entry point for the Sonar Radar Emulator.
Sets up the PyQt6 window, manages API data fetching, and coordinates display updates.
"""

import sys
import os
import logging

# Add parent directory to path so we can import src and config packages
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Tuple, Optional
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QLabel,
    QSpinBox,
    QComboBox,
)
from PySide6.QtCore import QTimer, Qt, Signal, QObject
from PySide6.QtGui import QFont

from src.radar_display import RadarDisplay
from src.flightradar_api import FlightRadar24API
from src.styles import apply_stylesheet
from config.settings import (
    UPDATE_INTERVAL_MS,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    MAX_ALTITUDE_FILTER,
    MIN_ALTITUDE_FILTER,
    RADAR_RANGE_NM,
    USE_IP_GEOLOCATION,
    MANUAL_LOCATION,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ============================================================================
# AIRPORT DEFINITIONS
# ============================================================================
AIRPORTS = {
    "YQG - Windsor": (42.2736, -82.9545),
    "YYZ - Toronto": (43.6777, -79.6248),
    "YUL - Montreal": (45.4655, -73.7486),
    "YVR - Vancouver": (49.1947, -123.1840),
    "YEG - Edmonton": (53.3096, -113.5800),
    "YYJ - Victoria": (48.6467, -123.4266),
    "YWG - Winnipeg": (49.9102, -97.2371),
    "YOW - Ottawa": (45.3225, -75.6692),
    "YHZ - Halifax": (44.8844, -63.5087),
    "YLW - Kelowna": (49.9556, -119.2848),
}


class LocationDetector(QObject):
    """
    Detects user's current location using IP-based geolocation.
    """

    location_found = Signal(float, float)  # Emits (latitude, longitude)
    location_error = Signal(str)  # Emits error message

    def detect_location(self) -> Tuple[float, float]:
        """
        Detect current location using IP-based geolocation.
        Uses the ipapi.co free service (no API key required).
        
        Returns:
            Tuple of (latitude, longitude)
        """
        try:
            import requests
            
            response = requests.get(
                "https://ipapi.co/json/",
                timeout=5
            )
            response.raise_for_status()
            
            data = response.json()
            latitude = float(data.get("latitude", 0))
            longitude = float(data.get("longitude", 0))
            
            city = data.get("city", "Unknown")
            country = data.get("country_name", "Unknown")
            logger.info(f"Detected location: {city}, {country} ({latitude}, {longitude})")
            
            self.location_found.emit(latitude, longitude)
            return latitude, longitude
            
        except Exception as e:
            logger.error(f"Failed to detect location: {e}")
            self.location_error.emit(str(e))
            # Fallback to San Francisco if detection fails
            return 37.7749, -122.4194


class RadarApplication(QMainWindow):
    """
    Main application window for the Sonar Radar Emulator.
    Manages the radar display and coordinates data fetching from FlightRadar24.
    """

    def __init__(self):
        """Initialize the application window and components."""
        super().__init__()

        # Application state
        self.api = FlightRadar24API()
        self.center_location = (0, 0)
        self.radar_range_nm = RADAR_RANGE_NM

        # Set window properties
        self.setWindowTitle("Sonar Radar Emulator - OpenSky Network")
        self.setGeometry(100, 100, WINDOW_WIDTH, WINDOW_HEIGHT)
        self.setMinimumSize(800, 600)  # Minimum size for responsive design

        # Create main widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)  # No margins
        main_layout.setSpacing(0)
        self.central_widget.setLayout(main_layout)

        # ====================================================================
        # TOP CONTROL PANEL
        # ====================================================================
        control_panel = QWidget()
        control_panel.setObjectName("control_panel")
        control_layout = QHBoxLayout()
        control_layout.setContentsMargins(12, 10, 12, 10)
        control_layout.setSpacing(12)
        control_panel.setLayout(control_layout)
        
        # Airport selector dropdown
        airport_label = QLabel("📍 Airport:")
        airport_label.setMinimumWidth(60)
        control_layout.addWidget(airport_label)
        
        self.airport_combo = QComboBox()
        self.airport_combo.addItems(AIRPORTS.keys())
        self.airport_combo.setCurrentText("YQG - Windsor")  # Default
        self.airport_combo.currentTextChanged.connect(self._on_airport_changed)
        self.airport_combo.setMinimumWidth(140)
        self.airport_combo.setMaximumWidth(200)
        control_layout.addWidget(self.airport_combo)
        
        # Location status label
        self.location_label = QLabel("Detecting location...")
        self.location_label.setObjectName("location_label")
        self.location_label.setMinimumWidth(200)
        control_layout.addWidget(self.location_label)
        
        # Radar range control
        range_label = QLabel("📡 Range (nm):")
        range_label.setMinimumWidth(90)
        control_layout.addWidget(range_label)
        
        self.range_spinbox = QSpinBox()
        self.range_spinbox.setMinimum(20)
        self.range_spinbox.setMaximum(300)
        self.range_spinbox.setValue(RADAR_RANGE_NM)
        self.range_spinbox.valueChanged.connect(self._on_range_changed)
        self.range_spinbox.setMinimumWidth(60)
        self.range_spinbox.setMaximumWidth(80)
        control_layout.addWidget(self.range_spinbox)
        
        # Aircraft count label
        self.aircraft_count_label = QLabel("Aircraft: 0")
        self.aircraft_count_label.setObjectName("aircraft_count_label")
        self.aircraft_count_label.setMinimumWidth(100)
        control_layout.addWidget(self.aircraft_count_label)
        
        # Status message label
        self.status_label = QLabel("")
        self.status_label.setObjectName("status_label")
        control_layout.addWidget(self.status_label)
        
        control_layout.addStretch()
        main_layout.addWidget(control_panel)

        # ====================================================================
        # RADAR DISPLAY
        # ====================================================================
        self.radar_display = RadarDisplay()
        self.radar_display.setObjectName("radar_widget")
        main_layout.addWidget(self.radar_display)

        # ====================================================================
        # DATA FETCHING TIMER
        # ====================================================================
        self.fetch_timer = QTimer()
        self.fetch_timer.timeout.connect(self._fetch_aircraft_data)
        self.fetch_timer.start(UPDATE_INTERVAL_MS)  # Fetch every N milliseconds

        # ====================================================================
        # INITIALIZATION
        # ====================================================================
        logger.info("Sonar Radar Emulator starting up...")
        self._detect_location()

    def _detect_location(self):
        """
        Detect user's current location or use manual location from config.
        """
        if not USE_IP_GEOLOCATION:
            # Use manual location from config
            latitude, longitude = MANUAL_LOCATION
            self._on_location_detected(latitude, longitude)
        else:
            # Auto-detect via IP geolocation
            detector = LocationDetector()
            detector.location_found.connect(self._on_location_detected)
            detector.location_error.connect(self._on_location_error)
            
            # Run detection in background
            latitude, longitude = detector.detect_location()

    def _on_location_detected(self, latitude: float, longitude: float):
        """
        Called when location is successfully detected.
        """
        self.center_location = (latitude, longitude)
        self.radar_display.set_center_location(latitude, longitude)
        self.location_label.setText(
            f"Location: {latitude:.2f}, {longitude:.2f}"
        )
        logger.info(f"Radar centered at: {latitude}, {longitude}")

    def _on_location_error(self, error_message: str):
        """
        Called if location detection fails.
        Falls back to a default location.
        """
        logger.warning(f"Location detection failed: {error_message}")
        # Use San Francisco as fallback
        default_lat, default_lon = 37.7749, -122.4194
        self.location_label.setText(
            f"Location (fallback): {default_lat:.2f}, {default_lon:.2f}"
        )
        self._on_location_detected(default_lat, default_lon)

    def _fetch_aircraft_data(self):
        """
        Periodically fetch aircraft data from OpenSky Network and update the display.
        This method is called by the fetch_timer.
        """
        if self.center_location == (0, 0):
            # Location not detected yet
            return

        try:
            # Fetch aircraft near current location
            aircraft_data = self.api.get_aircraft_near_location(
                self.center_location[0],
                self.center_location[1],
                self.radar_range_nm,
            )

            # Filter by altitude
            filtered_aircraft = [
                a for a in aircraft_data
                if a and MIN_ALTITUDE_FILTER <= a.get("altitude", 0) <= MAX_ALTITUDE_FILTER
            ]

            # Only update display if we have data (don't blank out with empty list)
            if filtered_aircraft:
                self.radar_display.update_aircraft_data(filtered_aircraft)
                self.aircraft_count_label.setText(
                    f"Aircraft: {len(filtered_aircraft)}"
                )
                self.status_label.setText("")  # Clear any error messages
                logger.debug(f"Updated {len(filtered_aircraft)} aircraft on radar")

        except Exception as e:
            error_str = str(e)
            logger.error(f"Error fetching aircraft data: {e}")
            
            # Show user-friendly error messages
            if "429" in error_str:
                self.status_label.setText("⚠ API limit reached. Try again later.")
                self.status_label.setStyleSheet("color: orange;")
            elif "Connection" in error_str or "timeout" in error_str:
                self.status_label.setText("⚠ Connection error. Check your internet.")
                self.status_label.setStyleSheet("color: orange;")
            else:
                self.status_label.setText(f"⚠ Error: {error_str[:50]}")
                self.status_label.setStyleSheet("color: orange;")

    def _on_airport_changed(self, airport_name: str):
        """
        Called when the user selects a different airport from the dropdown.
        """
        if airport_name in AIRPORTS:
            latitude, longitude = AIRPORTS[airport_name]
            self.center_location = (latitude, longitude)
            self.radar_display.set_center_location(latitude, longitude)
            self.location_label.setText(f"{airport_name} | {latitude:.4f}, {longitude:.4f}")
            logger.info(f"Airport changed to {airport_name}: ({latitude}, {longitude})")
            
            # Clear cached data to force fresh API query for new location
            self.api.cached_real_aircraft = []
            self.api.empty_response_count = 0
            
            # Trigger an immediate update
            self._fetch_aircraft_data()

    def _on_range_changed(self, new_range: int):
        """
        Called when the user changes the radar range spinbox.
        """
        self.radar_range_nm = new_range
        self.radar_display.radar_range_nm = new_range
        logger.info(f"Radar range changed to {new_range} nm")
        # Trigger an immediate update with new range
        self._fetch_aircraft_data()

    def closeEvent(self, event):
        """
        Handle application close event.
        Clean up timers and resources.
        """
        self.fetch_timer.stop()
        self.radar_display.timer.stop()
        logger.info("Sonar Radar Emulator shutting down...")
        event.accept()


def main():
    """
    Application entry point.
    """
    app = QApplication(sys.argv)
    apply_stylesheet(app)
    window = RadarApplication()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
