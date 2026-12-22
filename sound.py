"""Som de alerta. Usa pygame; sem ele, winsound (Windows); por último, o bipe do sistema."""
import io
import math
import struct
import wave


def build_beep_wav(rate=22050):
    """Gera em memória um WAV de 1 segundo com bipes (dispensa arquivos externos)."""
    frames = bytearray()
    for i in range(rate):
        t = i / rate
        audible = t < 0.6 and int(t / 0.15) % 2 == 0
        sample = int(14000 * math.sin(2 * math.pi * 880 * t)) if audible else 0
        frames += struct.pack("<h", sample)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(bytes(frames))
    return buffer.getvalue()


class SoundPlayer:
    """Toca o alerta em repetição, sem travar a interface."""

    def __init__(self, data_folder, bell):
        self._bell = bell          # função de bipe do Tk (último recurso)
        self._sound = None
        self._winsound = None
        self._path = data_folder / "alarm.wav"
        self.playing = False
        try:
            data_folder.mkdir(parents=True, exist_ok=True)
            self._path.write_bytes(build_beep_wav())
        except OSError as error:
            print(f"Não foi possível criar o som: {error}")
            return
        self._load_backend()

    def _load_backend(self):
        try:
            import pygame
            pygame.mixer.init()
            self._sound = pygame.mixer.Sound(str(self._path))
            return
        except Exception as error:   # pygame ausente ou sem dispositivo de áudio
            print(f"pygame indisponível ({error}); usando alternativa.")
        try:
            import winsound
            self._winsound = winsound
        except ImportError:
            pass

    def start(self):
        if self.playing:
            return
        self.playing = True
        try:
            if self._sound:
                self._sound.play(loops=-1)
            elif self._winsound:
                ws = self._winsound
                ws.PlaySound(str(self._path),
                             ws.SND_FILENAME | ws.SND_ASYNC | ws.SND_LOOP)
            else:
                self._ring_bell()
        except Exception as error:
            print(f"Falha ao tocar o som: {error}")
            self._sound = self._winsound = None
            self._ring_bell()

    def _ring_bell(self):
        if self.playing and not (self._sound or self._winsound):
            self._bell()
            # Reagenda usando o próprio loop do Tk.
            self._bell.__self__.after(1000, self._ring_bell)

    def stop(self):
        self.playing = False
        try:
            if self._sound:
                self._sound.stop()
            elif self._winsound:
                self._winsound.PlaySound(None, 0)
        except Exception as error:
            print(f"Falha ao parar o som: {error}")
