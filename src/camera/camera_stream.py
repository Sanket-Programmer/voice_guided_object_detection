import cv2

class CameraStream:
    def __init__(self, source=0):
        self.cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)

        # reduce buffer size
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    def get_frame(self):
        # drop old frames (buffer cleanup)
        for _ in range(5):
            self.cap.grab()

        ret, frame = self.cap.read()
        if not ret:
            return None

        return frame

    def release(self):
        self.cap.release()
        cv2.destroyAllWindows()