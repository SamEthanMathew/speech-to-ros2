import rclpy
from rclpy.node import Node
import whisper
import sounddevice as sd
import numpy as np
import threading


class SpeechToTextNode(Node):
    """Continuously records microphone audio and transcribes via Whisper."""

    def __init__(self, callback):
        super().__init__('speech_to_text_node')
        self.callback = callback
        self.model = whisper.load_model("base")  # Local model – no API key needed
        self.sample_rate = 16_000
        self.duration = 5  # seconds per clip
        self.thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.thread.start()

    def _listen_loop(self):
        while rclpy.ok():
            self.get_logger().info("Recording audio…")
            audio = sd.rec(int(self.sample_rate * self.duration), samplerate=self.sample_rate,
                           channels=1, dtype='float32')
            sd.wait()
            audio = np.squeeze(audio)
            audio = whisper.pad_or_trim(audio)
            mel = whisper.log_mel_spectrogram(audio).to(self.model.device)
            result = whisper.decode(self.model, mel, whisper.DecodingOptions(fp16=False))
            self.callback(result.text)
