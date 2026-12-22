"""Temporizador (contagem regressiva) e sua tela."""
import math
import time
import tkinter as tk

from ui import Card, NumberField, Page, RoundedButton


def format_remaining(seconds):
    """Arredonda para cima: só mostra 00:00:00 quando realmente terminou."""
    total = math.ceil(seconds)
    return f"{total // 3600:02d}:{total % 3600 // 60:02d}:{total % 60:02d}"


class CountdownTimer:
    """Estados: 'idle', 'running', 'paused' e 'finished'."""

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self.duration = 5 * 60
        self.reset()

    def configure(self, hours, minutes, seconds):
        total = hours * 3600 + minutes * 60 + seconds
        if total <= 0:
            raise ValueError("Defina um tempo maior que zero.")
        self.duration = total
        self.reset()

    def reset(self):
        """Volta ao tempo configurado."""
        self.state = "idle"
        self._left = float(self.duration)
        self._deadline = None

    @property
    def remaining(self):
        if self.state == "running":
            return max(0.0, self._deadline - self._clock())
        return self._left

    def start(self):
        """Inicia ou retoma a contagem."""
        if self.state in ("idle", "paused"):
            self._deadline = self._clock() + self._left
            self.state = "running"

    def pause(self):
        if self.state == "running":
            self._left = self.remaining
            self.state = "paused"

    def poll(self):
        """True uma única vez, no momento em que o tempo acaba."""
        if self.state == "running" and self.remaining <= 0:
            self.state, self._left = "finished", 0.0
            return True
        return False


class TimerPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app, "Temporizador")
        palette = self.palette
        self._timer = app.timer
        card = Card(self, palette)
        card.pack(fill="both", expand=True)
        box = tk.Frame(card, bg=card["bg"])
        box.pack(expand=True)

        self._display = tk.Label(box, font=("Consolas", 54, "bold"), bg=box["bg"],
                                 fg=palette["accent"])
        self._display.pack()
        fields = tk.Frame(box, bg=box["bg"])
        fields.pack(pady=10)
        total = self._timer.duration
        self._fields = [
            NumberField(fields, palette, label, maximum, value)
            for label, maximum, value in (("Horas", 99, total // 3600),
                                          ("Minutos", 59, total % 3600 // 60),
                                          ("Segundos", 59, total % 60))]
        for field in self._fields:
            field.pack(side="left", padx=6)
            field.variable.trace_add("write", lambda *_: self._apply_fields())

        buttons = tk.Frame(box, bg=box["bg"])
        buttons.pack(pady=8)
        self._start = RoundedButton(buttons, "▶ Iniciar", self._on_start, palette,
                                    primary=True)
        self._pause = RoundedButton(buttons, "❚❚ Pausar", self._on_pause, palette)
        reset = RoundedButton(buttons, "↺ Reiniciar", self._on_reset, palette)
        for button in (self._start, self._pause, reset):
            button.pack(side="left", padx=4)
        self._message = tk.Label(box, bg=box["bg"], fg=palette["muted"])
        self._message.pack()
        self.refresh()

    def _apply_fields(self):
        """Mostra o novo tempo enquanto o usuário edita (somente parado)."""
        if self._timer.state not in ("idle", "finished"):
            return
        try:
            self._timer.configure(*(field.get() for field in self._fields))
            self._message.configure(text="")
        except ValueError as error:
            self._message.configure(text=str(error))

    def _on_start(self):
        if self._timer.state in ("idle", "finished"):
            try:
                self._timer.configure(*(field.get() for field in self._fields))
            except ValueError as error:
                self._message.configure(text=str(error))
                return
        self._message.configure(text="")
        self._timer.start()
        self.refresh()

    def _on_pause(self):
        self._timer.pause()
        self.refresh()

    def _on_reset(self):
        self._timer.reset()
        self.refresh()

    def refresh(self):
        state = self._timer.state
        self._display.configure(text=format_remaining(self._timer.remaining))
        # Os campos só podem ser editados com o temporizador parado.
        for field in self._fields:
            field.set_enabled(state in ("idle", "finished"))
        self._start.set_enabled(state != "running")
        self._pause.set_enabled(state == "running")
