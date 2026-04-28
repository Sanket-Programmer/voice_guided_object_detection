class DistanceEstimator:
    def __init__(self):
        # Approximate focal length for a standard webcam
        self.focal_length = 650 
        
        # Real-world heights in centimeters to improve math accuracy
        self.real_heights_cm = {
            "person": 170, "chair": 90, "bottle": 25, "cup": 10,
            "laptop": 25, "cell phone": 15, "tv": 60, "bed": 60, "car": 150
        }

    def get_distance_meters(self, box, object_name):
        """Calculates the exact distance in meters as a number."""
        # Using [:4] safely grabs coordinates even if confidence scores are attached
        x1, y1, x2, y2 = box[:4]
        pixel_height = max(1, y2 - y1) # max(1) prevents divide-by-zero crashes

        # If it sees an object not in the list, default to 50cm tall
        real_height = self.real_heights_cm.get(object_name, 50) 

        distance_cm = (real_height * self.focal_length) / pixel_height
        distance_meters = distance_cm / 100

        return round(distance_meters, 2)

    def get_distance_status(self, box, frame_height, object_name):
        """Returns the status string for the audio beep controller."""
        # --- THE FIX ---
        # Notice we no longer unpack the box here at all! 
        # We just pass the raw box directly into the meters function above.
        distance_meters = self.get_distance_meters(box, object_name)

        if distance_meters < 0.5:
            return "stop"       # Less than half a meter away
        elif distance_meters < 1.5:
            return "close"      # 0.5m to 1.5m away
        else:
            return "approaching" # More than 1.5m away