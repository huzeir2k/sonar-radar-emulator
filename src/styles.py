"""
CSS stylesheet for the Sonar Radar Emulator UI.
Modern dark theme with radar-inspired colors.
"""

STYLESHEET = """
* {
    font-family: 'Segoe UI', Arial, sans-serif;
}

QMainWindow {
    background-color: #0a0e27;
}

QWidget {
    background-color: #0a0e27;
    color: #e0e0e0;
}

/* ================================================================
   CONTROL PANEL
   ================================================================ */

QHBoxLayout {
    spacing: 0px;
}

QLabel {
    color: #b0b0b0;
    font-size: 11px;
    font-weight: 500;
    padding: 0px 4px;
}

/* ================================================================
   AIRPORT SELECTOR
   ================================================================ */

QComboBox {
    background-color: #1a1f3a;
    color: #00ff88;
    border: 2px solid #00ff88;
    border-radius: 4px;
    padding: 6px 8px;
    font-weight: 600;
    min-width: 150px;
    selection-background-color: #00cc66;
}

QComboBox:hover {
    border: 2px solid #00ffaa;
    background-color: #212645;
}

QComboBox:pressed {
    background-color: #1a1f3a;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox::down-arrow {
    image: none;
    color: #00ff88;
}

QComboBox QAbstractItemView {
    background-color: #1a1f3a;
    color: #e0e0e0;
    selection-background-color: #00cc66;
    border: 2px solid #00ff88;
    outline: none;
}

/* ================================================================
   SPINBOX (RADAR RANGE)
   ================================================================ */

QSpinBox {
    background-color: #1a1f3a;
    color: #00d9ff;
    border: 2px solid #00d9ff;
    border-radius: 4px;
    padding: 5px 8px;
    font-weight: 600;
    min-width: 70px;
}

QSpinBox:hover {
    border: 2px solid #00f0ff;
    background-color: #212645;
}

QSpinBox::up-button, QSpinBox::down-button {
    background-color: #1a1f3a;
    width: 20px;
    color: #00d9ff;
}

QSpinBox::up-button:hover, QSpinBox::down-button:hover {
    background-color: #212645;
}

/* ================================================================
   STATUS LABELS
   ================================================================ */

#location_label {
    color: #00d9ff;
    font-size: 10px;
    font-weight: 400;
    padding: 0px 8px;
    min-width: 200px;
}

#aircraft_count_label {
    color: #00ff88;
    font-size: 11px;
    font-weight: 600;
    padding: 0px 8px;
}

#status_label {
    color: #ffaa00;
    font-size: 11px;
    font-weight: 700;
    padding: 0px 8px;
}

#status_label[error="true"] {
    color: #ff4444;
}

/* ================================================================
   CONTROL PANEL CONTAINER
   ================================================================ */

#control_panel {
    background-color: #0f1429;
    border-bottom: 2px solid #00ff88;
    padding: 10px 12px;
    spacing: 12px;
}

/* ================================================================
   RADAR DISPLAY
   ================================================================ */

#radar_widget {
    background-color: #000000;
    border: 3px solid #00ff88;
    border-radius: 2px;
}

/* ================================================================
   MAIN WINDOW
   ================================================================ */

QMainWindow::separator {
    background: #00ff88;
    width: 2px;
    height: 2px;
}

/* ================================================================
   SCROLLBARS (if needed)
   ================================================================ */

QScrollBar:vertical {
    background-color: #0a0e27;
    width: 12px;
    border: 1px solid #1a1f3a;
}

QScrollBar::handle:vertical {
    background-color: #00ff88;
    border-radius: 6px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background-color: #00ffaa;
}

QScrollBar::up-arrow:vertical, QScrollBar::down-arrow:vertical {
    background: none;
}

/* ================================================================
   TEXT STYLES
   ================================================================ */

QMainWindow {
    font-family: 'Courier New', monospace;
}

/* Responsive adjustments */
QLabel {
    min-height: 20px;
}
"""


def apply_stylesheet(app):
    """
    Apply the custom stylesheet to the application.
    
    Args:
        app: QApplication instance
    """
    app.setStyle('Fusion')  # Use Fusion style for better cross-platform compatibility
    app.setStyleSheet(STYLESHEET)
