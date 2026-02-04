"""
OpenSky Network API integration module.
Fetches real aircraft data from the free OpenSky Network API.
No authentication or subscription required.
"""

import requests
import logging
import math
import random
from typing import List, Dict, Tuple, Optional
from datetime import datetime

# Configure logging
logger = logging.getLogger(__name__)


class FlightRadar24API:
    """
    Interface to OpenSky Network API for fetching real aircraft positions.
    OpenSky Network is a free, open-source platform providing real-time ADS-B data.
    No subscription or API key required.
    
    API Documentation: https://openskynetwork.github.io/opensky-api/
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the OpenSky Network API client.
        
        Args:
            api_key: Optional username for OpenSky (for higher rate limits).
                     If None, uses unauthenticated access.
        """
        self.base_url = "https://opensky-network.org/api"
        self.username = api_key
        self.session = requests.Session()
        self.last_update = None
        
        # Store mock aircraft state for fallback
        self.mock_aircraft_state = {}
        self.update_count = 0
        
        # Cache real aircraft data to avoid flickering between real/mock
        self.cached_real_aircraft = []
        self.empty_response_count = 0
        self.use_mock_threshold = 3  # Switch to mock after 3 consecutive empty responses
        
        # Rate limiting - OpenSky free tier: 4 requests per second max
        self.last_request_time = 0
        self.min_request_interval = 0.5  # Minimum 500ms between requests

    def get_aircraft_near_location(
        self,
        latitude: float,
        longitude: float,
        radius_nm: float = 100,
    ) -> List[Dict]:
        """
        Fetch all aircraft within a specified radius of a location using OpenSky Network API.
        Falls back to mock data if API is unavailable.
        
        Args:
            latitude: Center latitude in decimal degrees
            longitude: Center longitude in decimal degrees
            radius_nm: Search radius in nautical miles
            
        Returns:
            List of aircraft dictionaries with position, speed, altitude, etc.
        """
        # Rate limiting: respect OpenSky's free tier limits
        import time
        time_since_last_request = time.time() - self.last_request_time
        if time_since_last_request < self.min_request_interval:
            wait_time = self.min_request_interval - time_since_last_request
            logger.debug(f"Rate limiting: waiting {wait_time:.2f}s before next request")
            time.sleep(wait_time)
        
        try:
            # Convert nautical miles to kilometers
            radius_km = radius_nm * 1.852

            # Build bounding box around the center point
            # Approximate: 1 degree ~111 km
            lat_offset = radius_km / 111.0
            lon_offset = radius_km / (111.0 * max(abs(latitude), 0.1))

            bounds = {
                "north": min(latitude + lat_offset, 90),
                "south": max(latitude - lat_offset, -90),
                "east": longitude + lon_offset,
                "west": longitude - lon_offset,
            }

            logger.debug(f"Querying OpenSky with bounds: N={bounds['north']:.2f}, S={bounds['south']:.2f}, E={bounds['east']:.2f}, W={bounds['west']:.2f}")

            # OpenSky API endpoint for aircraft positions
            url = f"{self.base_url}/states/all"
            
            params = {
                "lamin": bounds["south"],
                "lamax": bounds["north"],
                "lomin": bounds["west"],
                "lomax": bounds["east"],
            }

            # Add username if provided (higher rate limits)
            if self.username:
                params["username"] = self.username

            response = self.session.get(url, params=params, timeout=10)
            self.last_request_time = time.time()
            response.raise_for_status()

            data = response.json()
            self.last_update = datetime.now()

            # Parse and return formatted aircraft list
            aircraft = self._parse_opensky_data(data)
            
            # Cache real aircraft if found
            if len(aircraft) > 0:
                self.cached_real_aircraft = aircraft
                self.empty_response_count = 0
                logger.info(f"Fetched {len(aircraft)} real aircraft from OpenSky Network")
                return aircraft
            else:
                self.empty_response_count += 1
                logger.debug(f"Empty response #{self.empty_response_count}. Cached aircraft: {len(self.cached_real_aircraft)}")
                
                # If we have cached real aircraft, use them
                if self.cached_real_aircraft:
                    logger.debug(f"Using {len(self.cached_real_aircraft)} cached real aircraft")
                    return self.cached_real_aircraft
                
                # Return empty list, no fallback to mock
                return []

        except requests.exceptions.RequestException as e:
            self.last_request_time = time.time()
            logger.error(f"OpenSky API error: {e}")
            # Raise the exception so the main app can handle it and show error to user
            raise

    def _parse_opensky_data(self, data: Dict) -> List[Dict]:
        """
        Parse OpenSky Network API response and extract relevant aircraft information.
        
        OpenSky response structure:
        {
            "time": <unix timestamp>,
            "states": [
                [icao24, callsign, origin_country, time_position, last_contact, 
                 longitude, latitude, baro_altitude, on_ground, velocity, true_track, 
                 vertical_rate, sensors, geo_altitude, squawk, spi, position_source],
                ...
            ]
        }
        """
        aircraft_list = []

        logger.debug(f"OpenSky API response keys: {data.keys() if data else 'None'}")
        
        if not data:
            logger.warning("Empty response from OpenSky API")
            return aircraft_list
            
        if "states" not in data:
            logger.warning(f"No 'states' key in response. Available keys: {data.keys()}")
            return aircraft_list

        states = data["states"]
        logger.debug(f"OpenSky returned {len(states) if states else 0} aircraft")
        
        if not states:
            logger.warning("OpenSky API returned empty states array. This region may have no aircraft.")
            return aircraft_list

        for state in states:
            try:
                # Extract fields from OpenSky state array
                icao24 = state[0]
                callsign = (state[1] or "N/A").strip()
                latitude = state[6]
                longitude = state[5]
                altitude = state[7] or 0  # Barometric altitude
                velocity = state[9] or 0  # Ground speed in m/s
                heading = state[10] or 0  # True track in degrees
                on_ground = state[8]

                # Skip if missing position data
                if latitude is None or longitude is None:
                    continue

                # Convert velocity from m/s to knots (1 m/s = 1.944 knots)
                speed_knots = velocity * 1.944

                aircraft = {
                    "id": icao24,
                    "callsign": callsign,
                    "latitude": float(latitude),
                    "longitude": float(longitude),
                    "altitude": float(altitude) if altitude else 0,
                    "speed": float(speed_knots),
                    "heading": float(heading) if heading else 0,
                    "aircraft_type": "Unknown",  # OpenSky doesn't provide this
                    "registration": icao24,
                    "airline": callsign.split()[0] if callsign != "N/A" else "N/A",
                    "flight_number": callsign,
                    "on_ground": on_ground,
                }
                aircraft_list.append(aircraft)

            except (ValueError, IndexError, TypeError) as e:
                logger.debug(f"Error parsing aircraft state: {e}")
                continue

        if len(aircraft_list) > 0:
            logger.info(f"Fetched {len(aircraft_list)} real aircraft from OpenSky Network")
        else:
            logger.warning(f"Parsed response but found 0 valid aircraft. Falling back to mock data.")
        
        return aircraft_list

    def _get_mock_aircraft_data(self, latitude: float, longitude: float, radius_nm: float) -> List[Dict]:
        """
        Generate and update mock aircraft data with realistic movement.
        Aircraft move continuously around the radar based on heading and speed.
        
        Args:
            latitude: Center latitude
            longitude: Center longitude
            radius_nm: Radar range in nautical miles
            
        Returns:
            List of mock aircraft data with updated positions
        """
        import random
        
        self.update_count += 1
        
        # Initialize mock aircraft on first call
        if not self.mock_aircraft_state:
            self._initialize_mock_aircraft(latitude, longitude, radius_nm)
        
        # Update positions of existing aircraft
        updated_aircraft = []
        for aircraft_id, aircraft in self.mock_aircraft_state.items():
            # Update position based on heading and speed
            # Speed in knots, heading in degrees
            # Move aircraft ~0.5nm per update (at ~UPDATE_INTERVAL_MS)
            speed_nm_per_update = (aircraft["speed"] / 3600.0) * (2000 / 3600)  # Roughly 0.5nm per 2sec update
            
            # Convert heading and speed to lat/lon offset
            heading_rad = (aircraft["heading"] * math.pi) / 180.0
            
            # Approximate: 1 nautical mile = 1/60 degree latitude
            lat_offset = (speed_nm_per_update / 60.0) * math.cos(heading_rad)
            lon_offset = (speed_nm_per_update / 60.0) / max(abs(math.cos(aircraft["latitude"] * math.pi / 180.0)), 0.1) * math.sin(heading_rad)
            
            # Update position
            aircraft["latitude"] += lat_offset
            aircraft["longitude"] += lon_offset
            
            # Slight random variations to heading and altitude for realism
            if random.random() < 0.1:  # 10% chance per update
                aircraft["heading"] = (aircraft["heading"] + random.uniform(-5, 5)) % 360
                aircraft["altitude"] += random.uniform(-500, 500)
                aircraft["altitude"] = max(1000, min(45000, aircraft["altitude"]))  # Clamp altitude
            
            # Occasionally wrap around if aircraft drift too far
            # Recenter to location every ~30 updates to keep them on screen
            if self.update_count % 30 == 0:
                bearing = random.uniform(0, 360)
                distance = random.uniform(10, radius_nm * 0.8)
                bearing_rad = (bearing * math.pi) / 180.0
                
                lat_offset = (distance / 60.0) * math.cos(bearing_rad)
                lon_offset = (distance / 60.0) / max(abs(math.cos(latitude * math.pi / 180.0)), 0.1) * math.sin(bearing_rad)
                
                aircraft["latitude"] = latitude + lat_offset
                aircraft["longitude"] = longitude + lon_offset
            
            updated_aircraft.append(aircraft)
        
        logger.debug(f"Updated {len(updated_aircraft)} mock aircraft positions")
        return updated_aircraft

    def _initialize_mock_aircraft(self, latitude: float, longitude: float, radius_nm: float):
        """
        Initialize mock aircraft with starting positions and properties.
        """
        import random
        
        num_aircraft = random.randint(20, 30)
        
        callsigns = [
            "UAL456", "DAL789", "AAL123", "SWA234", "JBU567",
            "BAW789", "AFR123", "LUF456", "ACA789", "AZA234",
            "SKW567", "ASA789", "ASH123", "FDX456", "UPS789",
            "VIR456", "KLM789", "ITA123", "IBE456", "TAP789"
        ]
        
        aircraft_types = [
            "B738", "A320", "B789", "A350", "B77W",
            "E190", "CRJ9", "A220", "B762", "A333"
        ]
        
        airlines = [
            "United", "Delta", "American", "Southwest", "JetBlue",
            "British Airways", "Air France", "Lufthansa", "Air Canada",
            "Virgin Atlantic", "KLM", "Alitalia", "Iberia", "TAP"
        ]
        
        for i in range(num_aircraft):
            # Random starting position
            bearing = random.uniform(0, 360)
            distance = random.uniform(5, radius_nm * 0.85)
            bearing_rad = (bearing * math.pi) / 180.0
            
            lat_offset = (distance / 60.0) * math.cos(bearing_rad)
            lon_offset = (distance / 60.0) / max(abs(math.cos(latitude * math.pi / 180.0)), 0.1) * math.sin(bearing_rad)
            
            aircraft = {
                "id": f"mock_{i}",
                "callsign": random.choice(callsigns),
                "latitude": latitude + lat_offset,
                "longitude": longitude + lon_offset,
                "altitude": random.uniform(5000, 38000),
                "speed": random.uniform(300, 480),  # Realistic cruise speeds
                "heading": random.uniform(0, 360),
                "aircraft_type": random.choice(aircraft_types),
                "registration": f"N{random.randint(100000, 999999)}",
                "airline": random.choice(airlines),
                "flight_number": f"FL{random.randint(100, 999)}",
            }
            
            self.mock_aircraft_state[f"mock_{i}"] = aircraft
        
        logger.info(f"Initialized {len(self.mock_aircraft_state)} mock aircraft with animation")

    def calculate_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
    ) -> float:
        """
        Calculate distance between two geographic points using Haversine formula.
        Returns distance in nautical miles.
        
        Args:
            lat1, lon1: First point (latitude, longitude)
            lat2, lon2: Second point (latitude, longitude)
            
        Returns:
            Distance in nautical miles
        """
        # Convert decimal degrees to radians
        lon1_rad = math.radians(lon1)
        lat1_rad = math.radians(lat1)
        lon2_rad = math.radians(lon2)
        lat2_rad = math.radians(lat2)

        # Haversine formula
        dlon = lon2_rad - lon1_rad
        dlat = lat2_rad - lat1_rad
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
        c = 2 * math.asin(math.sqrt(a))
        
        # Radius of Earth in nautical miles
        earth_radius_nm = 3440.065

        return c * earth_radius_nm

    def calculate_bearing(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
    ) -> float:
        """
        Calculate bearing from point 1 to point 2 in degrees (0-360).
        
        Args:
            lat1, lon1: First point (latitude, longitude)
            lat2, lon2: Second point (latitude, longitude)
            
        Returns:
            Bearing in degrees (0=North, 90=East, 180=South, 270=West)
        """
        lon1_rad = math.radians(lon1)
        lat1_rad = math.radians(lat1)
        lon2_rad = math.radians(lon2)
        lat2_rad = math.radians(lat2)

        dlon = lon2_rad - lon1_rad

        y = math.sin(dlon) * math.cos(lat2_rad)
        x = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dlon)

        bearing = math.atan2(y, x)
        bearing = math.degrees(bearing)
        
        # Normalize to 0-360
        return (bearing + 360) % 360
