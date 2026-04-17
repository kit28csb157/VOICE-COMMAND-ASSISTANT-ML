from flask import Flask, render_template, jsonify, request
import datetime
import os
import subprocess
import webbrowser
from difflib import SequenceMatcher
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional
import speech_recognition as sr

app = Flask(__name__)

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

    def process_command(self, spoken_text: str) -> dict:
        command = self._match_command(spoken_text)

        if not command:
            return {
                "success": False,
                "message": "No matching command found.",
                "command": None
            }

        result = command.action()
        return {
            "success": True,
            "message": result,
            "command": command.name
        }


# Initialize the assistant
assistant = VoiceCommandAssistant()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/commands', methods=['GET'])
def get_commands():
    """Get list of available commands"""
    commands_list = []
    for cmd in assistant.commands.values():
        commands_list.append({
            "name": cmd.name,
            "phrases": cmd.phrases
        })
    return jsonify(commands_list)


@app.route('/api/process', methods=['POST'])
def process_voice_command():
    """Process a spoken command"""
    data = request.json
    spoken_text = data.get('text', '')
    
    if not spoken_text:
        return jsonify({"success": False, "message": "No text provided"}), 400
    
    result = assistant.process_command(spoken_text)
    return jsonify(result)


@app.route('/api/time', methods=['GET'])
def get_current_time():
    """Get current time"""
    current = datetime.datetime.now().strftime("%I:%M %p")
    return jsonify({"time": current})


if __name__ == '__main__':
    app.run(debug=True, port=5000)
