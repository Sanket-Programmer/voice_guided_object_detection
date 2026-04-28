import time

class NavigationController:
    def __init__(self, tts):
        self.tts = tts

        self.last_direction = None
        self.last_speak_time = 0

        self.direction_count = 0
        self.prev_direction = None

        # object missing tracking
        self.missing_count = 0
        self.object_missing_spoken = False

        # stop command tracking
        self.stop_command_count = 0

    def speak(self, text, cooldown=2):
        current_time = time.time()
        if current_time - self.last_speak_time > cooldown:
            self.tts.speak(text)
            self.last_speak_time = current_time

    def guide_user(self, direction, distance_status, object_found=True):

        # ---------------- OBJECT NOT FOUND ----------------
        if not object_found:
            self.missing_count += 1

            if self.missing_count > 10 and not self.object_missing_spoken:
                self.speak("Object not in frame", cooldown=2)
                self.object_missing_spoken = True

            return "SEARCHING"

        # reset missing tracking
        self.missing_count = 0
        self.object_missing_spoken = False

        # ---------------- STOP CONDITION ----------------
        if distance_status == "stop":
            self.stop_command_count += 1

            if self.stop_command_count <= 1:
                self.speak("Stop, object reached.", cooldown=1)

            # Immediately terminate after 3 times
            if self.stop_command_count >= 3:
                return "DONE"

            return "STOP"

        # reset stop tracking if not stop anymore
        self.stop_command_count = 0

        # ---------------- DIRECTION STABILITY ----------------
        if direction == self.prev_direction:
            self.direction_count += 1
        else:
            self.direction_count = 1
            self.prev_direction = direction

        if self.direction_count < 5:
            return "WAITING"

        # ---------------- DIRECTION SPEECH ----------------
        if direction != self.last_direction:
            if direction == "left":
                self.speak("Turn left")
            elif direction == "right":
                self.speak("Turn right")
            elif direction == "straight":
                self.speak("Move forward")

            self.last_direction = direction

        return "GUIDING"