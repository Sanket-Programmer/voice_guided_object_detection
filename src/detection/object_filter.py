class ObjectFilter:
    def __init__(self, target_object):
        self.target_object = target_object

    def get_target_box(self, results):
        """Finds the bounding box for the specific object the user asked for."""
        if not results or not results[0].boxes:
            return None

        boxes = results[0].boxes.xyxy.cpu().numpy()
        classes = results[0].boxes.cls.cpu().numpy()
        confidences = results[0].boxes.conf.cpu().numpy()
        names = results[0].names

        best_box = None
        highest_conf = 0

        # Loop through all detected objects
        for box, cls, conf in zip(boxes, classes, confidences):
            class_name = names[int(cls)]
            
            # If it's the object we are looking for, and has the highest confidence
            if class_name == self.target_object:
                if conf > highest_conf:
                    highest_conf = conf
                    x1, y1, x2, y2 = box
                    best_box = (x1, y1, x2, y2, conf)

        return best_box

    def get_largest_central_box(self, results, ignore_target=None):
        """Scans for large obstacles directly in front of the user to prevent collisions."""
        if not results or not results[0].boxes:
            return None

        boxes = results[0].boxes.xyxy.cpu().numpy()
        classes = results[0].boxes.cls.cpu().numpy()
        names = results[0].names

        largest_area = 0
        obstacle_box = None

        for box, cls in zip(boxes, classes):
            class_name = names[int(cls)]

            # Don't flag the object they are actually looking for as an obstacle!
            if class_name == ignore_target:
                continue

            x1, y1, x2, y2 = box
            box_width = x2 - x1
            box_height = y2 - y1
            area = box_width * box_height

            # Screen is 640x480. Total area is 307,200.
            # If an object takes up more than 30% of the screen (approx 90,000 area)
            # AND its center X is roughly in the middle 50% of the screen (160 to 480)
            center_x = x1 + (box_width / 2)

            if area > 90000 and (160 < center_x < 480):
                if area > largest_area:
                    largest_area = area
                    obstacle_box = box

        return obstacle_box