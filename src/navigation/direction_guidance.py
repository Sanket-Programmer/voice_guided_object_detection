from config.settings import CENTER_LEFT, CENTER_RIGHT

class DirectionGuidance:
    def __init__(self):
        self.center_margin_ratio = 0.15

    def get_direction(self, frame_width, box):
        # --- THE FIX ---
        # [:4] safely grabs ONLY the 4 coordinates, completely ignoring 
        # whether a 5th confidence score is accidentally passed or not!
        x1, y1, x2, y2 = box[:4]
        
        box_center_x = (x1 + x2) / 2
        screen_center_x = frame_width / 2
        
        # Calculate how many pixels wide the center "straight" zone is
        margin = frame_width * self.center_margin_ratio

        if box_center_x < (screen_center_x - margin):
            return "left"
        elif box_center_x > (screen_center_x + margin):
            return "right"
        else:
            return "straight"