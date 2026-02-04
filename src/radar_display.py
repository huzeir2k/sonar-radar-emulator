"""
Radar display widget using PyQt6.
Renders the black radar screen with animated sweep line and aircraft positions.
"""

import math
import logging
from typing import List, Dict, Tuple, Optional
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, QTimer, QPoint, QRect
from PySide6.QtGui import QPainter, QPen, QColor, QFont, QBrush

from config.settings import (
    BACKGROUND_COLOR,
    SWEEP_LINE_COLOR,
    SWEEP_LINE_WIDTH,
    AIRCRAFT_SIZE,
    AIRCRAFT_COLOR_LOW,
    AIRCRAFT_COLOR_MID,
    AIRCRAFT_COLOR_HIGH,
    ALTITUDE_MID_THRESHOLD,
    ALTITUDE_HIGH_THRESHOLD,
    TOOLTIP_BG_COLOR,
    TOOLTIP_TEXT_COLOR,
    TOOLTIP_BORDER_COLOR,
    DISPLAY_FPS,
    RADAR_RANGE_NM,
    SWEEP_SPEED_DEG_PER_SEC,
)

logger = logging.getLogger(__name__)


class RadarDisplay(QWidget):
    """
    PyQt6 widget that renders a sonar-style radar display with:
    - Black background
    - Rotating sweep line
    - Aircraft positions as colored squares
    - Interactive tooltips on hover
    """

    def __init__(self, parent=None):
        """Initialize the radar display widget."""
        super().__init__(parent)

        self.aircraft_data = []
        self.center_location = (0, 0)  # Will be set by main app
        
        # Radar parameters
        self.radar_range_nm = RADAR_RANGE_NM
        self.sweep_angle = 0.0  # Current sweep angle in degrees
        self.sweep_speed = SWEEP_SPEED_DEG_PER_SEC
        
        # Mouse hover tracking for tooltips
        self.hovered_aircraft = None
        self.mouse_pos = QPoint(0, 0)
        
        # Set up the widget
        self.setMouseTracking(True)  # Track mouse even when not clicking
        self.setStyleSheet(f"background-color: rgb({BACKGROUND_COLOR[0]}, {BACKGROUND_COLOR[1]}, {BACKGROUND_COLOR[2]})")
        
        # Animation timer to update sweep and redraw
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_sweep)
        self.timer.start(int(1000 / DISPLAY_FPS))  # FPS-based timer

    def paintEvent(self, event):
        """
        Called by Qt whenever the widget needs to be redrawn.
        Renders the radar background, sweep line, and aircraft.
        """
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw radar grid/circles
        self._draw_radar_grid(painter)
        
        # Draw rotating sweep line
        self._draw_sweep_line(painter)
        
        # Draw aircraft squares
        self._draw_aircraft(painter)
        
        # Draw tooltip if hovering over an aircraft
        if self.hovered_aircraft:
            self._draw_tooltip(painter)

    def _draw_radar_grid(self, painter: QPainter):
        """
        Draw the radar grid: concentric circles and crosshairs.
        """
        center_x = self.width() / 2
        center_y = self.height() / 2
        
        # Calculate pixels per nautical mile
        max_radius = min(center_x, center_y) - 20
        px_per_nm = max_radius / self.radar_range_nm

        # Draw concentric circles for distance reference
        grid_pen = QPen(QColor(50, 150, 50))  # Dark green
        grid_pen.setWidth(1)
        painter.setPen(grid_pen)

        # Draw circles at 20nm intervals
        for distance_nm in range(20, int(self.radar_range_nm) + 1, 20):
            radius = distance_nm * px_per_nm
            painter.drawEllipse(
                int(center_x - radius),
                int(center_y - radius),
                int(radius * 2),
                int(radius * 2),
            )

        # Draw crosshairs (compass directions)
        crosshair_pen = QPen(QColor(50, 100, 50))
        crosshair_pen.setWidth(1)
        painter.setPen(crosshair_pen)
        
        painter.drawLine(int(center_x), 10, int(center_x), self.height() - 10)
        painter.drawLine(10, int(center_y), self.width() - 10, int(center_y))

    def _draw_sweep_line(self, painter: QPainter):
        """
        Draw the rotating radial sweep line (the "radar beam").
        """
        center_x = self.width() / 2
        center_y = self.height() / 2
        max_radius = min(center_x, center_y) - 20

        # Sweep line color and width
        sweep_pen = QPen(QColor(*SWEEP_LINE_COLOR))
        sweep_pen.setWidth(SWEEP_LINE_WIDTH)
        painter.setPen(sweep_pen)

        # Convert angle to radians and calculate endpoint
        angle_rad = math.radians(self.sweep_angle)
        end_x = center_x + max_radius * math.sin(angle_rad)
        end_y = center_y - max_radius * math.cos(angle_rad)

        # Draw line from center to edge
        painter.drawLine(
            int(center_x),
            int(center_y),
            int(end_x),
            int(end_y),
        )

    def _draw_aircraft(self, painter: QPainter):
        """
        Draw all aircraft as colored squares on the radar.
        Each aircraft's position is relative to the center location.
        """
        from src.flightradar_api import FlightRadar24API
        
        center_x = self.width() / 2
        center_y = self.height() / 2
        max_radius = min(center_x, center_y) - 20
        px_per_nm = max_radius / self.radar_range_nm

        api = FlightRadar24API()

        for aircraft in self.aircraft_data:
            # Calculate distance and bearing from center location to aircraft
            distance_nm = api.calculate_distance(
                self.center_location[0],
                self.center_location[1],
                aircraft["latitude"],
                aircraft["longitude"],
            )
            
            bearing = api.calculate_bearing(
                self.center_location[0],
                self.center_location[1],
                aircraft["latitude"],
                aircraft["longitude"],
            )

            # Skip if outside radar range
            if distance_nm > self.radar_range_nm:
                continue

            # Convert to screen coordinates
            bearing_rad = math.radians(bearing)
            radius_px = distance_nm * px_per_nm
            
            aircraft_x = center_x + radius_px * math.sin(bearing_rad)
            aircraft_y = center_y - radius_px * math.cos(bearing_rad)

            # Determine aircraft color based on altitude
            altitude = aircraft["altitude"]
            if altitude < ALTITUDE_MID_THRESHOLD:
                color = QColor(*AIRCRAFT_COLOR_LOW)
            elif altitude < ALTITUDE_HIGH_THRESHOLD:
                color = QColor(*AIRCRAFT_COLOR_MID)
            else:
                color = QColor(*AIRCRAFT_COLOR_HIGH)

            # Draw aircraft as a square
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(color))
            
            size = AIRCRAFT_SIZE
            painter.drawRect(
                int(aircraft_x - size / 2),
                int(aircraft_y - size / 2),
                int(size),
                int(size),
            )

            # Store rectangle for hover detection
            aircraft["rect"] = QRect(
                int(aircraft_x - size / 2),
                int(aircraft_y - size / 2),
                int(size),
                int(size),
            )

    def _draw_tooltip(self, painter: QPainter):
        """
        Draw an information tooltip for the currently hovered aircraft.
        """
        if not self.hovered_aircraft:
            return

        aircraft = self.hovered_aircraft
        
        # Prepare tooltip text
        lines = [
            f"Callsign: {aircraft['callsign']}",
            f"Alt: {aircraft['altitude']:.0f} ft",
            f"Speed: {aircraft['speed']:.0f} kts",
            f"Type: {aircraft['aircraft_type']}",
            f"Heading: {aircraft['heading']:.0f}°",
        ]

        # Tooltip styling
        bg_color = QColor(*TOOLTIP_BG_COLOR)
        text_color = QColor(*TOOLTIP_TEXT_COLOR)
        border_color = QColor(*TOOLTIP_BORDER_COLOR)

        # Calculate tooltip size
        font = QFont()
        font.setPointSize(9)
        painter.setFont(font)
        
        line_height = 16
        tooltip_width = 180
        tooltip_height = line_height * len(lines) + 10

        # Position tooltip near mouse (offset so it doesn't cover the aircraft)
        tooltip_x = self.mouse_pos.x() + 15
        tooltip_y = self.mouse_pos.y() - tooltip_height

        # Clamp to window bounds
        tooltip_x = max(5, min(tooltip_x, self.width() - tooltip_width - 5))
        tooltip_y = max(5, min(tooltip_y, self.height() - tooltip_height - 5))

        # Draw tooltip background
        painter.setBrush(QBrush(bg_color))
        painter.setPen(QPen(border_color, 1))
        painter.drawRect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)

        # Draw tooltip text
        painter.setPen(text_color)
        y_offset = tooltip_y + 8
        for line in lines:
            painter.drawText(tooltip_x + 8, y_offset, line)
            y_offset += line_height

    def mouseMoveEvent(self, event):
        """
        Handle mouse movement to detect hover over aircraft.
        """
        self.mouse_pos = event.pos()
        
        # Check if mouse is over any aircraft
        self.hovered_aircraft = None
        for aircraft in self.aircraft_data:
            if "rect" in aircraft and aircraft["rect"].contains(event.pos()):
                self.hovered_aircraft = aircraft
                break

        self.update()  # Trigger repaint

    def update_aircraft_data(self, aircraft_list: List[Dict]):
        """
        Update the list of aircraft to display.
        Called by the main application when new data is fetched.
        """
        self.aircraft_data = aircraft_list
        self.update()  # Trigger repaint

    def set_center_location(self, latitude: float, longitude: float):
        """
        Set the center point (your location) for the radar.
        """
        self.center_location = (latitude, longitude)

    def _update_sweep(self):
        """
        Update the sweep line angle and trigger repaint.
        Called by the timer on each frame.
        """
        # Increment sweep angle based on sweep speed and elapsed time
        # Timer interval is 1000/FPS milliseconds
        angle_delta = self.sweep_speed / DISPLAY_FPS
        self.sweep_angle = (self.sweep_angle + angle_delta) % 360

        # Redraw the widget
        self.update()
