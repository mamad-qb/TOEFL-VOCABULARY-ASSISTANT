"""Lexio - desktop UI for the TOEFL spelling trainer.

Reuses the existing logic (storage, importer, dictionary, choose_word,
mask_word). Run with:  python gui.py
Requires Tkinter (system package, e.g. 'sudo apt install python3-tk').
"""

import json
import os
import random
import time
from datetime import date, timedelta
import tkinter as tk
from tkinter import filedialog, font as tkfont

import storage
import importer
import dictionary
import games_data as gdata
from main import choose_word, mask_word

GAME_ROUNDS = 6

HEAD_FONTS = ["Inter", "Poppins", "Montserrat", "Ubuntu", "Cantarell", "Segoe UI", "DejaVu Sans"]
BODY_FONTS = ["Inter", "Ubuntu", "Cantarell", "Open Sans", "Noto Sans", "Segoe UI", "DejaVu Sans"]
MONO_FONTS = ["JetBrains Mono", "Fira Code", "Cascadia Code", "DejaVu Sans Mono", "Consolas"]

TYPING_REMOVE_AFTER = 3   # type a saved mistake correctly this many times to clear it


def pick_font(root, prefs, size, weight="normal"):
    available = set(tkfont.families(root))
    for fam in prefs:
        if fam in available:
            return tkfont.Font(family=fam, size=size, weight=weight)
    return tkfont.Font(size=size, weight=weight)


class RoundedButton(tk.Canvas):
    """A flat button with soft (rounded) edges, drawn on a canvas."""

    def __init__(self, parent, text, command, font, bg, fg, hover_bg,
                 radius=16, padx=18, pady=9):
        super().__init__(parent, highlightthickness=0, bd=0,
                         bg=parent.cget("bg"), cursor="hand2")
        self.command = command
        self._bg, self._hover = bg, hover_bg
        w = font.measure(text) + padx * 2
        h = font.metrics("linespace") + pady * 2
        self.configure(width=w, height=h)
        self._shape = self._round_rect(1, 1, w - 1, h - 1, radius, fill=bg, outline=bg)
        self.create_text(w / 2, h / 2, text=text, fill=fg, font=font)
        self.bind("<Button-1>", lambda e: self.command and self.command())
        self.bind("<Enter>", lambda e: self.itemconfig(self._shape, fill=self._hover, outline=self._hover))
        self.bind("<Leave>", lambda e: self.itemconfig(self._shape, fill=self._bg, outline=self._bg))

    def _round_rect(self, x1, y1, x2, y2, r, **kw):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
               x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.create_polygon(pts, smooth=True, **kw)

SETTINGS = os.path.join(storage.DATA_DIR, "settings.json")

PALETTES = {
    "light": {
        "bg": "#f4f6fc", "surface": "#ffffff", "tile": "#eef0fa", "tile_hover": "#e2e6f6",
        "text": "#14162b", "muted": "#5d6486",
        "primary": "#6366f1", "primary_hover": "#5457e6", "on_primary": "#ffffff",
        "accent": "#f59e0b", "success": "#0e9f6e", "danger": "#e23b3b",
        "border": "#e1e4f1",
    },
    "dark": {
        "bg": "#0a0c18", "surface": "#141828", "tile": "#1c2138", "tile_hover": "#262c49",
        "text": "#edeffb", "muted": "#9aa1c6",
        "primary": "#818cf8", "primary_hover": "#9098fb", "on_primary": "#0a0c18",
        "accent": "#fbbf24", "success": "#34d399", "danger": "#f87171",
        "border": "#262b46",
    },
}


def load_settings():
    try:
        with open(SETTINGS) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"theme": "light"}


def save_settings(s):
    os.makedirs(storage.DATA_DIR, exist_ok=True)
    with open(SETTINGS, "w") as f:
        json.dump(s, f)


def weight_of(r):
    return (1 + r["wrong"]) / (1 + r["attempts"]) * 100 + (1 + r["wrong"]) * r["remaining"]


def error_rate(r):
    return 0 if r["attempts"] == 0 else r["wrong"] / r["attempts"]


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Lexio - TOEFL Spelling Trainer")
        self.geometry("760x620")
        self.minsize(640, 540)

        self.settings = load_settings()
        self.theme = self.settings.get("theme", "light")
        self.profile = None
        self.data = None
        self.quiz = None
        self.typing = None
        self.typing_widget = None
        self._blink_id = None

        self.h_font = pick_font(self, HEAD_FONTS, 22, "bold")
        self.sub_font = pick_font(self, BODY_FONTS, 11)
        self.body_font = pick_font(self, BODY_FONTS, 12)
        self.bold_font = pick_font(self, BODY_FONTS, 12, "bold")
        self.tile_font = pick_font(self, MONO_FONTS, 22, "bold")
        self.num_font = pick_font(self, HEAD_FONTS, 27, "bold")

        self.container = tk.Frame(self)
        self.container.pack(fill="both", expand=True)

        self.show_profile()

    # ---------- palette helpers ----------
    @property
    def pal(self):
        return PALETTES[self.theme]

    def toggle_theme(self):
        self.theme = "dark" if self.theme == "light" else "light"
        self.settings["theme"] = self.theme
        save_settings(self.settings)
        self.rerender()

    def rerender(self):
        if self.profile is None:
            self.show_profile()
        elif self.view == "quiz":
            self._rerender_quiz()
        elif self.view == "typing_run":
            self._typing_render()
        elif self.view == "typing_result":
            self.show_typing()
        elif self.view == "game_setup":
            self._show_difficulty(self.game["key"])
        elif self.view == "game_play":
            self._render_game()
        elif self.view == "game_over":
            self._render_game_over()
        else:
            getattr(self, "show_" + self.view)()

    def _rerender_quiz(self):
        if not self.quiz:
            self._quiz_setup()
        elif self.quiz.get("phase") == "summary":
            self._show_summary()
        else:
            self._render_question()

    def clear(self):
        for seq in ("<Key>", "<Return>", "<Left>", "<Right>", "<BackSpace>"):
            self.unbind(seq)
        if self._blink_id:
            self.after_cancel(self._blink_id)
            self._blink_id = None
        self.typing_widget = None
        for w in self.container.winfo_children():
            w.destroy()
        self.configure(bg=self.pal["bg"])
        self.container.configure(bg=self.pal["bg"])

    # ---------- reusable widgets ----------
    def btn(self, parent, text, command, kind="primary"):
        p = self.pal
        if kind == "primary":
            bg, fg = p["primary"], p["on_primary"]
        else:
            bg, fg = p["tile"], p["text"]
        b = tk.Button(parent, text=text, command=command, font=self.bold_font,
                      bg=bg, fg=fg, activebackground=bg, activeforeground=fg,
                      relief="flat", bd=0, padx=18, pady=9, cursor="hand2")
        return b

    def card(self, parent):
        return tk.Frame(parent, bg=self.pal["surface"], highlightthickness=1,
                        highlightbackground=self.pal["border"])

    def _topbar(self, items=()):
        """Top bar with a hub-linked brand, optional nav pills, theme + profile."""
        p = self.pal
        bar = tk.Frame(self.container, bg=p["surface"], height=58,
                       highlightthickness=1, highlightbackground=p["border"])
        bar.pack(fill="x")
        bar.pack_propagate(False)

        brand = tk.Frame(bar, bg=p["surface"])
        brand.pack(side="left", padx=18)
        logo = tk.Label(brand, text=" L ", bg=p["primary"], fg=p["on_primary"],
                        font=self.bold_font, cursor="hand2")
        logo.pack(side="left", pady=12)
        name = tk.Label(brand, text="  Lexio", bg=p["surface"], fg=p["text"],
                        font=self.bold_font, cursor="hand2")
        name.pack(side="left")
        for wdg in (logo, name):
            wdg.bind("<Button-1>", lambda e: self.show_hub())

        right = tk.Frame(bar, bg=p["surface"])
        right.pack(side="right", padx=14)
        tk.Button(right, text=("Night" if self.theme == "light" else "Day"),
                  command=self.toggle_theme, font=self.sub_font, relief="flat", bd=0,
                  bg=p["tile"], fg=p["text"], padx=12, pady=6, cursor="hand2").pack(side="right", padx=(8, 0))
        tk.Button(right, text=f"@ {self.profile}", command=self.show_profile,
                  font=self.sub_font, relief="flat", bd=0, bg=p["tile"], fg=p["text"],
                  padx=12, pady=6, cursor="hand2").pack(side="right")

        if items:
            nav = tk.Frame(self.container, bg=p["bg"])
            nav.pack(fill="x", pady=(12, 0), padx=18)
            for label, command, active in items:
                bg = p["primary"] if active else p["tile"]
                fg = p["on_primary"] if active else p["text"]
                hover = p["primary_hover"] if active else p["tile_hover"]
                RoundedButton(nav, label, command, self.sub_font,
                              bg=bg, fg=fg, hover_bg=hover, radius=15,
                              padx=15, pady=8).pack(side="left", padx=(0, 7))

    def header(self):
        v = getattr(self, "view", "dashboard")
        items = [(label, (lambda vw=view: self.go(vw)), v == view)
                 for label, view in [("Home", "dashboard"), ("Practice", "quiz"),
                                     ("Progress", "progress"), ("Add word", "add"),
                                     ("Import", "import")]]
        self._topbar(items)

    # ---------- hub (module picker) ----------
    def show_hub(self):
        self.view = "hub"
        self.quiz = None
        self.clear()
        self._topbar()
        p = self.pal
        wrap = tk.Frame(self.container, bg=p["bg"])
        wrap.pack(fill="both", expand=True, padx=18, pady=20)
        tk.Label(wrap, text=f"Welcome, {self.profile}", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(anchor="w")
        tk.Label(wrap, text="Choose what you'd like to practice.", bg=p["bg"],
                 fg=p["muted"], font=self.sub_font).pack(anchor="w", pady=(2, 18))
        cards = tk.Frame(wrap, bg=p["bg"])
        cards.pack(fill="both", expand=True)
        cards.columnconfigure((0, 1), weight=1, uniform="hub")
        cards.rowconfigure((0, 1), weight=1, uniform="hub")
        specs = [
            ("Aa", "TOEFL Speller", "Fill-in-the-blank spelling drill with smart repetition and progress charts.", self.show_dashboard),
            ("[ ]", "Typing Trainer", "Type along a passage to build speed; mistyped words are saved until mastered.", self.show_typing),
            ("★", "Word Games", "Four fun games for TOEFL vocabulary, collocations and connectors.", self.show_games),
            ("✦", "Coming soon", "A fourth module - to be designed.", None),
        ]
        for i, (icon, title, desc, cmd) in enumerate(specs):
            self._hub_card(cards, icon, title, desc, cmd, i // 2, i % 2)

    def _hub_card(self, parent, icon, title, desc, command, row, col):
        p = self.pal
        enabled = command is not None
        c = tk.Frame(parent, bg=p["surface"], highlightthickness=1,
                     highlightbackground=p["border"])
        c.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
        badge = tk.Label(c, text=f" {icon} ", bg=p["primary"] if enabled else p["tile"],
                         fg=p["on_primary"] if enabled else p["muted"], font=self.bold_font)
        badge.pack(anchor="w", padx=18, pady=(18, 8))
        tk.Label(c, text=title, bg=p["surface"], fg=p["text"] if enabled else p["muted"],
                 font=self.bold_font).pack(anchor="w", padx=18)
        tk.Label(c, text=desc, bg=p["surface"], fg=p["muted"], font=self.sub_font,
                 wraplength=300, justify="left").pack(anchor="w", padx=18, pady=(6, 12))
        if enabled:
            self.btn(c, "Open", command).pack(anchor="w", padx=18, pady=(0, 16))
        else:
            tk.Label(c, text="soon", bg=p["surface"], fg=p["muted"],
                     font=self.sub_font).pack(anchor="w", padx=18, pady=(0, 18))

    def go(self, view):
        self.quiz = None
        getattr(self, "show_" + view)()

    # ---------- profile screen ----------
    def show_profile(self):
        self.view = "profile"
        self.clear()
        p = self.pal
        wrap = tk.Frame(self.container, bg=p["bg"])
        wrap.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(wrap, text="Who's studying?", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(pady=(0, 4))
        tk.Label(wrap, text="Each profile keeps its own words and progress.",
                 bg=p["bg"], fg=p["muted"], font=self.sub_font).pack(pady=(0, 18))

        existing = storage.list_users()
        if existing:
            row = tk.Frame(wrap, bg=p["bg"])
            row.pack(pady=(0, 14))
            for name in existing:
                self.btn(row, name, lambda n=name: self.select_profile(n),
                         kind="ghost").pack(side="left", padx=4)

        entry = tk.Entry(wrap, font=self.body_font, justify="center",
                         bg=p["surface"], fg=p["text"], insertbackground=p["text"],
                         relief="flat", highlightthickness=1, highlightbackground=p["border"],
                         highlightcolor=p["primary"])
        entry.pack(ipady=8, fill="x")
        entry.focus()

        def create():
            name = entry.get().strip().lower()
            if name:
                self.select_profile(name)

        entry.bind("<Return>", lambda e: create())
        self.btn(wrap, "Start studying", create).pack(pady=14, fill="x")

    def select_profile(self, name):
        self.profile = name
        self.data = storage.load_user(name)
        self.data.setdefault("words", {})
        self.data.setdefault("stats", storage.new_user_stats())
        self.data.setdefault("typing", {"mistakes": {}})
        self.show_hub()

    def save(self):
        storage.save_user(self.profile, self.data)

    # ---------- dashboard ----------
    def show_dashboard(self):
        self.view = "dashboard"
        self.clear()
        self.header()
        p = self.pal
        words, stats = self.data["words"], self.data["stats"]

        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)

        hero = tk.Frame(body, bg=p["primary"])
        hero.pack(fill="x")
        tk.Label(hero, text="Spell your way to a higher score", bg=p["primary"],
                 fg=p["on_primary"], font=self.h_font).pack(anchor="w", padx=20, pady=(18, 2))
        tk.Label(hero, text="Practice the words you miss most - until they stick.",
                 bg=p["primary"], fg=p["on_primary"], font=self.sub_font).pack(anchor="w", padx=20)
        self.btn(hero, "Start practice", lambda: self.go("quiz")).pack(anchor="w", padx=20, pady=16)

        in_prog = len(words)
        mastered = len(stats["mastered_words"])
        acc = round(stats["correct_answers"] / stats["total_questions"] * 100) if stats["total_questions"] else 0
        cells = [(str(in_prog), "In progress"), (str(mastered), "Mastered"),
                 (f"{acc}%", "Accuracy"), (str(stats["total_questions"]), "Answered")]
        srow = tk.Frame(body, bg=p["bg"])
        srow.pack(fill="x", pady=14)
        for num, label in cells:
            c = self.card(srow)
            c.pack(side="left", expand=True, fill="both", padx=4)
            tk.Label(c, text=num, bg=p["surface"], fg=p["text"], font=self.num_font).pack(anchor="w", padx=16, pady=(12, 0))
            tk.Label(c, text=label, bg=p["surface"], fg=p["muted"], font=self.sub_font).pack(anchor="w", padx=16, pady=(0, 12))

        lists = tk.Frame(body, bg=p["bg"])
        lists.pack(fill="both", expand=True)
        up = sorted(words.items(), key=lambda kv: weight_of(kv[1]), reverse=True)[:6]
        weak = sorted([kv for kv in words.items() if kv[1]["attempts"] > 0],
                      key=lambda kv: error_rate(kv[1]), reverse=True)[:6]
        self._list_card(lists, "Up next", [(w, "study", p["success"]) for w, _ in up],
                        "No words yet - add some or import a CSV.").pack(side="left", fill="both", expand=True, padx=(0, 6))
        self._list_card(lists, "Weakest words",
                        [(w, f"{round(error_rate(r)*100)}%  {r['wrong']}/{r['attempts']}", p["danger"]) for w, r in weak],
                        "Practice to reveal your weak spots.").pack(side="left", fill="both", expand=True, padx=(6, 0))

    def _list_card(self, parent, title, rows, empty):
        p = self.pal
        c = self.card(parent)
        tk.Label(c, text=title, bg=p["surface"], fg=p["text"], font=self.bold_font).pack(anchor="w", padx=16, pady=(14, 8))
        if not rows:
            tk.Label(c, text=empty, bg=p["surface"], fg=p["muted"], font=self.sub_font,
                     wraplength=280, justify="left").pack(anchor="w", padx=16, pady=(0, 14))
        for word, tag, color in rows:
            r = tk.Frame(c, bg=p["surface"])
            r.pack(fill="x", padx=16, pady=3)
            tk.Label(r, text=word, bg=p["surface"], fg=p["text"], font=self.body_font).pack(side="left")
            tk.Label(r, text=tag, bg=p["surface"], fg=color, font=self.sub_font).pack(side="right")
        tk.Frame(c, bg=p["surface"], height=8).pack()
        return c

    # ---------- progress chart ----------
    def show_progress(self):
        self.view = "progress"
        self.clear()
        self.header()
        p = self.pal
        stats = self.data["stats"]
        hist = stats.get("history", {})

        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)

        # summary cards
        active_days = sum(1 for v in hist.values() if v["questions"] > 0)
        acc = round(stats["correct_answers"] / stats["total_questions"] * 100) if stats["total_questions"] else 0
        best = max((v["questions"] for v in hist.values()), default=0)
        srow = tk.Frame(body, bg=p["bg"])
        srow.pack(fill="x", pady=(0, 14))
        for num, label in [(str(active_days), "Active days"), (f"{acc}%", "Overall accuracy"),
                           (str(best), "Best day (words)")]:
            c = self.card(srow)
            c.pack(side="left", expand=True, fill="both", padx=4)
            tk.Label(c, text=num, bg=p["surface"], fg=p["text"], font=self.num_font).pack(anchor="w", padx=16, pady=(12, 0))
            tk.Label(c, text=label, bg=p["surface"], fg=p["muted"], font=self.sub_font).pack(anchor="w", padx=16, pady=(0, 12))

        chart = self.card(body)
        chart.pack(fill="both", expand=True)
        head = tk.Frame(chart, bg=p["surface"])
        head.pack(fill="x", padx=18, pady=(16, 0))
        tk.Label(head, text="Last 14 days", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(side="left")
        legend = tk.Frame(head, bg=p["surface"])
        legend.pack(side="right")
        tk.Label(legend, text="■ words", bg=p["surface"], fg=p["primary"], font=self.sub_font).pack(side="left", padx=(0, 10))
        tk.Label(legend, text="● success %", bg=p["surface"], fg=p["accent"], font=self.sub_font).pack(side="left")

        days = [date.today() - timedelta(days=i) for i in range(13, -1, -1)]
        series = [(d, hist.get(d.isoformat(), {"questions": 0, "correct": 0})) for d in days]

        canvas = tk.Canvas(chart, bg=p["surface"], highlightthickness=0, height=300)
        canvas.pack(fill="both", expand=True, padx=12, pady=12)
        canvas.bind("<Configure>", lambda e: self._draw_chart(canvas, series))

    def _draw_chart(self, canvas, series):
        p = self.pal
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w < 10:
            return
        ml, mr, mt, mb = 38, 40, 14, 34
        plot_w, plot_h = w - ml - mr, h - mt - mb
        x0, y0 = ml, mt

        if not any(v["questions"] for _, v in series):
            canvas.create_text(w / 2, h / 2, text="No practice yet - take a quiz to see your progress",
                               fill=p["muted"], font=self.sub_font)
            return

        max_q = max(max((v["questions"] for _, v in series), default=1), 1)

        # horizontal gridlines + percent axis (right) and question axis (left)
        for frac in (0, 0.5, 1.0):
            gy = y0 + plot_h * (1 - frac)
            canvas.create_line(x0, gy, x0 + plot_w, gy, fill=p["border"])
            canvas.create_text(x0 - 8, gy, text=str(round(max_q * frac)), fill=p["muted"],
                               font=self.sub_font, anchor="e")
            canvas.create_text(x0 + plot_w + 8, gy, text=f"{int(frac * 100)}%", fill=p["accent"],
                               font=self.sub_font, anchor="w")

        n = len(series)
        slot = plot_w / n
        bw = slot * 0.5
        points = []
        for i, (d, v) in enumerate(series):
            cx = x0 + slot * (i + 0.5)
            # usage bar
            bh = plot_h * (v["questions"] / max_q)
            if bh > 0:
                canvas.create_rectangle(cx - bw / 2, y0 + plot_h - bh, cx + bw / 2, y0 + plot_h,
                                        fill=p["primary"], outline=p["primary"])
            # success-rate point (0-100%)
            if v["questions"]:
                rate = v["correct"] / v["questions"]
                points.append((cx, y0 + plot_h * (1 - rate)))
            # x labels (day-of-month), every other to avoid crowding
            if i % 2 == 0:
                canvas.create_text(cx, y0 + plot_h + 14, text=d.strftime("%d"),
                                   fill=p["muted"], font=self.sub_font)

        if len(points) > 1:
            flat = [c for pt in points for c in pt]
            canvas.create_line(*flat, fill=p["accent"], width=2, smooth=True)
        for cx, cy in points:
            canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=p["accent"], outline=p["surface"])

    # ---------- quiz ----------
    def show_quiz(self):
        self.view = "quiz"
        if not self.data["words"]:
            self._simple_screen("Practice", "No words yet. Add a word or import a CSV to begin.")
            return
        if not self.quiz:
            self._quiz_setup()
        elif self.quiz.get("phase") == "summary":
            self._show_summary()
        else:
            self._render_question()

    def _quiz_setup(self):
        self.view = "quiz"
        self.clear()
        self.header()
        p = self.pal
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="x")
        tk.Label(c, text="Practice session", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", padx=20, pady=(18, 6))
        tk.Label(c, text="How many words would you like to practice?",
                 bg=p["surface"], fg=p["muted"], font=self.sub_font).pack(anchor="w", padx=20)
        count_e = tk.Entry(c, font=self.body_font, bg=p["tile"], fg=p["text"],
                           insertbackground=p["text"], relief="flat", highlightthickness=1,
                           highlightbackground=p["border"], highlightcolor=p["primary"])
        count_e.insert(0, "10")
        count_e.pack(fill="x", padx=20, ipady=7, pady=(8, 14))
        count_e.focus()
        count_e.select_range(0, "end")

        def begin():
            try:
                total = int(count_e.get())
            except ValueError:
                total = 10
            self.start_quiz(max(1, total))

        count_e.bind("<Return>", lambda e: begin())
        self.btn(c, "Start practice", begin).pack(anchor="w", padx=20, pady=(0, 18))

    def start_quiz(self, total):
        self.data["stats"]["total_runs"] += 1
        self.quiz = {"index": 0, "total": total, "correct": 0, "phase": "question"}
        self.save()
        self._next_question()

    def _next_question(self):
        words = self.data["words"]
        if self.quiz["index"] >= self.quiz["total"] or not words:
            self._show_summary()
            return
        word = choose_word(words)
        self.quiz.update({"word": word, "masked": mask_word(word),
                          "pos": 0, "correct_pos": set(), "errors": 0,
                          "hint_shown": False, "index": self.quiz["index"] + 1,
                          "done": False})
        self.data["stats"]["total_questions"] += 1
        self._today()["questions"] += 1
        self.save()
        self._render_question()

    def _today(self):
        """Return (and create) today's {questions, correct} history bucket."""
        return self.data["stats"].setdefault("history", {}).setdefault(
            date.today().isoformat(), {"questions": 0, "correct": 0})

    def _render_question(self):
        self.clear()
        self.header()
        p = self.pal
        q = self.quiz
        word = q["word"]
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        card = self.card(body)
        card.pack(fill="both", expand=True)

        top = tk.Frame(card, bg=p["surface"])
        top.pack(fill="x", padx=20, pady=(18, 0))
        tk.Label(top, text=f"Question {q['index']} of {q['total']}", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(side="left")

        tk.Label(card, text="type the whole word - blanks (_) are the letters to recall",
                 bg=p["surface"], fg=p["muted"], font=self.sub_font).pack(pady=(16, 10))

        self.cells_frame = tk.Frame(card, bg=p["surface"])
        self.cells_frame.pack(pady=6)
        self.cells = []
        for _ in range(len(word)):
            cell = tk.Label(self.cells_frame, width=2, font=self.tile_font,
                            bg=p["surface"], fg=p["muted"])
            cell.pack(side="left", padx=4, ipady=8)
            self.cells.append(cell)
        self._paint_cells()

        self.feedback = tk.Label(card, text="", bg=p["surface"], fg=p["muted"], font=self.bold_font)
        self.feedback.pack(pady=(16, 2))
        self.hint = tk.Label(card, text="", bg=p["surface"], fg=p["muted"], font=self.sub_font,
                             wraplength=520, justify="center")
        self.hint.pack(pady=(0, 8))

        actions = tk.Frame(card, bg=p["surface"])
        actions.pack(pady=14)
        self.next_btn = self.btn(actions, "Next", self._next_question)
        if q.get("done"):
            self.next_btn.pack()
        else:
            self.next_btn.pack_forget()

        self.bind("<Key>", self._on_quiz_key)
        self.bind("<Return>", self._quiz_enter)
        self.bind("<Left>", lambda e: self._move_cursor(-1))
        self.bind("<Right>", lambda e: self._move_cursor(1))
        self.bind("<BackSpace>", lambda e: self._quiz_backspace())

    def _revealed(self, i):
        return self.quiz["masked"][i] != "_"

    def _paint_cells(self):
        if not getattr(self, "cells", None):
            return
        q = self.quiz
        word = q["word"]
        p = self.pal
        for i, cell in enumerate(self.cells):
            if i in q["correct_pos"]:
                cell.config(text=word[i], bg=p["tile"], fg=p["text"])
            elif self._revealed(i):
                cell.config(text=word[i], bg=p["surface"], fg=p["muted"])
            else:
                cell.config(text="_", bg=p["surface"], fg=p["border"])
        pos = q["pos"]
        if pos < len(word) and not q.get("done"):
            base = word[pos] if (self._revealed(pos) or pos in q["correct_pos"]) else "_"
            self.cells[pos].config(text=base, bg=p["primary"], fg=p["on_primary"])

    def _move_cursor(self, delta):
        if self.quiz.get("done"):
            return "break"
        self.quiz["pos"] = max(0, min(len(self.quiz["word"]) - 1, self.quiz["pos"] + delta))
        self._paint_cells()
        return "break"

    def _quiz_backspace(self):
        q = self.quiz
        if q.get("done"):
            return "break"
        if q["pos"] > 0:
            q["pos"] -= 1
        q["correct_pos"].discard(q["pos"])
        self._paint_cells()
        return "break"

    def _on_quiz_key(self, event):
        if self.view != "quiz" or self.quiz.get("done"):
            return "break"
        ch = event.char
        if not ch or len(ch) != 1 or not ch.isalpha():
            return "break"
        q = self.quiz
        word = q["word"]
        pos = q["pos"]
        if pos >= len(word):
            return "break"
        if ch.lower() == word[pos].lower():
            q["correct_pos"].add(pos)
            self._flash_cell(pos, self.pal["success"])
            nxt = pos + 1
            while nxt < len(word) and nxt in q["correct_pos"]:
                nxt += 1
            q["pos"] = nxt
            self._paint_cells()
            if len(q["correct_pos"]) >= len(word):
                self._complete_word()
        else:
            q["errors"] += 1
            self._flash_cell(pos, self.pal["danger"])
            rec = self.data["words"].get(word)
            if not q["hint_shown"] and rec and rec.get("meaning"):
                self.hint.configure(text="Hint: " + rec["meaning"])
                q["hint_shown"] = True
        return "break"

    def _flash_cell(self, i, color):
        if i >= len(self.cells):
            return
        try:
            self.cells[i].config(bg=color, fg="#ffffff")
        except tk.TclError:
            return
        self.after(150, self._paint_cells)

    def _complete_word(self):
        q = self.quiz
        word = q["word"]
        clean = q["errors"] == 0
        rec = self.data["words"].get(word)
        if rec is not None:
            rec["attempts"] += 1
            if clean:
                rec["remaining"] -= 1
            else:
                rec["wrong"] += 1
        if clean:
            self.data["stats"]["correct_answers"] += 1
            self.quiz["correct"] += 1
            self._today()["correct"] += 1
            msg = "Correct ✓"
        else:
            self.data["stats"]["wrong_answers"] += 1
            msg = f"Got it - {q['errors']} slip(s)"
        if rec is not None and rec["remaining"] <= 0:
            if word not in self.data["stats"]["mastered_words"]:
                self.data["stats"]["mastered_words"].append(word)
            del self.data["words"][word]
            msg = f"Mastered “{word}” 🎉"
        q["done"] = True
        self.feedback.configure(text=msg, fg=self.pal["success"] if clean else self.pal["accent"])
        self._paint_cells()
        last = q["index"] >= q["total"] or not self.data["words"]
        self.next_btn.configure(text="See results" if last else "Next")
        self.next_btn.pack()
        self.next_btn.focus()
        self.save()

    def _quiz_enter(self, event=None):
        if self.quiz and self.quiz.get("done"):
            self._next_question()
        return "break"

    def _show_summary(self):
        self.view = "quiz"
        self.quiz["phase"] = "summary"
        self.clear()
        self.header()
        p = self.pal
        asked = self.quiz["index"]
        correct = self.quiz["correct"]
        acc = round(correct / asked * 100) if asked else 0
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="both", expand=True)
        inner = tk.Frame(c, bg=p["surface"])
        inner.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(inner, text="Practice complete 🎉", bg=p["surface"], fg=p["text"],
                 font=self.h_font).pack(pady=(0, 8))
        tk.Label(inner, text=f"You spelled {correct} of {asked} correctly  ({acc}%)",
                 bg=p["surface"], fg=p["muted"], font=self.body_font).pack(pady=(0, 18))
        row = tk.Frame(inner, bg=p["surface"])
        row.pack()
        self.btn(row, "Practice again", lambda: self.go("quiz")).pack(side="left", padx=4)
        self.btn(row, "Home", self.show_dashboard, kind="ghost").pack(side="left", padx=4)

    # ---------- add word ----------
    def show_add(self):
        self.view = "add"
        self.clear()
        self.header()
        p = self.pal
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="x")
        tk.Label(c, text="Add a word", bg=p["surface"], fg=p["text"], font=self.bold_font).pack(anchor="w", padx=20, pady=(18, 10))

        tk.Label(c, text="Word", bg=p["surface"], fg=p["muted"], font=self.sub_font).pack(anchor="w", padx=20)
        word_e = tk.Entry(c, font=self.body_font, bg=p["tile"], fg=p["text"], insertbackground=p["text"],
                          relief="flat", highlightthickness=1, highlightbackground=p["border"], highlightcolor=p["primary"])
        word_e.pack(fill="x", padx=20, ipady=7, pady=(2, 12))
        word_e.focus()

        tk.Label(c, text="Repetitions to master", bg=p["surface"], fg=p["muted"], font=self.sub_font).pack(anchor="w", padx=20)
        rep_e = tk.Entry(c, font=self.body_font, bg=p["tile"], fg=p["text"], insertbackground=p["text"],
                         relief="flat", highlightthickness=1, highlightbackground=p["border"], highlightcolor=p["primary"])
        rep_e.insert(0, "5")
        rep_e.pack(fill="x", padx=20, ipady=7, pady=(2, 14))

        result = tk.Label(c, text="", bg=p["surface"], fg=p["muted"], font=self.sub_font, wraplength=560, justify="left")
        result.pack(anchor="w", padx=20, pady=(0, 12))

        def add():
            word = word_e.get().strip().lower()
            if not word:
                result.configure(text="Type a word first.", fg=self.pal["danger"])
                return
            if word in self.data["words"]:
                result.configure(text=f"“{word}” is already in your list.", fg=self.pal["danger"])
                return
            try:
                rep = int(rep_e.get())
            except ValueError:
                rep = 5
            result.configure(text="Looking up meaning...", fg=self.pal["muted"])
            self.update_idletasks()
            meaning = dictionary.lookup(word)
            self.data["words"][word] = importer.new_word(rep, meaning)
            self.save()
            word_e.delete(0, "end")
            result.configure(text=(f"Added. meaning: {meaning}" if meaning
                                   else "Added (no meaning found / offline)."),
                             fg=self.pal["text"])

        self.btn(c, "Add & fetch meaning", add).pack(anchor="w", padx=20, pady=(0, 18))

    # ---------- import ----------
    def show_import(self):
        self.view = "import"
        self.clear()
        self.header()
        p = self.pal
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="x")
        tk.Label(c, text="Import vocabulary", bg=p["surface"], fg=p["text"], font=self.bold_font).pack(anchor="w", padx=20, pady=(18, 6))
        tk.Label(c, text="CSV or Excel (.xlsx). Columns: word (required), repetition, meaning. "
                          "Existing words are skipped, so progress is never reset.",
                 bg=p["surface"], fg=p["muted"], font=self.sub_font, wraplength=560, justify="left").pack(anchor="w", padx=20)
        result = tk.Label(c, text="", bg=p["surface"], fg=p["muted"], font=self.sub_font, wraplength=560, justify="left")
        result.pack(anchor="w", padx=20, pady=12)

        def pick():
            path = filedialog.askopenfilename(filetypes=[("Vocab files", "*.csv *.xlsx"), ("All files", "*.*")])
            if not path:
                return
            try:
                incoming = importer.import_words(path)
            except (FileNotFoundError, ValueError, RuntimeError) as err:
                result.configure(text=f"Import failed: {err}", fg=self.pal["danger"])
                return
            added = 0
            for w, rec in incoming.items():
                if w in self.data["words"]:
                    continue
                self.data["words"][w] = rec
                added += 1
            self.save()
            result.configure(text=f"Imported {added} new words "
                                  f"({len(incoming) - added} already existed).", fg=self.pal["success"])

        self.btn(c, "Choose file...", pick).pack(anchor="w", padx=20, pady=(0, 18))

    # ---------- misc ----------
    def _simple_screen(self, view_title, message):
        self.clear()
        self.header()
        p = self.pal
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="both", expand=True)
        tk.Label(c, text=message, bg=p["surface"], fg=p["text"], font=self.bold_font,
                 wraplength=520).place(relx=0.5, rely=0.5, anchor="center")

    # ---------- Part 2: typing trainer ----------
    def _typing_nav(self):
        return [("New text", self.show_typing, self.view in ("typing", "typing_run", "typing_result")),
                ("My mistakes", self.show_typing_mistakes, self.view == "typing_mistakes")]

    def show_typing(self):
        self.view = "typing"
        self.quiz = None
        self.clear()
        self._topbar(self._typing_nav())
        p = self.pal
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="both", expand=True)
        tk.Label(c, text="Typing trainer", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", padx=20, pady=(18, 4))
        tk.Label(c, text="Paste or type a passage, then retype it exactly. The cursor moves only "
                         "when you press the right key; words you mistype are saved to your list.",
                 bg=p["surface"], fg=p["muted"], font=self.sub_font,
                 wraplength=560, justify="left").pack(anchor="w", padx=20)
        entry = tk.Text(c, height=8, wrap="word", font=self.body_font, bg=p["tile"],
                        fg=p["text"], insertbackground=p["text"], relief="flat", padx=12, pady=10,
                        highlightthickness=1, highlightbackground=p["border"], highlightcolor=p["primary"])
        entry.pack(fill="both", expand=True, padx=20, pady=12)
        entry.focus()

        def start():
            text = " ".join(entry.get("1.0", "end").split())
            if len(text) >= 2:
                self._typing_start(text)

        self.btn(c, "Start typing", start).pack(anchor="w", padx=20, pady=(0, 18))

    def _typing_start(self, text):
        self.typing = {"text": text, "pos": 0, "errors": 0, "typed": 0, "start": None,
                       "word_start": 0, "word_error": False, "session_added": set()}
        self._typing_render()

    def _typing_render(self):
        self.view = "typing_run"
        self.clear()
        self._topbar(self._typing_nav())
        p = self.pal
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="both", expand=True)
        self.typing_stats = tk.Label(c, text="0 WPM · 100% · start typing",
                                     bg=p["surface"], fg=p["muted"], font=self.sub_font)
        self.typing_stats.pack(anchor="w", padx=20, pady=(16, 8))
        big = pick_font(self, BODY_FONTS, 16)
        txt = tk.Text(c, wrap="word", font=big, bg=p["surface"], fg=p["muted"],
                      relief="flat", padx=16, pady=14, highlightthickness=0, cursor="arrow")
        txt.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        txt.insert("1.0", self.typing["text"])
        txt.tag_configure("done", foreground=p["text"])
        txt.tag_configure("cursor", background=p["primary"], foreground=p["on_primary"])
        txt.tag_configure("bad", background=p["danger"], foreground="#ffffff")
        txt.config(state="disabled")
        self.typing_widget = txt
        self._typing_update_tags()
        self.bind("<Key>", self._on_typing_key)
        self._blink(True)

    def _blink(self, on):
        if self.view != "typing_run" or not self.typing_widget:
            return
        p = self.pal
        try:
            self.typing_widget.tag_configure(
                "cursor", background=(p["primary"] if on else p["surface"]),
                foreground=(p["on_primary"] if on else p["muted"]))
        except tk.TclError:
            return
        self._blink_id = self.after(530, lambda: self._blink(not on))

    def _typing_update_tags(self):
        t = self.typing_widget
        pos, n = self.typing["pos"], len(self.typing["text"])
        t.tag_remove("done", "1.0", "end")
        t.tag_remove("cursor", "1.0", "end")
        if pos > 0:
            t.tag_add("done", "1.0", f"1.0+{pos}c")
        if pos < n:
            t.tag_add("cursor", f"1.0+{pos}c", f"1.0+{pos + 1}c")

    def _on_typing_key(self, event):
        if self.view != "typing_run":
            return
        ch = event.char
        if not ch or len(ch) != 1 or ord(ch) < 32:
            return "break"
        T = self.typing
        text, pos = T["text"], T["pos"]
        if pos >= len(text):
            return "break"
        if T["start"] is None:
            T["start"] = time.time()
        T["typed"] += 1
        target = text[pos]
        if ch == target:
            T["pos"] = pos + 1
            self._typing_update_tags()
            if target == " ":
                self._record_word(text[T["word_start"]:pos])
                T["word_start"] = T["pos"]
                T["word_error"] = False
            if T["pos"] >= len(text):
                if target != " ":
                    self._record_word(text[T["word_start"]:])
                self._typing_finish()
                return "break"
        else:
            T["errors"] += 1
            T["word_error"] = True
            self._flash_bad(pos)
        self._update_typing_stats()
        return "break"

    def _flash_bad(self, pos):
        t = self.typing_widget
        try:
            t.tag_add("bad", f"1.0+{pos}c", f"1.0+{pos + 1}c")
        except tk.TclError:
            return

        def clear_bad():
            try:
                t.tag_remove("bad", f"1.0+{pos}c", f"1.0+{pos + 1}c")
            except tk.TclError:
                pass

        self.after(160, clear_bad)

    def _record_word(self, word):
        w = "".join(c for c in word.strip().lower() if c.isalpha() or c in "'-").strip("'-")
        if not w:
            return
        mistakes = self.data["typing"]["mistakes"]
        if self.typing["word_error"]:
            rec = mistakes.setdefault(w, {"correct": 0, "misses": 0})
            rec["misses"] = rec.get("misses", 0) + 1
            rec["correct"] = 0
            self.typing["session_added"].add(w)
        elif w in mistakes:
            mistakes[w]["correct"] = mistakes[w].get("correct", 0) + 1
            if mistakes[w]["correct"] >= TYPING_REMOVE_AFTER:
                del mistakes[w]
        self.save()

    def _metrics(self):
        T = self.typing
        elapsed = (time.time() - T["start"]) if T["start"] else 0
        wpm = round((T["pos"] / 5) / (elapsed / 60)) if elapsed > 0 else 0
        acc = round((T["typed"] - T["errors"]) / T["typed"] * 100) if T["typed"] else 100
        return wpm, acc, elapsed

    def _update_typing_stats(self):
        wpm, acc, _ = self._metrics()
        if self.typing_stats:
            self.typing_stats.configure(text=f"{wpm} WPM · {acc}% accuracy")

    def _typing_finish(self):
        self.unbind("<Key>")
        wpm, acc, elapsed = self._metrics()
        self.save()
        self.view = "typing_result"
        self.clear()
        self._topbar(self._typing_nav())
        p = self.pal
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="both", expand=True)
        inner = tk.Frame(c, bg=p["surface"])
        inner.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(inner, text="Nice typing!", bg=p["surface"], fg=p["text"],
                 font=self.h_font).pack(pady=(0, 12))
        row = tk.Frame(inner, bg=p["surface"])
        row.pack(pady=(0, 16))
        for num, label in [(str(wpm), "WPM"), (f"{acc}%", "accuracy"), (f"{int(elapsed)}s", "time")]:
            cell = tk.Frame(row, bg=p["surface"])
            cell.pack(side="left", padx=18)
            tk.Label(cell, text=num, bg=p["surface"], fg=p["text"], font=self.num_font).pack()
            tk.Label(cell, text=label, bg=p["surface"], fg=p["muted"], font=self.sub_font).pack()
        added = sorted(self.typing["session_added"])
        msg = ("No new mistakes - great!" if not added
               else "Saved to your mistakes: " + ", ".join(added[:8]) + (" ..." if len(added) > 8 else ""))
        tk.Label(inner, text=msg, bg=p["surface"], fg=p["muted"], font=self.sub_font,
                 wraplength=460, justify="center").pack(pady=(0, 16))
        brow = tk.Frame(inner, bg=p["surface"])
        brow.pack()
        self.btn(brow, "New text", self.show_typing).pack(side="left", padx=4)
        self.btn(brow, "My mistakes", self.show_typing_mistakes, kind="ghost").pack(side="left", padx=4)

    def show_typing_mistakes(self):
        self.view = "typing_mistakes"
        self.quiz = None
        self.clear()
        self._topbar(self._typing_nav())
        p = self.pal
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="both", expand=True)
        tk.Label(c, text="Words you mistype", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", padx=20, pady=(18, 4))
        tk.Label(c, text=f"Type a word correctly {TYPING_REMOVE_AFTER} times (in any text) to clear it.",
                 bg=p["surface"], fg=p["muted"], font=self.sub_font).pack(anchor="w", padx=20, pady=(0, 10))
        mistakes = self.data["typing"]["mistakes"]
        if not mistakes:
            tk.Label(c, text="No mistakes yet - your typing is clean!", bg=p["surface"],
                     fg=p["muted"], font=self.sub_font).pack(anchor="w", padx=20, pady=10)
            return
        listf = tk.Frame(c, bg=p["surface"])
        listf.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        for w, rec in sorted(mistakes.items()):
            r = tk.Frame(listf, bg=p["surface"])
            r.pack(fill="x", pady=3)
            tk.Label(r, text=w, bg=p["surface"], fg=p["text"], font=self.body_font).pack(side="left")
            tk.Label(r, text=f"{rec.get('correct', 0)}/{TYPING_REMOVE_AFTER} cleared",
                     bg=p["surface"], fg=p["accent"], font=self.sub_font).pack(side="right")


    # ---------- Part 3: word games ----------
    GAMES = [
        ("collocation", "Collocation Constellation", "Pick the words that pair with a target word."),
        ("paraphrase", "Paraphrase Duel", "Match the academic word to its meaning."),
        ("bridge", "Bridge the Idea", "Choose the connector that links two sentences."),
        ("define", "Define & Defend", "Describe a word without using it."),
    ]

    def _games_nav(self):
        return [("Games", self.show_games, self.view in ("games", "game_setup", "game_play", "game_over"))]

    def show_games(self):
        self.view = "games"
        self.quiz = None
        self.clear()
        self._topbar(self._games_nav())
        p = self.pal
        wrap = tk.Frame(self.container, bg=p["bg"])
        wrap.pack(fill="both", expand=True, padx=18, pady=16)
        tk.Label(wrap, text="Word Games", bg=p["bg"], fg=p["text"], font=self.h_font).pack(anchor="w")
        tk.Label(wrap, text="Learn and activate TOEFL vocabulary while having fun.",
                 bg=p["bg"], fg=p["muted"], font=self.sub_font).pack(anchor="w", pady=(2, 16))
        grid = tk.Frame(wrap, bg=p["bg"])
        grid.pack(fill="both", expand=True)
        grid.columnconfigure((0, 1), weight=1, uniform="g")
        grid.rowconfigure((0, 1), weight=1, uniform="g")
        for i, (key, title, desc) in enumerate(self.GAMES):
            c = tk.Frame(grid, bg=p["surface"], highlightthickness=1, highlightbackground=p["border"])
            c.grid(row=i // 2, column=i % 2, sticky="nsew", padx=6, pady=6)
            tk.Label(c, text=title, bg=p["surface"], fg=p["text"], font=self.bold_font).pack(anchor="w", padx=18, pady=(18, 4))
            tk.Label(c, text=desc, bg=p["surface"], fg=p["muted"], font=self.sub_font,
                     wraplength=300, justify="left").pack(anchor="w", padx=18)
            self.btn(c, "Play", lambda k=key: self._show_difficulty(k)).pack(anchor="w", padx=18, pady=16)

    def _show_difficulty(self, key):
        self.view = "game_setup"
        self.game = {"key": key}
        self.clear()
        self._topbar(self._games_nav())
        p = self.pal
        title = next(t for k, t, _ in self.GAMES if k == key)
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="both", expand=True)
        tk.Label(c, text=title, bg=p["surface"], fg=p["text"], font=self.h_font).pack(pady=(28, 4))
        tk.Label(c, text="Choose a difficulty", bg=p["surface"], fg=p["muted"],
                 font=self.sub_font).pack(pady=(0, 18))
        row = tk.Frame(c, bg=p["surface"])
        row.pack()
        for level in ("easy", "medium", "hard", "random"):
            kind = "primary" if level != "random" else "ghost"
            self.btn(row, level.capitalize(), lambda lv=level: self.start_game(key, lv),
                     kind=kind).pack(side="left", padx=5)

    def start_game(self, key, difficulty):
        if key in ("collocation", "bridge"):
            src = gdata.COLLOCATIONS if key == "collocation" else gdata.BRIDGES
            pool = gdata.by_difficulty(src, difficulty)[:]
            random.shuffle(pool)
        else:
            pool = gdata.pick_words(difficulty, GAME_ROUNDS)
        self.game = {"key": key, "difficulty": difficulty, "round": 0,
                     "total": min(GAME_ROUNDS, len(pool)) or 1, "score": 0, "pool": pool}
        self.view = "game_play"
        self._next_round()

    def _next_round(self):
        g = self.game
        if g["round"] >= g["total"] or g["round"] >= len(g["pool"]):
            self._render_game_over()
            return
        item = g["pool"][g["round"]]
        g["data"] = self._build_round(g["key"], item, g["difficulty"])
        g["answered"] = False
        g["round"] += 1
        self._render_game()

    def _build_round(self, key, item, diff):
        if key == "collocation":
            chips = item["good"] + item["bad"]
            random.shuffle(chips)
            return {"word": item["word"], "good": set(item["good"]), "chips": chips, "selected": set()}
        if key == "bridge":
            opts = item["options"][:]
            random.shuffle(opts)
            return {"a": item["a"], "b": item["b"], "answer": item["answer"], "options": opts}
        if key == "paraphrase":
            answer = item["word"]
            distractors = [w["word"] for w in gdata.pick_words(diff, 8) if w["word"] != answer][:3]
            opts = distractors + [answer]
            random.shuffle(opts)
            return {"definition": item["definition"], "answer": answer, "options": opts}
        # define
        return {"word": item["word"], "definition": item["definition"], "pos": item.get("pos", "")}

    def _render_game(self):
        g = self.game
        self.clear()
        self._topbar(self._games_nav())
        p = self.pal
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        card = self.card(body)
        card.pack(fill="both", expand=True)
        top = tk.Frame(card, bg=p["surface"])
        top.pack(fill="x", padx=20, pady=(16, 0))
        tk.Label(top, text=f"Round {g['round']} of {g['total']}", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(side="left")
        tk.Label(top, text=f"Score {g['score']}", bg=p["surface"], fg=p["primary"],
                 font=self.bold_font).pack(side="right")

        content = tk.Frame(card, bg=p["surface"])
        content.pack(fill="both", expand=True, padx=20, pady=10)
        getattr(self, "_render_" + g["key"])(content)

        self.game_feedback = tk.Label(card, text="", bg=p["surface"], fg=p["muted"],
                                      font=self.bold_font, wraplength=560)
        self.game_feedback.pack(pady=(4, 2))
        self.game_next = self.btn(card, "Next", self._next_round)
        if g.get("answered"):
            self.game_next.pack(pady=(4, 14))
        else:
            self.game_next.pack_forget()
        self.bind("<Return>", lambda e: self._next_round() if self.game.get("answered") else None)

    def _after_answer(self, text, color):
        g = self.game
        g["answered"] = True
        self.game_feedback.configure(text=text, fg=color)
        self.game_next.configure(text="See results" if g["round"] >= g["total"] else "Next")
        self.game_next.pack(pady=(4, 14))
        self.game_next.focus()

    def _option_button(self, parent, text, command):
        p = self.pal
        return tk.Button(parent, text=text, command=command, font=self.body_font,
                         bg=p["tile"], fg=p["text"], activebackground=p["tile_hover"],
                         relief="flat", bd=0, padx=16, pady=10, cursor="hand2", wraplength=260)

    # --- Collocation Constellation ---
    def _render_collocation(self, frame):
        p = self.pal
        d = self.game["data"]
        tk.Label(frame, text=d["word"], bg=p["surface"], fg=p["primary"],
                 font=self.h_font).pack(pady=(10, 2))
        tk.Label(frame, text="click every word that naturally goes with it",
                 bg=p["surface"], fg=p["muted"], font=self.sub_font).pack(pady=(0, 14))
        chips = tk.Frame(frame, bg=p["surface"])
        chips.pack()
        self.coll_chips = {}
        for i, w in enumerate(d["chips"]):
            lab = tk.Label(chips, text=w, bg=p["tile"], fg=p["text"], font=self.body_font,
                           padx=14, pady=8, cursor="hand2")
            lab.grid(row=i // 4, column=i % 4, padx=6, pady=6)
            lab.bind("<Button-1>", lambda e, word=w: self._coll_toggle(word))
            self.coll_chips[w] = lab
        self.btn(frame, "Check", self._coll_check).pack(pady=16)

    def _coll_toggle(self, word):
        g = self.game
        if g.get("answered"):
            return
        sel = g["data"]["selected"]
        p = self.pal
        if word in sel:
            sel.discard(word)
            self.coll_chips[word].config(bg=p["tile"], fg=p["text"])
        else:
            sel.add(word)
            self.coll_chips[word].config(bg=p["primary"], fg=p["on_primary"])

    def _coll_check(self):
        g = self.game
        if g.get("answered"):
            return
        d = g["data"]
        p = self.pal
        correct = d["selected"] & d["good"]
        for w, lab in self.coll_chips.items():
            if w in d["good"]:
                lab.config(bg=p["success"], fg="#ffffff")
            elif w in d["selected"]:
                lab.config(bg=p["danger"], fg="#ffffff")
        g["score"] += len(correct)
        wrong = len(d["selected"] - d["good"])
        self._after_answer(f"{len(correct)}/{len(d['good'])} collocations"
                           + (f"  ·  {wrong} wrong" if wrong else ""),
                           p["success"] if not wrong and len(correct) == len(d["good"]) else p["accent"])

    # --- Paraphrase Duel ---
    def _render_paraphrase(self, frame):
        p = self.pal
        d = self.game["data"]
        tk.Label(frame, text="Which word means:", bg=p["surface"], fg=p["muted"],
                 font=self.sub_font).pack(pady=(8, 4))
        tk.Label(frame, text=d["definition"], bg=p["surface"], fg=p["text"], font=self.bold_font,
                 wraplength=520, justify="center").pack(pady=(0, 16))
        self.opt_btns = {}
        for w in d["options"]:
            b = self._option_button(frame, w, lambda word=w: self._para_answer(word))
            b.pack(fill="x", pady=4)
            self.opt_btns[w] = b

    def _para_answer(self, choice):
        g = self.game
        if g.get("answered"):
            return
        d = g["data"]
        p = self.pal
        self.opt_btns[d["answer"]].config(bg=p["success"], fg="#ffffff")
        if choice == d["answer"]:
            g["score"] += 1
            self._after_answer("Correct!", p["success"])
        else:
            self.opt_btns[choice].config(bg=p["danger"], fg="#ffffff")
            self._after_answer(f"It was: {d['answer']}", p["danger"])

    # --- Bridge the Idea ---
    def _render_bridge(self, frame):
        p = self.pal
        d = self.game["data"]
        tk.Label(frame, text=d["a"], bg=p["surface"], fg=p["text"], font=self.body_font,
                 wraplength=520, justify="left").pack(anchor="w", pady=(8, 6))
        tk.Label(frame, text=d["b"], bg=p["surface"], fg=p["muted"], font=self.body_font,
                 wraplength=520, justify="left").pack(anchor="w", pady=(0, 14))
        self.opt_btns = {}
        row = tk.Frame(frame, bg=p["surface"])
        row.pack()
        for i, w in enumerate(d["options"]):
            b = self._option_button(row, w, lambda word=w: self._bridge_answer(word))
            b.grid(row=i // 2, column=i % 2, padx=5, pady=5, sticky="ew")
            self.opt_btns[w] = b

    def _bridge_answer(self, choice):
        g = self.game
        if g.get("answered"):
            return
        d = g["data"]
        p = self.pal
        self.opt_btns[d["answer"]].config(bg=p["success"], fg="#ffffff")
        if choice == d["answer"]:
            g["score"] += 1
            self._after_answer(f"Correct!  {d['a']} {d['answer'].lower()}, {d['b'].replace('___ ', '')}", p["success"])
        else:
            self.opt_btns[choice].config(bg=p["danger"], fg="#ffffff")
            self._after_answer(f"It was: {d['answer']}", p["danger"])

    # --- Define & Defend ---
    def _render_define(self, frame):
        p = self.pal
        d = self.game["data"]
        tk.Label(frame, text="Describe this word without using it:", bg=p["surface"],
                 fg=p["muted"], font=self.sub_font).pack(pady=(8, 4))
        tk.Label(frame, text=d["word"], bg=p["surface"], fg=p["primary"],
                 font=self.h_font).pack(pady=(0, 12))
        self.define_entry = tk.Text(frame, height=3, wrap="word", font=self.body_font,
                                    bg=p["tile"], fg=p["text"], insertbackground=p["text"],
                                    relief="flat", padx=12, pady=10, highlightthickness=1,
                                    highlightbackground=p["border"], highlightcolor=p["primary"])
        self.define_entry.pack(fill="x")
        self.define_entry.focus()
        self.btn(frame, "Submit", self._define_submit).pack(pady=12)

    def _define_submit(self):
        g = self.game
        if g.get("answered"):
            return
        d = g["data"]
        p = self.pal
        text = self.define_entry.get("1.0", "end").strip().lower()
        word = d["word"].lower()
        stem = word[:5]
        if word in text or (len(stem) >= 4 and stem in text):
            self.game_feedback.configure(text="You used the word (or its root)! Try another way.", fg=p["danger"])
            return
        if len(text.split()) < 5:
            self.game_feedback.configure(text="Add a bit more detail (at least 5 words).", fg=p["muted"])
            return
        g["score"] += 1
        self.define_entry.config(state="disabled")
        self._after_answer(f"Nice circumlocution! Dictionary: {d['definition']}", p["success"])

    def _render_game_over(self):
        self.view = "game_over"
        self.clear()
        self._topbar(self._games_nav())
        p = self.pal
        g = self.game
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        c = self.card(body)
        c.pack(fill="both", expand=True)
        inner = tk.Frame(c, bg=p["surface"])
        inner.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(inner, text="Game over 🎉", bg=p["surface"], fg=p["text"], font=self.h_font).pack(pady=(0, 8))
        tk.Label(inner, text=f"Score: {g['score']}  ·  {g['round']} rounds  ·  {g['difficulty']}",
                 bg=p["surface"], fg=p["muted"], font=self.body_font).pack(pady=(0, 18))
        row = tk.Frame(inner, bg=p["surface"])
        row.pack()
        self.btn(row, "Play again", lambda: self.start_game(g["key"], g["difficulty"])).pack(side="left", padx=4)
        self.btn(row, "Games menu", self.show_games, kind="ghost").pack(side="left", padx=4)


if __name__ == "__main__":
    App().mainloop()
