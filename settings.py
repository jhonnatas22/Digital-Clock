"""Preferências do usuário: persistência em disco, paleta de cores e tela de personalização."""
import json
import os
import tkinter as tk
from pathlib import Path
from tkinter import colorchooser

from ui import Card, Page, RoundedButton, contrast_ratio, mix

THEMES = {
    "dark": {"bg": "#0f172a", "fg": "#e2e8f0"},
    "light": {"bg": "#eef2f7", "fg": "#1e293b"},
}
DIGIT_COLORS = {
    "Ciano": "#22d3ee", "Verde": "#22c55e", "Âmbar": "#f59e0b",
    "Rosa": "#ec4899", "Violeta": "#8b5cf6", "Vermelho": "#ef4444",
}
BACKGROUNDS = {
    "Padrão": None, "Grafite": "#18181b", "Oceano": "#082f49",
    "Floresta": "#052e16", "Vinho": "#3b0a1e", "Areia": "#f5efe0",
}
FONT_SIZES = {"Pequeno": 48, "Médio": 68, "Grande": 90, "Enorme": 116}


def data_dir():
    """Pasta gravável do usuário (%APPDATA% no Windows)."""
    base = os.environ.get("APPDATA")
    return Path(base) / "DigitalClock" if base else Path.home() / ".digital_clock"


def load_json(path, default):
    """Lê um JSON; arquivo ausente ou corrompido devolve o valor padrão."""
    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)
    except (OSError, ValueError):
        return default


def save_json(path, data):
    """Grava de forma atômica para não corromper o arquivo. Retorna False se falhar."""
    path = Path(path)
    temp = path.with_suffix(".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(temp, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
        os.replace(temp, path)
        return True
    except OSError as error:
        print(f"Não foi possível salvar {path}: {error}")
        return False


def _is_color(value):
    if not (isinstance(value, str) and len(value) == 7 and value.startswith("#")):
        return False
    return all(char in "0123456789abcdefABCDEF" for char in value[1:])


class Settings:
    """Preferências validadas e salvas automaticamente."""

    DEFAULTS = {"theme": "dark", "digit_color": DIGIT_COLORS["Ciano"],
                "background": None, "font_size": "Grande", "use_24h": True}

    def __init__(self, path=None):
        self._path = Path(path) if path else data_dir() / "settings.json"
        self._values = dict(self.DEFAULTS)
        stored = load_json(self._path, {})
        if isinstance(stored, dict):
            for key, value in stored.items():
                if self._is_valid(key, value):
                    self._values[key] = value

    @staticmethod
    def _is_valid(key, value):
        checks = {
            "theme": lambda v: v in ("dark", "light"),
            "digit_color": _is_color,
            "background": lambda v: v is None or _is_color(v),
            "font_size": lambda v: v in ("Pequeno", "Médio", "Grande", "Enorme"),
            "use_24h": lambda v: isinstance(v, bool),
        }
        return key in checks and checks[key](value)

    def get(self, key):
        return self._values[key]

    def set(self, key, value):
        if not self._is_valid(key, value):
            raise ValueError(f"Valor inválido para {key}: {value!r}")
        self._values[key] = value
        save_json(self._path, self._values)

    @property
    def palette(self):
        """Cores derivadas do tema; o texto se ajusta a fundos personalizados."""
        theme = THEMES[self.get("theme")]
        bg = self.get("background") or theme["bg"]
        fg = theme["fg"]
        if contrast_ratio(bg, fg) < 4.5:
            fg = max((t["fg"] for t in THEMES.values()), key=lambda c: contrast_ratio(bg, c))
        card = mix(bg, fg, 0.06)
        digit = self.get("digit_color")
        # Garante que os números continuem legíveis sobre o cartão.
        for step in range(11):
            adjusted = mix(digit, fg, step / 10)
            if contrast_ratio(card, adjusted) >= 3:
                break
        return {"bg": bg, "fg": fg, "card": card, "button": mix(bg, fg, 0.14),
                "muted": mix(fg, bg, 0.30), "accent": adjusted,
                "on_accent": max(("#ffffff", "#0b1120"),
                                 key=lambda c: contrast_ratio(adjusted, c))}


class SettingsPage(Page):
    """Tela de personalização."""

    def __init__(self, master, app):
        super().__init__(master, app, "Personalização")
        self._settings = app.settings
        card = Card(self, self.palette)
        card.pack(fill="x")

        self._row(card, "Tema", [("☀ Claro", "light"), ("☾ Escuro", "dark")], "theme")
        self._row(card, "Cor dos números", list(DIGIT_COLORS.items()), "digit_color",
                  custom=True)
        self._row(card, "Plano de fundo", list(BACKGROUNDS.items()), "background",
                  custom=True)
        self._row(card, "Tamanho da fonte", [(n, n) for n in FONT_SIZES], "font_size")
        self._row(card, "Formato da hora", [("24 horas", True), ("12 horas", False)],
                  "use_24h")

    def _row(self, parent, title, options, key, custom=False):
        tk.Label(parent, text=title, bg=parent["bg"], fg=self.palette["fg"],
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(8, 3))
        row = tk.Frame(parent, bg=parent["bg"])
        row.pack(anchor="w")
        current = self._settings.get(key)
        buttons = [(label, lambda v=value: self._apply(key, v), value == current)
                   for label, value in options]
        if custom:
            known = [value for _, value in options]
            buttons.append(("Outra…", lambda: self._pick(key), current not in known))
        for label, command, selected in buttons:
            RoundedButton(row, label, command, self.palette,
                          primary=selected, small=True).pack(side="left", padx=(0, 6))

    def _pick(self, key):
        color = colorchooser.askcolor(parent=self, title="Escolha uma cor")[1]
        if color:
            self._apply(key, color)

    def _apply(self, key, value):
        self._settings.set(key, value)
        # Trocar o tema volta ao fundo padrão dele.
        if key == "theme":
            self._settings.set("background", None)
        # Adia a reconstrução para o botão terminar de tratar o clique.
        self.app.after_idle(self.app.rebuild)
