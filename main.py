import cv2
import time
import threading
import queue

from config.settings import MODEL_PATH
from config.labels import SUPPORTED_OBJECTS

from src.camera.camera_stream import CameraStream
from src.detection.yolo_detector import YOLODetector

from src.navigation.direction_guidance import DirectionGuidance
from src.navigation.distance_estimator import DistanceEstimator
from src.navigation.navigation_controller import NavigationController

from src.voice.speech_recognition_module import SpeechRecognitionModule
from src.voice.tts_module import TTSModule


audio_queue = queue.Queue()

# Store last spoken message to avoid spam
last_spoken_text = ""
last_spoken_time = 0


def audio_worker(tts):
    while True:
        text = audio_queue.get()
        if text is None:
            break
        try:
            tts.speak(text)
        except:
            pass
        audio_queue.task_done()


def speak_async(text, cooldown=2):
    global last_spoken_text, last_spoken_time

    current_time = time.time()

    # prevent repeating same sentence too fast
    if text == last_spoken_text and (current_time - last_spoken_time < cooldown):
        return

    # prevent queue flooding
    if audio_queue.qsize() > 2:
        return

    audio_queue.put(text)
    last_spoken_text = text
    last_spoken_time = current_time


def extract_target_object(command):
    if not command:
        return None

    command = command.lower()

    if "find" in command:
        for obj in SUPPORTED_OBJECTS:
            if obj in command:
                return obj

    return None


def main():
    tts = TTSModule()
    speech = SpeechRecognitionModule()

    tts_thread = threading.Thread(target=audio_worker, args=(tts,), daemon=True)
    tts_thread.start()

    detector = YOLODetector(MODEL_PATH)

    # --- CONNECTION ---
    ip_address = "10.187.142.70"
    ip_url = f"http://{ip_address}:8080/video"

    print(f"Connecting to {ip_url}...")
    camera = CameraStream(ip_url)

    if camera.get_frame() is None:
        print("FAILED to connect to camera.")
        return

    nav_controller = NavigationController(tts)

    direction_guidance = DirectionGuidance()
    distance_estimator = DistanceEstimator()

    tts.speak("System started. Say find followed by object name.")

    # --- Voice Input ---
    target_object = None
    while not target_object:
        command = speech.listen_command()
        if command:
            print(f"DEBUG - Heard: '{command}'")

        target_object = extract_target_object(command)

        if not target_object:
            tts.speak("Invalid command. Retrying.")

    tts.speak(f"Searching for {target_object}")

    cv2.namedWindow("Navigation System", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Navigation System", 640, 480)

    prev_frame_time = 0

    # obstacle speaking control
    last_obstacle_name = None
    last_obstacle_speak_time = 0
    obstacle_gap = 4

    # alternate speaking obstacle and navigation
    speak_toggle = "OBSTACLE"

    # ---------------- OBJECT NOT IN FRAME LOGIC (ADDED) ----------------
    missing_count = 0
    object_missing_spoken = False
    # ------------------------------------------------------------------

    while True:
        frame = camera.get_frame()
        if frame is None:
            time.sleep(0.05)
            continue
  
        frame = cv2.resize(frame, (640, 480))

        results = detector.detect(frame)

        new_frame_time = time.time()
        fps = 1 / (new_frame_time - prev_frame_time) if prev_frame_time > 0 else 0
        prev_frame_time = new_frame_time

        best_target = None
        target_dist = 999.0

        closest_obstacle = None
        obstacle_name = None
        obstacle_dist = 999.0

        if results and results[0].boxes:
            boxes = results[0].boxes.xyxy.cpu().numpy()
            classes = results[0].boxes.cls.cpu().numpy()
            confs = results[0].boxes.conf.cpu().numpy()
            names = results[0].names

            for box, cls, conf in zip(boxes, classes, confs):
                class_name = names[int(cls)]
                dist = distance_estimator.get_distance_meters(box, class_name)

                if class_name == target_object:
                    if dist < target_dist:
                        best_target = (box, conf)
                        target_dist = dist
                else:
                    if dist < obstacle_dist:
                        closest_obstacle = (box, conf)
                        obstacle_name = class_name
                        obstacle_dist = dist

        current_time = time.time()

        # ---------------- OBJECT NOT IN FRAME SPEAK (ADDED) ----------------
        if not best_target:
            missing_count += 1

            if missing_count > 10 and not object_missing_spoken:
                speak_async("Object not in frame", cooldown=4)
                object_missing_spoken = True
        else:
            missing_count = 0
            object_missing_spoken = False
        # ------------------------------------------------------------------

        # ---------------- OBSTACLE SPEAK + DRAW ----------------
        if closest_obstacle:
            box, conf = closest_obstacle
            x1, y1, x2, y2 = box

            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)
            cv2.putText(frame, f"Obstacle ({obstacle_name})",
                        (int(x1), int(y1) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            # speak obstacle only with cooldown and alternate
            if speak_toggle == "OBSTACLE":
                if (current_time - last_obstacle_speak_time > obstacle_gap) or (obstacle_name != last_obstacle_name):
                    speak_async(f"Caution {obstacle_name} ahead.", cooldown=2)
                    last_obstacle_speak_time = current_time
                    last_obstacle_name = obstacle_name
                    speak_toggle = "NAV"

        # ---------------- TARGET NAVIGATION ----------------
        if best_target:
            box, conf = best_target
            x1, y1, x2, y2 = box

            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            cv2.putText(frame, f"Target ({target_object})",
                        (int(x1), int(y1) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            h, w, _ = frame.shape
            direction = direction_guidance.get_direction(w, box)

            if target_dist <= 0.6:
                distance_status = "stop"
            elif target_dist <= 1.5:
                distance_status = "close"
            else:
                distance_status = "approaching"

            result_status = nav_controller.guide_user(direction, distance_status, object_found=True)

            if speak_toggle == "NAV":
                if direction == "left":
                    speak_async("Turn left", cooldown=2)
                elif direction == "right":
                    speak_async("Turn right", cooldown=2)
                elif direction == "straight":
                    speak_async("Move forward", cooldown=2)

                speak_toggle = "OBSTACLE"

            if result_status == "DONE":
                break

        else:
            if not best_target:
                if not closest_obstacle:
                    nav_controller.guide_user(None, None, object_found=False)

        # ---------------- UI ----------------
        cv2.putText(frame, f"FPS: {int(fps)}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)

        cv2.imshow("Navigation System", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    audio_queue.put(None)
    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()