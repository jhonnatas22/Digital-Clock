"""Componentes visuais reutilizáveis: botão arredondado, cartão, campo numérico e página base."""
import tkinter as tk
from tkinter import font as tkfont


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def mix(first, second, amount):
    """Mistura duas cores '#rrggbb' (amount=0 devolve a primeira)."""
    pairs = zip(_rgb(first), _rgb(second))
    return "#" + "".join(f"{round(a + (b - a) * amount):02x}" for a, b in pairs)


def contrast_ratio(first, second):
    """Razão de contraste (WCAG) entre duas cores."""
    def luminance(color):
        channels = [c / 255 for c in _rgb(color)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                  for c in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


class RoundedButton(tk.Canvas):
    """Botão de cantos arredondados, com transição suave no hover e suporte a teclado."""

    STEPS = 6

    def __init__(self, master, text, command, palette, primary=False, small=False,
                 width=None):
        self._font = tkfont.Font(family="Segoe UI", size=10 if small else 11,
                                 weight="bold")
        pad_x = 10 if small else 18
        line = self._font.metrics("linespace")
        self._width = max(self._font.measure(text) + pad_x * 2, width or 0)
        self._height = line + (12 if small else 18)
        super().__init__(master, width=self._width, height=self._height, bg=master["bg"],
                         highlightthickness=0, cursor="hand2", takefocus=1)
        self._command = command
        self._palette = palette
        self._base = palette["accent" if primary else "button"]
        self._text_color = palette["on_accent" if primary else "fg"]
        self._hover = mix(self._base, self._text_color, 0.18)
        self._enabled = True
        self._level = 0
        self._target = 0
        self._job = None
        self._shape = self._rounded(1, 1, self._width - 1, self._height - 1, min(14, self._height // 2))
        self._label = self.create_text(self._width / 2, self._height / 2, text=text,
                                       font=self._font, fill=self._text_color)
        self.bind("<Enter>", lambda _: self._animate(self.STEPS))
        self.bind("<Leave>", lambda _: self._animate(0))
        self.bind("<FocusIn>", lambda _: self._animate(self.STEPS))
        self.bind("<FocusOut>", lambda _: self._animate(0))
        self.bind("<ButtonRelease-1>", self._click)
        self.bind("<Return>", lambda _: self.invoke())
        self.bind("<space>", lambda _: self.invoke())
        self._paint()

    def _rounded(self, x1, y1, x2, y2, r):
        # Pontos repetidos mantêm os lados retos; só os cantos são curvados.
        points = (x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1,
                  x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2,
                  x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2,
                  x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1)
        return self.create_polygon(points, smooth=True)

    def _paint(self):
        if self._enabled:
            fill = mix(self._base, self._hover, self._level / self.STEPS)
            text = self._text_color
        else:
            fill = mix(self._base, self["bg"], 0.6)
            text = mix(self._text_color, fill, 0.55)
        self.itemconfigure(self._shape, fill=fill)
        self.itemconfigure(self._label, fill=text)

    def _animate(self, target):
        self._target = target
        if self._job is None:
            self._step()

    def _step(self):
        self._job = None
        if self._level != self._target:
            self._level += 1 if self._target > self._level else -1
            self._paint()
            self._job = self.after(18, self._step)

    def _click(self, event):
        # Só dispara se o mouse for solto dentro do botão.
        if 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height():
            self.invoke()

    def invoke(self):
        if self._enabled:
            self._command()

    def set_enabled(self, enabled):
        self._enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self._paint()

    def destroy(self):
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        super().destroy()


class Card(tk.Frame):
    """Painel com cor de destaque em relação ao fundo."""

    def __init__(self, master, palette):
        super().__init__(master, bg=palette["card"], padx=18, pady=12)


class NumberField(tk.Frame):
    """Campo numérico com limite (spinbox) e legenda."""

    def __init__(self, master, palette, label, maximum, value=0):
        super().__init__(master, bg=master["bg"])
        self._maximum = maximum
        self.variable = tk.StringVar(value=f"{value:02d}")
        self._box = tk.Spinbox(
            self, from_=0, to=maximum, textvariable=self.variable, width=3, wrap=True,
            format="%02.0f", justify="center", font=("Consolas", 20),
            bg=palette["button"], fg=palette["fg"], insertbackground=palette["fg"],
            buttonbackground=palette["button"], relief="flat",
            disabledbackground=palette["button"], disabledforeground=palette["muted"])
        # O Tk zera o valor ao definir o intervalo; restaura o valor inicial.
        self.variable.set(f"{value:02d}")
        self._box.pack()
        tk.Label(self, text=label, bg=self["bg"], fg=palette["muted"],
                 font=("Segoe UI", 9)).pack()

    def set_enabled(self, enabled):
        self._box.configure(state="normal" if enabled else "disabled")

    def get(self):
        """Retorna o inteiro digitado ou lança ValueError com mensagem amigável."""
        text = self.variable.get().strip()
        if not text.isdecimal() or int(text) > self._maximum:
            raise ValueError(f"Digite um número entre 0 e {self._maximum}.")
        return int(text)


class Page(tk.Frame):
    """Base de todas as telas: título, paleta e atualização periódica."""

    def __init__(self, master, app, title=None):
        self.app = app
        self.palette = app.settings.palette
        super().__init__(master, bg=self.palette["bg"])
        if title:
            tk.Label(self, text=title, bg=self["bg"], fg=self.palette["fg"],
                     font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(0, 10))

    def refresh(self):
        """Sobrescrito pelas telas que mudam com o tempo."""
