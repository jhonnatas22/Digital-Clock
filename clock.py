"""Relógio em tempo real: formatação de data/hora e tela principal."""
import datetime as dt
import tkinter as tk
from tkinter import font as tkfont

from settings import FONT_SIZES
from ui import Card, Page, RoundedButton, mix

WEEKDAYS = ("Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
            "Sexta-feira", "Sábado", "Domingo")
MONTHS = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
          "agosto", "setembro", "outubro", "novembro", "dezembro")


def format_time(moment, use_24h=True):
    """Devolve (hora 'HH:MM:SS', sufixo AM/PM ou '')."""
    if use_24h:
        return moment.strftime("%H:%M:%S"), ""
    hour = moment.hour % 12 or 12
    return f"{hour:02d}:{moment:%M:%S}", "AM" if moment.hour < 12 else "PM"


def format_date(date):
    return f"{date.day} de {MONTHS[date.month - 1]} de {date.year}"


class ClockPage(Page):
    """Painel principal com relógio, data e atalhos."""

    def __init__(self, master, app):
        super().__init__(master, app)
        palette = self.palette

        clock_card = Card(self, palette)
        clock_card.pack(fill="both", expand=True)

        status = tk.Frame(clock_card, bg=clock_card["bg"])
        status.pack(anchor="ne")
        self._dot = tk.Canvas(status, width=14, height=14, bg=status["bg"],
                              highlightthickness=0)
        self._dot_item = self._dot.create_oval(2, 2, 12, 12, outline="", fill="#22c55e")
        self._dot.pack(side="left")
        tk.Label(status, text="Em tempo real", bg=status["bg"], fg=palette["muted"],
                 font=("Segoe UI", 9)).pack(side="left", padx=(4, 0))

        self._font = tkfont.Font(family="Consolas", size=48, weight="bold")
        center = tk.Frame(clock_card, bg=clock_card["bg"])
        center.pack(expand=True, fill="both")
        self._time = tk.Label(center, font=self._font, bg=center["bg"],
                              fg=palette["accent"])
        self._time.place(relx=0.5, rely=0.45, anchor="center")
        self._suffix = tk.Label(center, font=("Segoe UI", 16, "bold"), bg=center["bg"],
                                fg=palette["muted"])
        self._suffix.place(in_=self._time, relx=0.5, rely=1.0, anchor="n")
        center.bind("<Configure>", self._fit_font)
        self._center = center

        date_card = Card(self, palette)
        date_card.pack(fill="x", pady=10)
        self._weekday = tk.Label(date_card, bg=date_card["bg"], fg=palette["fg"],
                                 font=("Segoe UI", 16, "bold"))
        self._weekday.pack()
        self._date = tk.Label(date_card, bg=date_card["bg"], fg=palette["muted"],
                              font=("Segoe UI", 12))
        self._date.pack()

        actions = tk.Frame(self, bg=self["bg"])
        actions.pack()
        self._toggle = RoundedButton(actions, "Alternar 12h / 24h", self._toggle_format,
                                     palette, primary=True)
        self._toggle.pack(side="left", padx=4)
        for text, key in (("⏰ Novo alarme", "alarm"), ("⏱ Cronômetro", "stopwatch"),
                          ("⏳ Temporizador", "timer")):
            RoundedButton(actions, text, lambda k=key: app.show(k),
                          palette).pack(side="left", padx=4)

        self._second = None
        self.refresh()

    def _fit_font(self, event=None):
        """Usa o tamanho escolhido, reduzindo se não couber na janela."""
        width, height = self._center.winfo_width(), self._center.winfo_height()
        size = FONT_SIZES[self.app.settings.get("font_size")]
        self._font.configure(size=size)
        while size > 20 and width > 1 and (
                self._font.measure("00:00:00") > width - 20
                or self._font.metrics("linespace") > height - 80):
            size -= 4
            self._font.configure(size=size)

    def _toggle_format(self):
        settings = self.app.settings
        settings.set("use_24h", not settings.get("use_24h"))
        self._second = None
        self.refresh()

    def refresh(self):
        now = dt.datetime.now()
        # Indicador pulsante: cor varia suavemente ao longo de cada segundo.
        phase = abs(now.microsecond / 500_000 - 1)
        self._dot.itemconfigure(self._dot_item,
                                fill=mix("#22c55e", self.palette["card"], phase * 0.7))
        stamp = now.replace(microsecond=0)
        if stamp == self._second:
            return
        self._second = stamp
        text, suffix = format_time(now, self.app.settings.get("use_24h"))
        self._time.configure(text=text)
        self._suffix.configure(text=suffix)
        self._weekday.configure(text=WEEKDAYS[now.weekday()])
        self._date.configure(text=format_date(now))
