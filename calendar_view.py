"""Calendário mensal.

O arquivo não se chama calendar.py de propósito: esse nome encobriria o módulo
'calendar' da biblioteca padrão, usado aqui e internamente pelo próprio Python.
"""
import calendar
import datetime as dt
import tkinter as tk

from clock import MONTHS
from ui import Card, Page, RoundedButton


def shift_month(year, month, delta):
    """Avança ou volta meses, mantendo o resultado entre os anos 1 e 9999."""
    index = min(max(year * 12 + month - 1 + delta, 12), 9999 * 12 + 11)
    return index // 12, index % 12 + 1


class CalendarPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app, "Calendário")
        self._today = dt.date.today()
        self._year, self._month = self._today.year, self._today.month

        card = Card(self, self.palette)
        card.pack(fill="both", expand=True)
        header = tk.Frame(card, bg=card["bg"])
        header.pack(fill="x")
        RoundedButton(header, "◀", lambda: self._move(-1),
                      self.palette).pack(side="left")
        RoundedButton(header, "▶", lambda: self._move(1),
                      self.palette).pack(side="right")
        self._title = tk.Label(header, font=("Segoe UI", 16, "bold"), bg=header["bg"],
                               fg=self.palette["fg"])
        self._title.pack(expand=True)

        self._grid = tk.Frame(card, bg=card["bg"])
        self._grid.pack(fill="both", expand=True, pady=10)
        for column, name in enumerate(("Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb")):
            self._grid.columnconfigure(column, weight=1, uniform="day")
            tk.Label(self._grid, text=name, bg=card["bg"], fg=self.palette["muted"],
                     font=("Segoe UI", 10, "bold")).grid(row=0, column=column)
        # 6 semanas x 7 dias, criados uma vez e só atualizados depois.
        self._cells = []
        for row in range(1, 7):
            self._grid.rowconfigure(row, weight=1, uniform="week")
            for column in range(7):
                cell = tk.Label(self._grid, font=("Segoe UI", 12))
                cell.grid(row=row, column=column, sticky="nsew", padx=2, pady=2)
                self._cells.append(cell)
        RoundedButton(card, "Hoje", self._go_today, self.palette, small=True).pack()
        self._draw()

    def _move(self, delta):
        self._year, self._month = shift_month(self._year, self._month, delta)
        self._draw()

    def _go_today(self):
        self._year, self._month = self._today.year, self._today.month
        self._draw()

    def _draw(self):
        self._title.configure(
            text=f"{MONTHS[self._month - 1].capitalize()} de {self._year}")
        weeks = calendar.Calendar(firstweekday=6).monthdayscalendar(self._year,
                                                                    self._month)
        days = [day for week in weeks for day in week]
        days += [0] * (len(self._cells) - len(days))
        for cell, day in zip(self._cells, days):
            is_today = (day and dt.date(self._year, self._month, day) == self._today)
            background = (self.palette["accent"] if is_today else
                          self.palette["button"] if day else self.palette["card"])
            cell.configure(
                text=day or "", bg=background,
                fg=self.palette["on_accent" if is_today else "fg"],
                font=("Segoe UI", 12, "bold" if is_today else "normal"))

    def refresh(self):
        # Atualiza o destaque se o dia virar com o calendário aberto.
        if dt.date.today() != self._today:
            self._today = dt.date.today()
            self._draw()
