"""Lexio - desktop UI for the TOEFL spelling trainer.

Reuses the existing logic (storage, importer, dictionary, choose_word,
mask_word). Run with:  python gui.py
Requires Tkinter (system package, e.g. 'sudo apt install python3-tk').
"""

import json
import os
from datetime import date, timedelta
import tkinter as tk
from tkinter import filedialog, font as tkfont

import storage
import importer
import dictionary
from main import choose_word, mask_word

HEAD_FONTS = ["Inter", "Poppins", "Montserrat", "Ubuntu", "Cantarell", "Segoe UI", "DejaVu Sans"]
BODY_FONTS = ["Inter", "Ubuntu", "Cantarell", "Open Sans", "Noto Sans", "Segoe UI", "DejaVu Sans"]
MONO_FONTS = ["JetBrains Mono", "Fira Code", "Cascadia Code", "DejaVu Sans Mono", "Consolas"]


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

    def header(self):
        p = self.pal
        bar = tk.Frame(self.container, bg=self.pal["surface"], height=58,
                       highlightthickness=1, highlightbackground=p["border"])
        bar.pack(fill="x")
        bar.pack_propagate(False)

        brand = tk.Frame(bar, bg=p["surface"])
        brand.pack(side="left", padx=18)
        logo = tk.Label(brand, text=" L ", bg=p["primary"], fg=p["on_primary"],
                        font=self.bold_font)
        logo.pack(side="left", pady=12)
        tk.Label(brand, text="  Lexio", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(side="left")

        right = tk.Frame(bar, bg=p["surface"])
        right.pack(side="right", padx=14)
        tk.Button(right, text=("Night" if self.theme == "light" else "Day"),
                  command=self.toggle_theme, font=self.sub_font, relief="flat", bd=0,
                  bg=p["tile"], fg=p["text"], padx=12, pady=6, cursor="hand2").pack(side="right", padx=(8, 0))
        tk.Button(right, text=f"@ {self.profile}", command=self.show_profile,
                  font=self.sub_font, relief="flat", bd=0, bg=p["tile"], fg=p["text"],
                  padx=12, pady=6, cursor="hand2").pack(side="right")

        nav = tk.Frame(self.container, bg=p["bg"])
        nav.pack(fill="x", pady=(12, 0), padx=18)
        for label, view in [("Home", "dashboard"), ("Practice", "quiz"),
                            ("Progress", "progress"), ("Add word", "add"),
                            ("Import", "import")]:
            active = getattr(self, "view", "dashboard") == view
            bg = p["primary"] if active else p["tile"]
            fg = p["on_primary"] if active else p["text"]
            hover = p["primary_hover"] if active else p["tile_hover"]
            RoundedButton(nav, label, lambda v=view: self.go(v), self.sub_font,
                          bg=bg, fg=fg, hover_bg=hover, radius=15,
                          padx=15, pady=8).pack(side="left", padx=(0, 7))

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
        self.show_dashboard()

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
                          "attempts_left": 3, "hint_shown": False,
                          "index": self.quiz["index"] + 1, "done": False})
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
        body = tk.Frame(self.container, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=18, pady=14)
        card = self.card(body)
        card.pack(fill="both", expand=True)

        top = tk.Frame(card, bg=p["surface"])
        top.pack(fill="x", padx=20, pady=(18, 0))
        tk.Label(top, text=f"Question {q['index']} of {q['total']}", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(side="left")
        self.hearts = tk.Frame(top, bg=p["surface"])
        self.hearts.pack(side="right")
        self._draw_hearts()

        tk.Label(card, text="complete the word", bg=p["surface"], fg=p["muted"],
                 font=self.sub_font).pack(pady=(18, 8))

        self.tiles = tk.Frame(card, bg=p["surface"])
        self.tiles.pack(pady=8)
        self.entries = []
        for ch in q["masked"]:
            if ch == "_":
                e = tk.Entry(self.tiles, width=2, font=self.tile_font, justify="center",
                             bg=p["surface"], fg=p["primary"], insertbackground=p["primary"],
                             relief="flat", highlightthickness=2, highlightbackground=p["border"],
                             highlightcolor=p["primary"])
                e.pack(side="left", padx=4, ipady=6)
                e.bind("<KeyRelease>", self._on_type)
                e.bind("<Return>", lambda ev: self._check())
                self.entries.append(e)
            else:
                tk.Label(self.tiles, text=ch, width=2, font=self.tile_font,
                         bg=p["tile"], fg=p["text"]).pack(side="left", padx=4, ipady=8)
        if self.entries:
            self.entries[0].focus()

        self.feedback = tk.Label(card, text="", bg=p["surface"], fg=p["muted"], font=self.bold_font)
        self.feedback.pack(pady=(14, 2))
        self.hint = tk.Label(card, text="", bg=p["surface"], fg=p["muted"], font=self.sub_font,
                             wraplength=520, justify="center")
        self.hint.pack(pady=(0, 8))

        actions = tk.Frame(card, bg=p["surface"])
        actions.pack(pady=14)
        self.check_btn = self.btn(actions, "Check", self._check)
        self.check_btn.pack(side="left", padx=4)
        self.next_btn = self.btn(actions, "Next", self._next_question, kind="ghost")
        if not q.get("done"):
            self.next_btn.pack_forget()

    def _draw_hearts(self):
        for w in self.hearts.winfo_children():
            w.destroy()
        for i in range(3):
            color = self.pal["danger"] if i < self.quiz["attempts_left"] else self.pal["border"]
            tk.Label(self.hearts, text="●", bg=self.pal["surface"], fg=color,
                     font=self.body_font).pack(side="left", padx=2)

    def _on_type(self, event):
        e = event.widget
        val = "".join(c for c in e.get() if c.isalpha()).lower()[:1]
        e.delete(0, "end")
        e.insert(0, val)
        if val and e in self.entries:
            i = self.entries.index(e)
            if i < len(self.entries) - 1:
                self.entries[i + 1].focus()

    def _build_guess(self):
        gi = 0
        out = []
        for ch in self.quiz["masked"]:
            if ch == "_":
                out.append(self.entries[gi].get().strip().lower() or " ")
                gi += 1
            else:
                out.append(ch)
        return "".join(out)

    def _check(self):
        q = self.quiz
        if q.get("done"):
            return
        rec = self.data["words"][q["word"]]
        guess = self._build_guess()
        if " " in guess:
            self.feedback.configure(text="Fill every blank first", fg=self.pal["muted"])
            return
        rec["attempts"] += 1
        if guess == q["word"]:
            self.data["stats"]["correct_answers"] += 1
            self.quiz["correct"] += 1
            self._today()["correct"] += 1
            rec["remaining"] -= 1
            msg = "Correct ✓"
            if rec["remaining"] <= 0:
                if q["word"] not in self.data["stats"]["mastered_words"]:
                    self.data["stats"]["mastered_words"].append(q["word"])
                del self.data["words"][q["word"]]
                msg = f"Mastered “{q['word']}” 🎉"
            self.feedback.configure(text=msg, fg=self.pal["success"])
            self._finish()
        else:
            rec["wrong"] += 1
            q["attempts_left"] -= 1
            self._draw_hearts()
            if not q["hint_shown"] and rec.get("meaning"):
                self.hint.configure(text="Hint: " + rec["meaning"])
                q["hint_shown"] = True
            if q["attempts_left"] <= 0:
                self.data["stats"]["wrong_answers"] += 1
                self.feedback.configure(text=f"The word was: {q['word']}", fg=self.pal["danger"])
                self._finish()
            else:
                self.feedback.configure(text=f"Not quite - {q['attempts_left']} left", fg=self.pal["danger"])
        self.save()

    def _finish(self):
        self.quiz["done"] = True
        for e in self.entries:
            e.configure(state="disabled")
        self.check_btn.pack_forget()
        last = self.quiz["index"] >= self.quiz["total"] or not self.data["words"]
        self.next_btn.configure(text="See results" if last else "Next")
        self.next_btn.pack(side="left", padx=4)
        self.next_btn.focus()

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


if __name__ == "__main__":
    App().mainloop()
