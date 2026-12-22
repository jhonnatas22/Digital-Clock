"""Alarmes: regras de disparo, persistência e tela."""
import datetime as dt
import tkinter as tk
import uuid

from settings import load_json, save_json
from ui import Card, NumberField, Page, RoundedButton


def next_occurrence(hour, minute, now):
    """Próximo instante estritamente futuro com essa hora e minuto."""
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return target if target > now else target + dt.timedelta(days=1)


class Alarm:
    """Um alarme configurado pelo usuário."""

    def __init__(self, hour, minute, description="", daily=False, active=True,
                 alarm_id=None, next_fire=None, now=None):
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError("Horário inválido.")
        self.hour = hour
        self.minute = minute
        self.description = description.strip() or "Alarme"
        self.daily = daily
        self.id = alarm_id or uuid.uuid4().hex
        self.active = active
        self.next_fire = next_fire
        if active and next_fire is None:
            self.next_fire = next_occurrence(hour, minute, now or dt.datetime.now())

    @property
    def time_text(self):
        return f"{self.hour:02d}:{self.minute:02d}"

    def set_active(self, active, now=None):
        self.active = active
        self.next_fire = (next_occurrence(self.hour, self.minute,
                                          now or dt.datetime.now()) if active else None)

    def check(self, now):
        """True uma única vez quando o horário chega; reagenda ou desativa."""
        if not self.active or now < self.next_fire:
            return False
        if self.daily:
            self.set_active(True, now)
        else:
            self.set_active(False)
        return True

    def to_dict(self):
        return {"id": self.id, "hour": self.hour, "minute": self.minute,
                "description": self.description, "daily": self.daily,
                "active": self.active}


class AlarmManager:
    """Coleção de alarmes salva em disco."""

    def __init__(self, path):
        self._path = path
        self._alarms = []
        stored = load_json(path, [])
        for item in stored if isinstance(stored, list) else []:
            try:
                self._alarms.append(Alarm(
                    item["hour"], item["minute"], item["description"],
                    item["daily"], item["active"], item["id"]))
            except (KeyError, TypeError, ValueError, AttributeError):
                print(f"Alarme ignorado (dados inválidos): {item!r}")

    @property
    def alarms(self):
        return sorted(self._alarms, key=lambda a: (a.hour, a.minute))

    def _save(self):
        save_json(self._path, [alarm.to_dict() for alarm in self._alarms])

    def add(self, alarm):
        self._alarms.append(alarm)
        self._save()

    def remove(self, alarm):
        self._alarms.remove(alarm)
        self._save()

    def toggle(self, alarm):
        alarm.set_active(not alarm.active)
        self._save()

    def due(self, now=None):
        """Alarmes que devem tocar agora."""
        now = now or dt.datetime.now()
        fired = [alarm for alarm in self._alarms if alarm.check(now)]
        if fired:
            self._save()
        return fired


class AlarmPage(Page):
    """Formulário de criação e lista de alarmes."""

    def __init__(self, master, app):
        super().__init__(master, app, "Alarmes")
        palette = self.palette
        self._manager = app.alarms
        now = dt.datetime.now()

        form = Card(self, palette)
        form.pack(fill="x")
        row = tk.Frame(form, bg=form["bg"])
        row.pack(fill="x")
        self._hour = NumberField(row, palette, "Hora", 23, now.hour)
        self._hour.pack(side="left")
        self._minute = NumberField(row, palette, "Minuto", 59, now.minute)
        self._minute.pack(side="left", padx=8)

        details = tk.Frame(row, bg=row["bg"])
        details.pack(side="left", fill="x", expand=True, padx=8)
        tk.Label(details, text="Descrição", bg=details["bg"], fg=palette["muted"],
                 font=("Segoe UI", 9)).pack(anchor="w")
        self._description = tk.Entry(details, font=("Segoe UI", 12), relief="flat",
                                     bg=palette["button"], fg=palette["fg"],
                                     insertbackground=palette["fg"])
        self._description.pack(fill="x", ipady=4)
        self._description.bind("<Return>", lambda _: self._add())
        self._daily = tk.BooleanVar()
        tk.Checkbutton(details, text="Repetir todos os dias", variable=self._daily,
                       bg=details["bg"], fg=palette["fg"], selectcolor=palette["bg"],
                       activebackground=details["bg"], activeforeground=palette["fg"],
                       highlightthickness=0).pack(anchor="w")
        RoundedButton(row, "+ Adicionar", self._add, palette,
                      primary=True).pack(side="right")
        self._message = tk.Label(form, bg=form["bg"], fg=palette["muted"],
                                 font=("Segoe UI", 9))
        self._message.pack(anchor="w")

        self._build_list()
        self.render()

    def _build_list(self):
        """Área rolável para qualquer quantidade de alarmes."""
        area = tk.Frame(self, bg=self["bg"])
        area.pack(fill="both", expand=True, pady=(10, 0))
        canvas = tk.Canvas(area, bg=self["bg"], highlightthickness=0, height=50)
        scrollbar = tk.Scrollbar(area, orient="vertical", command=canvas.yview)
        self._list = tk.Frame(canvas, bg=self["bg"])
        window = canvas.create_window(0, 0, window=self._list, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfigure(window, width=e.width))
        self._list.bind("<Configure>", lambda _: canvas.configure(
            scrollregion=canvas.bbox("all")))

        def scroll(event):
            if self._list.winfo_height() > canvas.winfo_height():
                up = event.num == 4 or event.delta > 0
                canvas.yview_scroll(-2 if up else 2, "units")

        def bind_wheel(_):
            for name in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                canvas.bind_all(name, scroll)

        def unbind_wheel(_):
            for name in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                canvas.unbind_all(name)

        area.bind("<Enter>", bind_wheel)
        area.bind("<Leave>", unbind_wheel)

    def _add(self):
        try:
            alarm = Alarm(self._hour.get(), self._minute.get(),
                          self._description.get(), self._daily.get())
        except ValueError as error:
            self._message.configure(text=str(error))
            return
        self._manager.add(alarm)
        self._description.delete(0, "end")
        day = "hoje" if alarm.next_fire.date() == dt.date.today() else "amanhã"
        self._message.configure(text=f"Alarme definido para {day} às {alarm.time_text}.")
        self.render()

    def render(self):
        for child in self._list.winfo_children():
            child.destroy()
        palette = self.palette
        if not self._manager.alarms:
            tk.Label(self._list, text="Nenhum alarme cadastrado.", bg=self["bg"],
                     fg=palette["muted"]).pack(pady=20)
        for alarm in self._manager.alarms:
            card = Card(self._list, palette)
            card.pack(fill="x", pady=3)
            tk.Label(card, text=alarm.time_text, bg=card["bg"],
                     fg=palette["accent"] if alarm.active else palette["muted"],
                     font=("Consolas", 22, "bold")).pack(side="left")
            RoundedButton(card, "Excluir", lambda a=alarm: self._change(
                self._manager.remove, a), palette, small=True).pack(side="right")
            RoundedButton(card, "Ativado" if alarm.active else "Desativado",
                          lambda a=alarm: self._change(self._manager.toggle, a),
                          palette, primary=alarm.active, small=True,
                          width=100).pack(side="right", padx=6)
            repeat = "diário" if alarm.daily else "uma vez"
            text = alarm.description
            if len(text) > 34:
                text = text[:33] + "…"
            tk.Label(card, text=f"{text}  ·  {repeat}", bg=card["bg"], fg=palette["fg"],
                     font=("Segoe UI", 11)).pack(side="left", padx=12)

    def _change(self, action, alarm):
        def apply():
            if alarm in self._manager.alarms:
                action(alarm)
                self.render()
        # Adia: a lista (e o botão clicado) será recriada.
        self.after_idle(apply)
