"""Digital Clock - ponto de entrada e janela principal."""
import datetime as dt
import sys
import tkinter as tk
from tkinter import messagebox

from alarm import AlarmManager, AlarmPage
from calendar_view import CalendarPage
from clock import ClockPage
from settings import Settings, SettingsPage, data_dir
from sound import SoundPlayer
from stopwatch import Stopwatch, StopwatchPage
from timer import CountdownTimer, TimerPage
from ui import RoundedButton, mix

PAGES = (("clock", "◷  Relógio", ClockPage), ("alarm", "⏰  Alarme", AlarmPage),
         ("stopwatch", "⏱  Cronômetro", StopwatchPage),
         ("timer", "⏳  Temporizador", TimerPage),
         ("calendar", "▦  Calendário", CalendarPage),
         ("settings", "⚙  Personalizar", SettingsPage))


class Notification(tk.Toplevel):
    """Aviso sempre visível, com botão para interromper o som."""

    def __init__(self, app, title, message, on_close):
        super().__init__(app)
        palette = app.settings.palette
        self._on_close = on_close
        self.title(title)
        self.configure(bg=palette["card"], padx=40, pady=24)
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.protocol("WM_DELETE_WINDOW", self.dismiss)
        self._heading = tk.Label(self, text=title, bg=palette["card"],
                                 fg=palette["accent"], font=("Segoe UI", 20, "bold"))
        self._heading.pack()
        tk.Label(self, text=message, bg=palette["card"], fg=palette["fg"],
                 font=("Segoe UI", 13), wraplength=360).pack(pady=12)
        stop = RoundedButton(self, "■  Parar alarme", self.dismiss, palette,
                             primary=True)
        stop.pack()
        self.bind("<Escape>", lambda _: self.dismiss())
        # Centraliza o aviso sobre a janela principal.
        self.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - self.winfo_reqwidth()) // 2
        y = app.winfo_rooty() + (app.winfo_height() - self.winfo_reqheight()) // 2
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self._colors = (palette["accent"], mix(palette["accent"], palette["card"], 0.6))
        self._frame = 0
        self._job = None
        self._blink()
        self.lift()
        stop.focus_force()

    def _blink(self):
        self._frame += 1
        self._heading.configure(fg=self._colors[self._frame % 2])
        self._job = self.after(500, self._blink)

    def dismiss(self):
        self.after_cancel(self._job)
        self.destroy()
        self._on_close(self)


class DigitalClockApp(tk.Tk):
    """Janela principal: menu, telas e laço de atualização."""

    TICK_MS = 30  # suficiente para os milissegundos do cronômetro

    def __init__(self):
        super().__init__()
        folder = data_dir()
        self.settings = Settings()
        self.alarms = AlarmManager(folder / "alarms.json")
        self.stopwatch = Stopwatch()
        self.timer = CountdownTimer()
        self._player = SoundPlayer(folder, self.bell)
        self._notifications = []
        self._current = "clock"
        self._page = None
        self._root_frame = None

        self.title("Digital Clock")
        scale = max(1.0, self.winfo_fpixels("1i") / 96)  # telas com alta densidade
        width = min(int(920 * scale), self.winfo_screenwidth() - 40)
        height = min(int(640 * scale), self.winfo_screenheight() - 80)
        self.geometry(f"{width}x{height}")
        self.minsize(min(width, int(820 * scale)), min(height, int(600 * scale)))
        self.protocol("WM_DELETE_WINDOW", self._quit)
        self.rebuild()
        self._tick_job = self.after(self.TICK_MS, self._tick)

    def rebuild(self):
        """(Re)constrói a interface; usado também ao trocar a aparência."""
        if self._root_frame:
            self._root_frame.destroy()
        palette = self.settings.palette
        self.configure(bg=palette["bg"])
        self._root_frame = tk.Frame(self, bg=palette["bg"])
        self._root_frame.pack(fill="both", expand=True)

        sidebar = tk.Frame(self._root_frame, bg=palette["card"], padx=10, pady=16)
        sidebar.pack(side="left", fill="y")
        tk.Label(sidebar, text="Digital Clock", bg=palette["card"],
                 fg=palette["accent"], font=("Segoe UI", 15, "bold")).pack(pady=(0, 16))
        self._menu = tk.Frame(sidebar, bg=palette["card"])
        self._menu.pack(fill="x")
        self._content = tk.Frame(self._root_frame, bg=palette["bg"], padx=16, pady=16)
        self._content.pack(side="left", fill="both", expand=True)
        self._page = None
        self.show(self._current)

    def show(self, key):
        self._current = key
        palette = self.settings.palette
        for child in self._menu.winfo_children():
            child.destroy()
        for name, label, _ in PAGES:
            RoundedButton(self._menu, label, lambda n=name: self.after_idle(self.show, n),
                          palette, primary=name == key, width=170).pack(pady=3)
        if self._page:
            self._page.destroy()
        page_class = next(cls for name, _, cls in PAGES if name == key)
        self._page = page_class(self._content, self)
        self._page.pack(fill="both", expand=True)

    def _tick(self):
        """Laço central: verifica alarmes/temporizador e atualiza a tela atual."""
        try:
            fired = self.alarms.due()
            for alarm in fired:
                self._notify("⏰ Alarme", f"{alarm.time_text} — {alarm.description}")
            if fired and isinstance(self._page, AlarmPage):
                self._page.render()
            if self.timer.poll():
                self._notify("⏳ Tempo esgotado",
                             f"O temporizador terminou às {dt.datetime.now():%H:%M}.")
            self._page.refresh()
        finally:
            # Mesmo com erro, o relógio continua funcionando.
            self._tick_job = self.after(self.TICK_MS, self._tick)

    def _notify(self, title, message):
        self._player.start()
        self.deiconify()
        self._notifications.append(
            Notification(self, title, message, self._on_dismiss))

    def _on_dismiss(self, notification):
        self._notifications.remove(notification)
        if not self._notifications:
            self._player.stop()

    def report_callback_exception(self, exc_type, value, traceback):
        """Erros inesperados em botões/eventos são registrados sem fechar o app."""
        sys.__excepthook__(exc_type, value, traceback)

    def _quit(self):
        if self.stopwatch.running or self.timer.state == "running":
            if not messagebox.askyesno(
                    "Sair", "Há uma contagem em andamento. Deseja sair?", parent=self):
                return
        self.after_cancel(self._tick_job)
        self._player.stop()
        self.destroy()


def enable_high_dpi():
    """Evita texto borrado no Windows com escala acima de 100%."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def main():
    enable_high_dpi()
    DigitalClockApp().mainloop()


if __name__ == "__main__":
    main()
