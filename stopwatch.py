"""Cronômetro de alta precisão e sua tela."""
import time
import tkinter as tk

from ui import Card, Page, RoundedButton


def format_elapsed(seconds):
    """Segundos -> 'HH:MM:SS.mmm'."""
    total_ms = int(seconds * 1000)
    hours, rest = divmod(total_ms, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    secs, ms = divmod(rest, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"


class Stopwatch:
    """Mede pela diferença de um relógio monotônico, sem acumular atrasos da interface."""

    def __init__(self, clock=time.perf_counter):
        self._clock = clock
        self.reset()

    def reset(self):
        self._accumulated = 0.0
        self._started_at = None

    @property
    def running(self):
        return self._started_at is not None

    @property
    def elapsed(self):
        current = self._clock() - self._started_at if self.running else 0.0
        return self._accumulated + current

    def start(self):
        """Inicia ou continua."""
        if not self.running:
            self._started_at = self._clock()

    def pause(self):
        if self.running:
            self._accumulated = self.elapsed
            self._started_at = None


class StopwatchPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app, "Cronômetro")
        self._watch = app.stopwatch
        card = Card(self, self.palette)
        card.pack(fill="both", expand=True)
        box = tk.Frame(card, bg=card["bg"])
        box.pack(expand=True)
        self._display = tk.Label(box, font=("Consolas", 48, "bold"), bg=box["bg"],
                                 fg=self.palette["accent"])
        self._display.pack(pady=(0, 24))
        buttons = tk.Frame(box, bg=box["bg"])
        buttons.pack()
        specs = (("start", "▶ Iniciar", self._watch.start, True),
                 ("pause", "❚❚ Pausar", self._watch.pause, False),
                 ("resume", "▶ Continuar", self._watch.start, False),
                 ("reset", "↺ Zerar", self._watch.reset, False))
        self._buttons = {}
        for name, text, action, primary in specs:
            button = RoundedButton(buttons, text, lambda a=action: self._run(a),
                                   self.palette, primary=primary)
            button.pack(side="left", padx=4)
            self._buttons[name] = button
        self._update_buttons()
        self.refresh()

    def _run(self, action):
        action()
        self._update_buttons()
        self.refresh()

    def _update_buttons(self):
        running, started = self._watch.running, self._watch.elapsed > 0
        states = {"start": not running and not started, "pause": running,
                  "resume": not running and started, "reset": running or started}
        for name, enabled in states.items():
            self._buttons[name].set_enabled(enabled)

    def refresh(self):
        self._display.configure(text=format_elapsed(self._watch.elapsed))
