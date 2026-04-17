import datetime
import os
import subprocess
import webbrowser
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Callable, Dict, List, Optional

import speech_recognition as sr


CommandAction = Callable[[], str]


@dataclass
class VoiceCommand:
    name: str
    phrases: List[str]
    action: CommandAction


class VoiceCommandAssistant:
    def __init__(self, similarity_threshold: float = 0.72) -> None:
        self.similarity_threshold = similarity_threshold
        self.recognizer = sr.Recognizer()
        self.commands = self._build_commands()

    def _build_commands(self) -> Dict[str, VoiceCommand]:
        return {
            "open_browser": VoiceCommand(
                name="open_browser",
                phrases=[
                    "open browser",
                    "open chrome",
                    "start browser",
                    "launch browser",
                ],
                action=self._open_browser,
            ),
            "play_music": VoiceCommand(
                name="play_music",
                phrases=[
                    "play music",
                    "start music",
                    "play songs",
                    "open music",
                ],
                action=self._play_music,
            ),
            "what_time": VoiceCommand(
                name="what_time",
                phrases=[
                    "what time is it",
                    "tell me the time",
                    "current time",
                ],
                action=self._tell_time,
            ),
            "stop": VoiceCommand(
                name="stop",
                phrases=[
                    "stop assistant",
                    "exit",
                    "quit",
                    "stop",
                ],
                action=lambda: "Stopping assistant.",
            ),
        }

    def _open_browser(self) -> str:
        webbrowser.open("https://www.google.com")
        return "Opened browser."

    def _play_music(self) -> str:
        music_dir = os.path.join(os.path.expanduser("~"), "Music")
        if os.path.isdir(music_dir):
            try:
                os.startfile(music_dir)  # type: ignore[attr-defined]
                return f"Opened music folder: {music_dir}"
            except OSError:
                pass

        for app in ("spotify", "wmplayer", "vlc"):
            try:
                subprocess.Popen([app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return f"Attempted to launch {app}."
            except FileNotFoundError:
                continue

        return "Could not find music app. Install one or update the play_music action."

    def _tell_time(self) -> str:
        current = datetime.datetime.now().strftime("%I:%M %p")
        return f"The current time is {current}."

    def _similarity(self, spoken: str, phrase: str) -> float:
        return SequenceMatcher(None, spoken, phrase).ratio()

    def _match_command(self, spoken_text: str) -> Optional[VoiceCommand]:
        spoken = spoken_text.lower().strip()
        best_match: Optional[VoiceCommand] = None
        best_score = 0.0

        for command in self.commands.values():
            for phrase in command.phrases:
                phrase_l = phrase.lower()
                if phrase_l in spoken:
                    return command

                score = self._similarity(spoken, phrase_l)
                if score > best_score:
                    best_score = score
                    best_match = command

        if best_match and best_score >= self.similarity_threshold:
            return best_match
        return None

    def listen_once(self) -> Optional[str]:
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.7)
            print("\nListening...")
            audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)

        try:
            text = self.recognizer.recognize_google(audio)
            return text.lower().strip()
        except sr.UnknownValueError:
            print("Could not understand audio.")
            return None
        except sr.RequestError as err:
            print(f"Speech recognition service error: {err}")
            return None

    def run(self) -> None:
        print("Voice Command Assistant started.")
        print("Try saying: 'open browser', 'play music', 'what time is it', or 'stop assistant'.")

        while True:
            try:
                spoken_text = self.listen_once()
                if not spoken_text:
                    continue

                print(f"You said: {spoken_text}")
                command = self._match_command(spoken_text)

                if not command:
                    print("No matching command found.")
                    continue

                result = command.action()
                print(result)

                if command.name == "stop":
                    break

            except sr.WaitTimeoutError:
                print("Listening timed out. Try speaking again.")
            except KeyboardInterrupt:
                print("\nStopped by keyboard interrupt.")
                break


if __name__ == "__main__":
    assistant = VoiceCommandAssistant()
    assistant.run()
