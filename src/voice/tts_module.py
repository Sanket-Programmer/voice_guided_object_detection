import win32com.client

class TTSModule:
    def __init__(self):
        self.speaker = win32com.client.Dispatch("SAPI.SpVoice")

    def speak(self, text):
        print("Speaking:", text)
        self.speaker.Speak(text)