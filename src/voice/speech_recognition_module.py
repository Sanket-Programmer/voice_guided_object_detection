import speech_recognition as sr

class SpeechRecognitionModule:
    def __init__(self):
        self.recognizer = sr.Recognizer()

    def listen_command(self):
        with sr.Microphone() as source:
            print("Listening for command...")
            audio = self.recognizer.listen(source)

        try:
            command = self.recognizer.recognize_google(audio)
            return command.lower()
        except:
            return None