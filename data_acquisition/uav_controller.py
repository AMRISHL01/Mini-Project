"""
UAV/Drone Controller for automated field imagery capture
Supports DJI drones and generic MAVLink-compatible UAVs
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import numpy as np
from loguru import logger

try:
    from dronekit import connect, VehicleMode, LocationGlobalRelative
    DRONEKIT_AVAILABLE = True
except ImportError:
    DRONEKIT_AVAILABLE = False
    logger.warning("dronekit not installed. UAV control will be simulated.")

from config import Config


class UAVController:
    """
    Controller for automated UAV missions
    Handles flight planning, image capture, and data storage
    """
    
    def __init__(self, flight_plan_path: Optional[str] = None, connection_string: str = 'udp:127.0.0.1:14550'):
        """
        Initialize UAV controller
        
        Args:
            flight_plan_path: Path to JSON flight plan file
            connection_string: Connection string for drone (e.g., 'udp:127.0.0.1:14550', '/dev/ttyUSB0')
        """
        self.connection_string = connection_string
        self.vehicle = None
        self.flight_plan = None
        self.config = Config()
        
        if flight_plan_path:
            self.load_flight_plan(flight_plan_path)
    
    def load_flight_plan(self, flight_plan_path: str):
        """Load flight plan from JSON file"""
        with open(flight_plan_path, 'r') as f:
            self.flight_plan = json.load(f)
        logger.info(f"Loaded flight plan with {len(self.flight_plan.get('waypoints', []))} waypoints")
    
    def connect_vehicle(self) -> bool:
        """
        Connect to UAV
        
        Returns:
            True if connection successful, False otherwise
        """
        if not DRONEKIT_AVAILABLE:
            logger.warning("DroneKit not available. Running in simulation mode.")
            return False
        
        try:
            logger.info(f"Connecting to vehicle on: {self.connection_string}")
            self.vehicle = connect(self.connection_string, wait_ready=True, timeout=60)
            logger.info(f"Connected to vehicle: {self.vehicle.version}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to vehicle: {e}")
            return False
    
    def create_grid_mission(
        self,
        center_lat: float,
        center_lon: float,
        field_width: float,
        field_height: float,
        altitude: Optional[float] = None,
        overlap: Optional[float] = None
    ) -> List[Dict]:
        """
        Create a grid survey mission for a rectangular field
        
        Args:
            center_lat: Center latitude of field
            center_lon: Center longitude of field
            field_width: Field width in meters
            field_height: Field height in meters
            altitude: Flight altitude in meters (default from config)
            overlap: Image overlap percentage (default from config)
        
        Returns:
            List of waypoint dictionaries
        """
        altitude = altitude or self.config.UAV_FLIGHT_ALTITUDE
        overlap = overlap or self.config.UAV_IMAGE_OVERLAP
        
        # Calculate ground sample distance (GSD) and spacing
        # Assuming typical drone camera specs
        sensor_width = 13.2  # mm
        focal_length = 8.8  # mm
        image_width = 4000  # pixels
        
        gsd = (sensor_width * altitude * 100) / (focal_length * image_width)  # cm/pixel
        flight_line_spacing = (image_width * gsd / 100) * (1 - overlap)  # meters
        
        # Calculate number of flight lines
        num_lines = int(field_height / flight_line_spacing) + 1
        
        waypoints = []
        
        # Convert meters to degrees (approximate)
        lat_per_meter = 1 / 111320
        lon_per_meter = 1 / (111320 * np.cos(np.radians(center_lat)))
        
        start_lat = center_lat - (field_height / 2) * lat_per_meter
        start_lon = center_lon - (field_width / 2) * lon_per_meter
        
        for i in range(num_lines):
            lat = start_lat + i * flight_line_spacing * lat_per_meter
            
            if i % 2 == 0:  # Even lines: left to right
                lon_start = start_lon
                lon_end = start_lon + field_width * lon_per_meter
            else:  # Odd lines: right to left (boustrophedon pattern)
                lon_start = start_lon + field_width * lon_per_meter
                lon_end = start_lon
            
            waypoints.append({
                'lat': lat,
                'lon': lon_start,
                'alt': altitude,
                'action': 'capture'
            })
            
            waypoints.append({
                'lat': lat,
                'lon': lon_end,
                'alt': altitude,
                'action': 'capture'
            })
        
        logger.info(f"Generated grid mission with {len(waypoints)} waypoints")
        return waypoints
    
    def arm_and_takeoff(self, target_altitude: float):
        """
        Arm vehicle and takeoff to target altitude
        
        Args:
            target_altitude: Target altitude in meters
        """
        if not self.vehicle:
            logger.warning("No vehicle connected. Simulating takeoff.")
            return
        
        logger.info("Pre-arm checks...")
        while not self.vehicle.is_armable:
            logger.info("Waiting for vehicle to initialize...")
            time.sleep(1)
        
        logger.info("Arming motors")
        self.vehicle.mode = VehicleMode("GUIDED")
        self.vehicle.armed = True
        
        while not self.vehicle.armed:
            logger.info("Waiting for arming...")
            time.sleep(1)
        
        logger.info(f"Taking off to {target_altitude}m")
        self.vehicle.simple_takeoff(target_altitude)
        
        while True:
            current_altitude = self.vehicle.location.global_relative_frame.alt
            logger.info(f"Altitude: {current_altitude:.1f}m")
            
            if current_altitude >= target_altitude * 0.95:
                logger.info("Reached target altitude")
                break
            time.sleep(1)
    
    def goto_waypoint(self, lat: float, lon: float, alt: float):
        """
        Navigate to waypoint
        
        Args:
            lat: Latitude
            lon: Longitude
            alt: Altitude in meters
        """
        if not self.vehicle:
            logger.info(f"Simulated: Going to waypoint ({lat:.6f}, {lon:.6f}, {alt}m)")
            return
        
        target_location = LocationGlobalRelative(lat, lon, alt)
        self.vehicle.simple_goto(target_location)
        
        # Wait until close to waypoint
        while True:
            current_location = self.vehicle.location.global_relative_frame
            distance = self._get_distance_metres(current_location, target_location)
            
            if distance < 1:  # Within 1 meter
                break
            time.sleep(0.5)
    
    def capture_image(self, waypoint_id: int, metadata: Dict) -> str:
        """
        Trigger camera to capture image
        
        Args:
            waypoint_id: Waypoint identifier
            metadata: Image metadata (location, altitude, etc.)
        
        Returns:
            Path to captured image
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"uav_image_{timestamp}_wp{waypoint_id}.jpg"
        output_path = self.config.RAW_IMAGES_DIR / filename
        
        # Trigger camera (implementation depends on camera interface)
        # For DJI drones, this would use DJI SDK
        # For MAVLink cameras, send DO_DIGICAM_CONTROL command
        
        if self.vehicle:
            # Example MAVLink camera trigger
            from dronekit import Command
            from pymavlink import mavutil
            
            msg = self.vehicle.message_factory.command_long_encode(
                0, 0,
                mavutil.mavlink.MAV_CMD_DO_DIGICAM_CONTROL,
                0, 0, 0, 0, 0, 1, 0, 0
            )
            self.vehicle.send_mavlink(msg)
        
        # Save metadata
        metadata_path = output_path.with_suffix('.json')
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"Captured image: {filename}")
        return str(output_path)
    
    def execute_mission(self, output_dir: Optional[Path] = None) -> List[str]:
        """
        Execute the loaded flight plan
        
        Args:
            output_dir: Directory to save captured images
        
        Returns:
            List of captured image paths
        """
        if not self.flight_plan:
            logger.error("No flight plan loaded")
            return []
        
        output_dir = output_dir or self.config.RAW_IMAGES_DIR
        output_dir.mkdir(parents=True, exist_ok=True)
        
        waypoints = self.flight_plan.get('waypoints', [])
        if not waypoints:
            logger.error("No waypoints in flight plan")
            return []
        
        captured_images = []
        
        # Connect to vehicle
        connected = self.connect_vehicle()
        
        # Takeoff
        if connected:
            takeoff_altitude = waypoints[0].get('alt', self.config.UAV_FLIGHT_ALTITUDE)
            self.arm_and_takeoff(takeoff_altitude)
        
        # Execute waypoints
        for i, waypoint in enumerate(waypoints):
            lat = waypoint['lat']
            lon = waypoint['lon']
            alt = waypoint['alt']
            
            logger.info(f"Waypoint {i+1}/{len(waypoints)}: ({lat:.6f}, {lon:.6f}, {alt}m)")
            
            # Navigate to waypoint
            self.goto_waypoint(lat, lon, alt)
            
            # Capture image if specified
            if waypoint.get('action') == 'capture':
                metadata = {
                    'waypoint_id': i,
                    'latitude': lat,
                    'longitude': lon,
                    'altitude': alt,
                    'timestamp': datetime.now().isoformat(),
                    'camera_type': self.config.UAV_CAMERA_TYPE,
                    'flight_plan': self.flight_plan.get('name', 'unknown')
                }
                
                image_path = self.capture_image(i, metadata)
                captured_images.append(image_path)
                
                # Wait for camera to be ready
                time.sleep(2)
        
        # Return to launch
        if connected:
            logger.info("Returning to launch")
            self.vehicle.mode = VehicleMode("RTL")
        
        logger.info(f"Mission complete. Captured {len(captured_images)} images")
        return captured_images
    
    def land_and_disarm(self):
        """Land vehicle and disarm motors"""
        if not self.vehicle:
            return
        
        logger.info("Landing...")
        self.vehicle.mode = VehicleMode("LAND")
        
        while self.vehicle.armed:
            logger.info(f"Altitude: {self.vehicle.location.global_relative_frame.alt:.1f}m")
            time.sleep(1)
        
        logger.info("Landed and disarmed")
    
    def disconnect(self):
        """Disconnect from vehicle"""
        if self.vehicle:
            self.vehicle.close()
            logger.info("Disconnected from vehicle")
    
    @staticmethod
    def _get_distance_metres(location1, location2):
        """
        Calculate distance between two LocationGlobalRelative objects in meters
        """
        dlat = location2.lat - location1.lat
        dlon = location2.lon - location1.lon
        return np.sqrt((dlat * 111320)**2 + (dlon * 111320 * np.cos(np.radians(location1.lat)))**2)
    
    def save_flight_plan(self, waypoints: List[Dict], output_path: str, name: str = "Survey Mission"):
        """
        Save flight plan to JSON file
        
        Args:
            waypoints: List of waypoint dictionaries
            output_path: Path to save flight plan
            name: Mission name
        """
        flight_plan = {
            'name': name,
            'created': datetime.now().isoformat(),
            'altitude': self.config.UAV_FLIGHT_ALTITUDE,
            'overlap': self.config.UAV_IMAGE_OVERLAP,
            'camera_type': self.config.UAV_CAMERA_TYPE,
            'waypoints': waypoints
        }
        
        with open(output_path, 'w') as f:
            json.dump(flight_plan, f, indent=2)
        
        logger.info(f"Saved flight plan to {output_path}")


def main():
    """Example usage"""
    # Create grid mission
    controller = UAVController()
    
    waypoints = controller.create_grid_mission(
        center_lat=37.7749,
        center_lon=-122.4194,
        field_width=200,  # meters
        field_height=150,  # meters
        altitude=100,
        overlap=0.75
    )
    
    # Save flight plan
    controller.save_flight_plan(waypoints, 'flight_plans/field_survey.json')
    
    # Load and execute
    controller.load_flight_plan('flight_plans/field_survey.json')
    captured_images = controller.execute_mission()
    
    print(f"Captured {len(captured_images)} images")


if __name__ == '__main__':
    main()
