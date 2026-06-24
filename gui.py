"""Lexio — TOEFL Vocabulary Assistant.

Run with:  python gui.py
Requires:  python3-tk  (sudo apt install python3-tk)
"""

import csv
import json
import os
import random
import threading
import time
from datetime import date, timedelta
import tkinter as tk
from tkinter import filedialog, font as tkfont

import storage
import importer
import dictionary
import games_data as gdata
from main import choose_word, mask_word

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
GAME_ROUNDS = 6
TYPING_REMOVE_AFTER = 3

HEAD_FONTS  = ["Inter", "Poppins", "Montserrat", "Ubuntu", "Cantarell", "Segoe UI", "DejaVu Sans"]
BODY_FONTS  = ["Inter", "Ubuntu", "Cantarell", "Open Sans", "Noto Sans", "Segoe UI", "DejaVu Sans"]
MONO_FONTS  = ["JetBrains Mono", "Fira Code", "Cascadia Code", "DejaVu Sans Mono", "Consolas"]

XP_LEVELS = [0, 200, 500, 900, 1500, 2300, 3300, 4500, 6000, 8000, 10500]

XP_MCQ_CORRECT      = 8
XP_SPELL_CORRECT    = 12
XP_WORD_MASTERED    = 25
XP_MISSION_DONE     = 30

MISSION_DEFS = [
    ("learn_words",    "Learn 30 Words",      30, "MCQ correct answers today"),
    ("type_words",     "Type 250 Words",       250,"Typing words today"),
]

BADGE_DEFS = [
    ("first_word",   "First Word",     "Add your first vocabulary word",              lambda s, w: len(w) >= 1),
    ("ten_words",    "Word Hoarder",   "Have 10+ words in your list",                 lambda s, w: len(w) >= 10),
    ("first_master", "Mastermind",     "Master your first word",                      lambda s, w: len(s.get("mastered_words", [])) >= 1),
    ("ten_master",   "Polyglot",       "Master 10+ words",                            lambda s, w: len(s.get("mastered_words", [])) >= 10),
    ("xp_500",       "XP Hunter",      "Earn 500 XP",                                 lambda s, w: s.get("xp", 0) >= 500),
    ("xp_2000",      "XP Warrior",     "Earn 2000 XP",                                lambda s, w: s.get("xp", 0) >= 2000),
    ("streak_3",     "Consistent",     "Maintain a 3-day study streak",               lambda s, w: _streak_from_hist(s) >= 3),
    ("streak_7",     "Dedicated",      "Maintain a 7-day study streak",               lambda s, w: _streak_from_hist(s) >= 7),

    ("speed_demon",  "Speed Demon",    "Type at 60+ WPM",                             lambda s, w: s.get("best_wpm", 0) >= 60),
]

SETTINGS_PATH = os.path.join(storage.DATA_DIR, "settings.json")

DARK = {
    "bg":         "#0B1020",
    "surface":    "#0E1528",
    "card":       "#111827",
    "card2":      "#141D35",
    "border":     "#1A2540",
    "text":       "#F1F5F9",
    "text2":      "#CBD5E1",
    "muted":      "#94A3B8",
    "subtle":     "#475569",
    "primary":    "#7C3AED",
    "primary_h":  "#6D28D9",
    "primary_l":  "#8B5CF6",
    "primary_xl": "#A78BFA",
    "on_primary": "#FFFFFF",
    "blue":       "#3B82F6",
    "blue_l":     "#60A5FA",
    "green":      "#10B981",
    "green_l":    "#34D399",
    "amber":      "#F59E0B",
    "amber_l":    "#FCD34D",
    "danger":     "#EF4444",
    "danger_l":   "#FCA5A5",
    "tile":       "#172035",
    "tile_h":     "#1E2D4A",
    # convenience aliases
    "surface2":   "#141D35",
    "success":    "#10B981",
    "accent":     "#F59E0B",
    "primary_hover": "#6D28D9",
    "tile_hover": "#1E2D4A",
}

LIGHT = {
    "bg":         "#f4f6fc",
    "surface":    "#ffffff",
    "card":       "#ffffff",
    "card2":      "#eef0fa",
    "border":     "#e1e4f1",
    "text":       "#14162b",
    "text2":      "#374151",
    "muted":      "#5d6486",
    "subtle":     "#9aa1c6",
    "primary":    "#6366f1",
    "primary_h":  "#5457e6",
    "primary_l":  "#818cf8",
    "primary_xl": "#a5b4fc",
    "on_primary": "#ffffff",
    "blue":       "#3B82F6",
    "blue_l":     "#60A5FA",
    "green":      "#0e9f6e",
    "green_l":    "#34d399",
    "amber":      "#f59e0b",
    "amber_l":    "#fcd34d",
    "danger":     "#e23b3b",
    "danger_l":   "#fca5a5",
    "tile":       "#eef0fa",
    "tile_h":     "#e2e6f6",
    "surface2":   "#eef0fa",
    "success":    "#0e9f6e",
    "accent":     "#f59e0b",
    "primary_hover": "#5457e6",
    "tile_hover": "#e2e6f6",
}

QWERTY_ROWS = [
    list("qwertyuiop"),
    list("asdfghjkl"),
    list("zxcvbnm"),
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _streak_from_hist(stats):
    hist = stats.get("history", {})
    streak, d = 0, date.today()
    while hist.get(d.isoformat(), {}).get("questions", 0) > 0:
        streak += 1
        d -= timedelta(days=1)
    return streak


def lerp_color(c1, c2, t):
    """Linearly interpolate between two hex colors. t in [0,1]."""
    t = max(0.0, min(1.0, t))
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def pick_font(root, prefs, size, weight="normal"):
    available = set(tkfont.families(root))
    for fam in prefs:
        if fam in available:
            return tkfont.Font(family=fam, size=size, weight=weight)
    return tkfont.Font(size=size, weight=weight)


def load_settings():
    try:
        with open(SETTINGS_PATH) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"theme": "dark"}


def save_settings(s):
    os.makedirs(storage.DATA_DIR, exist_ok=True)
    with open(SETTINGS_PATH, "w") as f:
        json.dump(s, f)


def weight_of(r):
    return (1 + r["wrong"]) / (1 + r["attempts"]) * 100 + (1 + r["wrong"]) * r["remaining"]


def error_rate(r):
    return 0 if r["attempts"] == 0 else r["wrong"] / r["attempts"]


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Lexio — TOEFL Vocabulary Assistant")
        self.geometry("1100x700")
        self.minsize(1100, 700)

        self.settings = load_settings()
        self.theme = self.settings.get("theme", "dark")
        self.data = None
        self.quiz = None
        self.typing = None
        self.typing_widget = None
        self._blink_id = None
        self.game = {}
        self.view = "dashboard"
        self._responsive_labels = []
        self._content_w = 880
        self._resize_job = None

        self._init_fonts()
        self._set_icon()

        self.configure(bg=self.pal["bg"])
        self._sidebar = None
        self._content = None

        # Auto-load single profile
        existing = storage.list_users()
        self.profile = existing[0] if existing else "default"
        self.data = storage.load_user(self.profile)
        self.data.setdefault("words", {})
        self.data.setdefault("stats", storage.new_user_stats())
        self.data.setdefault("typing", {"mistakes": {}})
        self._reset_missions_if_new_day()
        self._check_badges()
        self._rebuild_layout()
        self.show_dashboard()
        self.bind("?", self._show_shortcuts)

    # ------------------------------------------------------------------
    # Palette
    # ------------------------------------------------------------------
    @property
    def pal(self):
        return DARK if self.theme == "dark" else LIGHT

    def toggle_theme(self):
        self.theme = "dark" if self.theme == "light" else "light"
        self.settings["theme"] = self.theme
        save_settings(self.settings)
        self._rebuild_layout()
        self._show_current_view()

    # ------------------------------------------------------------------
    # Fonts
    # ------------------------------------------------------------------
    def _init_fonts(self):
        self.h_font    = pick_font(self, HEAD_FONTS, 20, "bold")
        self.sub_font  = pick_font(self, BODY_FONTS, 10)
        self.body_font = pick_font(self, BODY_FONTS, 11)
        self.bold_font = pick_font(self, BODY_FONTS, 11, "bold")
        self.tile_font = pick_font(self, MONO_FONTS, 20, "bold")
        self.num_font  = pick_font(self, HEAD_FONTS, 24, "bold")
        self.sm_font   = pick_font(self, BODY_FONTS, 9)

    # ------------------------------------------------------------------
    # Layout shell
    # ------------------------------------------------------------------
    def _rebuild_layout(self):
        """Destroy everything and recreate the root bg + sidebar + content frames."""
        for w in self.winfo_children():
            w.destroy()
        self.configure(bg=self.pal["bg"])
        self._blink_id = None
        self.typing_widget = None

        outer = tk.Frame(self, bg=self.pal["bg"])
        outer.pack(fill="both", expand=True)

        self._sidebar = tk.Frame(outer, bg=self.pal["surface"], width=210,
                                 highlightthickness=1,
                                 highlightbackground=self.pal["border"])
        self._sidebar.pack(side="left", fill="y")
        self._sidebar.pack_propagate(False)

        self._content = tk.Frame(outer, bg=self.pal["bg"])
        self._content.pack(side="left", fill="both", expand=True)
        self._content.bind("<Configure>", self._on_content_resize)

        self._draw_sidebar()

    def _draw_sidebar(self):
        if self._sidebar is None:
            return
        for w in self._sidebar.winfo_children():
            w.destroy()
        p = self.pal

        # Brand
        brand = tk.Frame(self._sidebar, bg=p["surface"], height=58)
        brand.pack(fill="x")
        brand.pack_propagate(False)
        tk.Label(brand, text=" L ", bg=p["primary"], fg=p["on_primary"],
                 font=self.bold_font).pack(side="left", padx=(14, 6), pady=14)
        tk.Label(brand, text="Lexio", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(side="left")

        tk.Frame(self._sidebar, bg=p["border"], height=1).pack(fill="x")

        # Nav items
        nav_items = [
            ("Dashboard",    "dashboard",  "⌂"),
            ("Practice",     "practice",   "▶"),
            ("Word List",    "word_list",  "≡"),
            ("Typing Lab",   "typing",     "T"),
            ("Mistake Bank", "mistakes",   "M"),
            ("Progress",     "progress",   "P"),
            ("Add Word",     "add",        "+"),
            ("Import",       "import",     "↑"),
            ("Mastered",     "mastered",   "★"),
        ]
        for label, view_key, icon in nav_items:
            self._sidebar_btn(label, view_key, icon)

        tk.Frame(self._sidebar, bg=p["border"], height=1).pack(fill="x", pady=(8, 0))

        # Bottom: theme toggle + attribution
        bottom = tk.Frame(self._sidebar, bg=p["surface"])
        bottom.pack(fill="x", side="bottom", pady=8)

        tk.Button(bottom, text=("Day mode" if self.theme == "dark" else "Night mode"),
                  command=self.toggle_theme, font=self.sm_font,
                  bg=p["tile"], fg=p["text"], relief="flat", bd=0,
                  padx=10, pady=5, cursor="hand2",
                  activebackground=p["tile_h"]).pack(fill="x", padx=12, pady=2)

        tk.Label(bottom, text="by mohmd_qb", bg=p["surface"], fg=p["subtle"],
                 font=self.sm_font).pack(pady=(6, 2))

    def _sidebar_btn(self, label, view_key, icon):
        p = self.pal
        active = self.view == view_key
        bg = p["tile_h"] if active else p["surface"]
        fg = p["primary_xl"] if active else p["text2"]

        row = tk.Frame(self._sidebar, bg=bg, cursor="hand2")
        row.pack(fill="x", padx=8, pady=1)

        accent_bar = tk.Frame(row, bg=p["primary"] if active else bg, width=3)
        accent_bar.pack(side="left", fill="y", ipady=12)

        tk.Label(row, text=icon, bg=bg, fg=fg, font=self.sm_font, width=2).pack(side="left", padx=(6, 4), pady=8)
        lbl = tk.Label(row, text=label, bg=bg, fg=fg, font=self.body_font, anchor="w")
        lbl.pack(side="left", fill="x", expand=True, pady=8)

        for w in (row, lbl):
            w.bind("<Button-1>", lambda e, vk=view_key: self._nav(vk))
            if not active:
                w.bind("<Enter>", lambda e, r=row, ib=accent_bar: (
                    r.configure(bg=p["tile"]),
                    [ch.configure(bg=p["tile"]) for ch in r.winfo_children() if ch is not ib]
                ))
                w.bind("<Leave>", lambda e, r=row, ib=accent_bar: (
                    r.configure(bg=bg),
                    [ch.configure(bg=bg) for ch in r.winfo_children() if ch is not ib]
                ))

    def _nav(self, view_key):
        self.quiz = None
        method = getattr(self, f"show_{view_key}", None)
        if method:
            method()

    # ------------------------------------------------------------------
    # Content area helpers
    # ------------------------------------------------------------------
    def _clear_content(self):
        """Clear only the content pane (right side)."""
        self._responsive_labels.clear()
        for seq in ("<Key>", "<Return>", "<Left>", "<Right>", "<BackSpace>"):
            try:
                self.unbind(seq)
            except Exception:
                pass
        if self._blink_id:
            self.after_cancel(self._blink_id)
            self._blink_id = None
        self.typing_widget = None
        if self._content:
            for w in self._content.winfo_children():
                w.destroy()

    def _scrollable(self, parent):
        """Return (outer_frame, canvas, inner_frame). Pack outer_frame."""
        p = self.pal
        outer = tk.Frame(parent, bg=p["bg"])
        canvas = tk.Canvas(outer, bg=p["bg"], highlightthickness=0)
        vsb = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas, bg=p["bg"])
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_resize(e):
            canvas.itemconfig(win_id, width=e.width)
        canvas.bind("<Configure>", _on_resize)

        def _on_frame(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        inner.bind("<Configure>", _on_frame)

        def _mousewheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _mousewheel)

        return outer, canvas, inner

    # ------------------------------------------------------------------
    # Responsiveness helpers
    # ------------------------------------------------------------------
    def _register_label(self, lbl, frac=0.8):
        """Track a label so its wraplength updates on content-area resize."""
        self._responsive_labels.append((lbl, frac))

    def _on_content_resize(self, e):
        w = e.width
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(40, lambda: self._do_resize(w))

    def _do_resize(self, w):
        self._content_w = w
        for lbl, frac in self._responsive_labels:
            try:
                lbl.configure(wraplength=max(120, int(w * frac)))
            except tk.TclError:
                pass

    def _hover_card(self, card):
        """Highlight a card's border when the cursor is anywhere over it."""
        p = self.pal
        def _enter(e):
            try:
                card.configure(highlightbackground=p["primary_l"])
            except tk.TclError:
                pass
        def _leave(e):
            rx, ry = card.winfo_rootx(), card.winfo_rooty()
            mx, my = card.winfo_pointerxy()
            cw, ch = card.winfo_width(), card.winfo_height()
            if not (rx <= mx <= rx + cw and ry <= my <= ry + ch):
                try:
                    card.configure(highlightbackground=p["border"])
                except tk.TclError:
                    pass

        def _bind_recursive(w):
            w.bind("<Enter>", _enter, add="+")
            w.bind("<Leave>", _leave, add="+")
            for child in w.winfo_children():
                _bind_recursive(child)

        card.after(80, lambda: _bind_recursive(card))

    def _clean_def(self, item):
        """Return (pos_string, cleaned_definition) from a wordbank item."""
        raw = (item.get("definition") or "").strip()
        # strip Oxford numbered list — keep first entry only
        for sep in (" 2. ", " 2) ", "\n2."):
            if sep in raw:
                raw = raw.split(sep)[0]
        # strip leading "1. " or "1) "
        if raw[:3] in ("1. ", "1) "):
            raw = raw[3:]
        # strip Syn: … at end
        if "Syn:" in raw:
            raw = raw.split("Syn:")[0]
        raw = " ".join(raw.split())
        pos = item.get("pos", "").strip()
        return pos, raw

    def _show_current_view(self):
        m = getattr(self, f"show_{self.view}", None)
        if m:
            m()

    # ------------------------------------------------------------------
    # Reusable widgets
    # ------------------------------------------------------------------
    def _card(self, parent, bg=None):
        p = self.pal
        bg = bg or p["card"]
        return tk.Frame(parent, bg=bg, highlightthickness=1,
                        highlightbackground=p["border"])

    def _btn(self, parent, text, command, kind="primary", font=None):
        p = self.pal
        font = font or self.bold_font
        if kind == "primary":
            bg, fg, hbg = p["primary"], p["on_primary"], p["primary_h"]
        elif kind == "success":
            bg, fg, hbg = p["green"], p["on_primary"], p["green_l"]
        elif kind == "danger":
            bg, fg, hbg = p["danger"], "#fff", p["danger_l"]
        else:
            bg, fg, hbg = p["tile"], p["text"], p["tile_h"]
        b = tk.Button(parent, text=text, command=command, font=font,
                      bg=bg, fg=fg, activebackground=hbg, activeforeground=fg,
                      relief="flat", bd=0, padx=14, pady=7, cursor="hand2")
        return b

    def _label(self, parent, text, fg_key="text", font=None, **kw):
        p = self.pal
        return tk.Label(parent, text=text, bg=parent.cget("bg"),
                        fg=p[fg_key], font=font or self.body_font, **kw)

    def _entry(self, parent, **kw):
        p = self.pal
        return tk.Entry(parent, font=self.body_font,
                        bg=p["tile"], fg=p["text"],
                        insertbackground=p["text"],
                        relief="flat", highlightthickness=1,
                        highlightbackground=p["border"],
                        highlightcolor=p["primary"], **kw)

    def _help_btn(self, parent, text):
        """Small ⓘ button. When clicked shows a popup card explaining the page."""
        p = self.pal
        btn = tk.Button(parent, text=" ? ", font=self.sm_font,
                        bg=p["tile"], fg=p["muted"],
                        activebackground=p["tile_h"], activeforeground=p["text"],
                        relief="flat", bd=0, cursor="hand2",
                        highlightthickness=1, highlightbackground=p["border"])

        def _show():
            pop = tk.Toplevel(self)
            pop.title("")
            pop.configure(bg=p["card"])
            pop.attributes("-topmost", True)

            # Build content first so Tkinter can measure the required height
            inner = tk.Frame(pop, bg=p["card"])
            inner.pack(fill="both", expand=True, padx=18, pady=14)
            tk.Label(inner, text="How this works", bg=p["card"], fg=p["text"],
                     font=self.bold_font).pack(anchor="w", pady=(0, 8))
            tk.Label(inner, text=text, bg=p["card"], fg=p["text2"],
                     font=self.body_font, justify="left",
                     wraplength=270).pack(anchor="w")
            tk.Button(inner, text="Got it", command=pop.destroy,
                      bg=p["primary"], fg=p["on_primary"],
                      activebackground=p["primary_h"],
                      relief="flat", bd=0, padx=12, pady=5,
                      cursor="hand2", font=self.sm_font).pack(anchor="e", pady=(12, 0))

            # Measure real size, then position near the button
            pop.update_idletasks()
            w = 310
            h = pop.winfo_reqheight()
            bx = btn.winfo_rootx()
            by = btn.winfo_rooty() + btn.winfo_height() + 6
            # Keep popup on screen
            sw = pop.winfo_screenwidth()
            sh = pop.winfo_screenheight()
            x = min(max(0, bx - 240), sw - w)
            y = min(by, sh - h - 10)
            pop.geometry(f"{w}x{h}+{x}+{y}")
            pop.resizable(False, False)
            pop.bind("<Escape>", lambda e: pop.destroy())
            pop.grab_set()

        btn.configure(command=_show)
        return btn

    # ------------------------------------------------------------------
    # XP / Level / Badge system
    # ------------------------------------------------------------------
    def _stats(self):
        return self.data["stats"]

    def _add_xp(self, amount):
        s = self._stats()
        old_level = s.get("level", 0)
        s["xp"] = s.get("xp", 0) + amount
        xp = s["xp"]
        lvl = 0
        for i, threshold in enumerate(XP_LEVELS):
            if xp >= threshold:
                lvl = i
        s["level"] = lvl
        self._check_badges()
        self.save()
        if lvl > old_level:
            self.after(120, lambda: self._show_levelup(lvl))

    def _show_levelup(self, level):
        if self._content is None:
            return
        p = self.pal
        toast = tk.Frame(self._content, bg=p["primary"],
                         highlightthickness=1,
                         highlightbackground=p["primary_l"])
        toast.place(relx=0.5, y=14, anchor="n")
        tk.Label(toast, text=f"  ★  Level Up!  You reached Level {level}  ★  ",
                 bg=p["primary"], fg=p["on_primary"],
                 font=self.bold_font, padx=14, pady=10).pack()

        def _dismiss():
            try:
                toast.destroy()
            except tk.TclError:
                pass
        self.after(2800, _dismiss)

    def _check_badges(self):
        s = self._stats()
        w = self.data["words"]
        earned = set(s.get("badges", []))
        for key, name, desc, condition in BADGE_DEFS:
            if key not in earned:
                try:
                    if condition(s, w):
                        earned.add(key)
                except Exception:
                    pass
        s["badges"] = list(earned)

    def _xp_progress(self):
        """Return (current_level, xp_in_level, xp_needed_for_next)."""
        s = self._stats()
        xp = s.get("xp", 0)
        lvl = s.get("level", 0)
        lo = XP_LEVELS[lvl] if lvl < len(XP_LEVELS) else XP_LEVELS[-1]
        hi = XP_LEVELS[lvl + 1] if lvl + 1 < len(XP_LEVELS) else XP_LEVELS[-1] + 1000
        return lvl, xp - lo, hi - lo

    # ------------------------------------------------------------------
    # Daily missions
    # ------------------------------------------------------------------
    def _reset_missions_if_new_day(self):
        s = self._stats()
        today = date.today().isoformat()
        if s.get("missions_date", "") != today:
            s["missions_date"] = today
            s["missions"] = {"learn_words": 0, "type_words": 0}
            self.save()

    def _mission_progress(self, key):
        self._reset_missions_if_new_day()
        return self._stats().get("missions", {}).get(key, 0)

    def _inc_mission(self, key, amount=1):
        self._reset_missions_if_new_day()
        s = self._stats()
        s.setdefault("missions", {})[key] = s["missions"].get(key, 0) + amount
        # check completion
        for mkey, mname, goal, _ in MISSION_DEFS:
            if mkey == key and s["missions"][key] >= goal and s["missions"][key] - amount < goal:
                self._add_xp(XP_MISSION_DONE)

    # ------------------------------------------------------------------
    # Streak / due helpers
    # ------------------------------------------------------------------
    def _streak(self):
        return _streak_from_hist(self._stats())

    def _due_today(self):
        today = date.today().isoformat()
        return sum(1 for r in self.data["words"].values()
                   if r.get("next_review", today) <= today)

    def _today_bucket(self):
        return self._stats().setdefault("history", {}).setdefault(
            date.today().isoformat(), {"questions": 0, "correct": 0})

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save(self):
        storage.save_user(self.profile, self.data)

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------
    def show_dashboard(self):
        self.view = "dashboard"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        scroll_outer, _, body = self._scrollable(self._content)
        scroll_outer.pack(fill="both", expand=True)

        # ---- Welcome banner for new users ----
        words = self.data["words"]
        s = self._stats()
        if not words and not s.get("mastered_words"):
            self._show_welcome_banner(body)
            return

        # ---- page header with help ----
        dh_row = tk.Frame(body, bg=p["bg"])
        dh_row.pack(fill="x", padx=20, pady=(14, 0))
        tk.Label(dh_row, text="Dashboard", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left")
        self._help_btn(dh_row,
            "Your home screen. Check it every time you open the app.\n\n"
            "• Ring — % of words due for review today. Keep it high.\n"
            "• Missions — complete daily goals to earn bonus XP (+30 each).\n"
            "• Badges — unlock automatically as you hit milestones.\n\n"
            "Go to Practice in the sidebar to start studying."
        ).pack(side="right")

        # ---- top row: readiness ring + stats ----
        top_row = tk.Frame(body, bg=p["bg"])
        top_row.pack(fill="x", padx=20, pady=(8, 8))

        # Circular readiness ring
        ring_card = self._card(top_row)
        ring_card.pack(side="left", padx=(0, 10))
        self._draw_ring(ring_card)

        # Stats grid
        stats_frame = tk.Frame(top_row, bg=p["bg"])
        stats_frame.pack(side="left", fill="both", expand=True)

        words = self.data["words"]
        s = self._stats()
        mastered = len(s.get("mastered_words", []))
        total_q = s.get("total_questions", 0)
        correct = s.get("correct_answers", 0)
        acc = round(correct / total_q * 100) if total_q else 0
        streak = self._streak()
        due = self._due_today()
        xp = s.get("xp", 0)
        lvl = s.get("level", 0)

        stat_cells = [
            (str(len(words)),   "In Progress",   "primary_xl"),
            (str(mastered),     "Mastered",      "green_l"),
            (f"{acc}%",         "Accuracy",      "blue_l"),
            (str(due),          "Due Today",     "amber_l"),
            (f"{streak}d",      "Streak",        "amber"),
            (f"Lv {lvl}",       f"{xp} XP",      "primary_l"),
        ]
        stats_frame.columnconfigure((0, 1, 2), weight=1, uniform="sc")
        stats_frame.rowconfigure((0, 1), weight=1, uniform="sr")
        for i, (val, lbl, color) in enumerate(stat_cells):
            c = self._card(stats_frame)
            c.grid(row=i // 3, column=i % 3, sticky="nsew", padx=3, pady=3)
            tk.Label(c, text=val, bg=p["card"], fg=p[color],
                     font=self.num_font).pack(anchor="w", padx=12, pady=(10, 0))
            tk.Label(c, text=lbl, bg=p["card"], fg=p["muted"],
                     font=self.sub_font).pack(anchor="w", padx=12, pady=(0, 8))
            if i == 1:
                mastered_card = c
                c.configure(cursor="hand2")
                for w in (c,) + tuple(c.winfo_children()):
                    w.bind("<Button-1>", lambda e: self.show_mastered())

        # ---- Daily missions ----
        tk.Frame(body, bg=p["border"], height=1).pack(fill="x", padx=20, pady=(4, 8))
        tk.Label(body, text="Daily Missions", bg=p["bg"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", padx=20)

        missions_row = tk.Frame(body, bg=p["bg"])
        missions_row.pack(fill="x", padx=20, pady=8)
        missions_row.columnconfigure((0, 1, 2), weight=1, uniform="mc")

        for col_i, (key, name, goal, desc) in enumerate(MISSION_DEFS):
            prog = self._mission_progress(key)
            done = prog >= goal
            mc = self._card(missions_row, bg=p["card2"] if done else p["card"])
            mc.grid(row=0, column=col_i, sticky="nsew", padx=4)
            tk.Label(mc, text=name, bg=mc.cget("bg"), fg=p["green_l"] if done else p["text"],
                     font=self.bold_font).pack(anchor="w", padx=12, pady=(10, 2))
            tk.Label(mc, text=desc, bg=mc.cget("bg"), fg=p["muted"],
                     font=self.sub_font).pack(anchor="w", padx=12)
            frac = min(prog / goal, 1.0)
            prog_bg = tk.Frame(mc, bg=p["border"], height=6)
            prog_bg.pack(fill="x", padx=12, pady=(6, 2))
            prog_bg.update_idletasks()
            # Draw fill after geometry is known
            def _draw_prog(f=prog_bg, fr=frac, done_flag=done):
                f.update_idletasks()
                fill_w = max(4, int(f.winfo_width() * fr))
                color = p["green"] if done_flag else p["primary"]
                tk.Frame(f, bg=color, height=6, width=fill_w).place(x=0, y=0)
            mc.after(50, _draw_prog)
            tk.Label(mc, text=f"{min(prog, goal)}/{goal}", bg=mc.cget("bg"),
                     fg=p["muted"], font=self.sub_font).pack(anchor="e", padx=12, pady=(0, 8))

        # ---- Weekly / Monthly challenge cards ----
        tk.Frame(body, bg=p["border"], height=1).pack(fill="x", padx=20, pady=(4, 8))
        tk.Label(body, text="Challenges", bg=p["bg"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", padx=20)

        ch_row = tk.Frame(body, bg=p["bg"])
        ch_row.pack(fill="x", padx=20, pady=8)
        ch_row.columnconfigure((0, 1), weight=1, uniform="cc")

        week_days = sum(
            1 for i in range(7)
            for d in [date.today() - timedelta(days=i)]
            if s.get("history", {}).get(d.isoformat(), {}).get("questions", 0) > 0
        )
        month_mastered = len(s.get("mastered_words", []))

        for ch_col, (title, val, detail, color) in enumerate([
            ("Weekly Streak", f"{week_days}/7 days", "Active study days this week", "blue_l"),
            ("Words Mastered", str(month_mastered), "Total words mastered", "green_l"),
        ]):
            cc = self._card(ch_row)
            cc.grid(row=0, column=ch_col, sticky="nsew", padx=4)
            tk.Label(cc, text=title, bg=p["card"], fg=p["muted"],
                     font=self.sub_font).pack(anchor="w", padx=12, pady=(10, 2))
            tk.Label(cc, text=val, bg=p["card"], fg=p[color],
                     font=self.num_font).pack(anchor="w", padx=12)
            tk.Label(cc, text=detail, bg=p["card"], fg=p["muted"],
                     font=self.sub_font).pack(anchor="w", padx=12, pady=(0, 10))

        # ---- Badges ----
        tk.Frame(body, bg=p["border"], height=1).pack(fill="x", padx=20, pady=(4, 8))
        tk.Label(body, text="Badges", bg=p["bg"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", padx=20)

        badge_frame = tk.Frame(body, bg=p["bg"])
        badge_frame.pack(fill="x", padx=20, pady=(4, 16))
        earned_set = set(s.get("badges", []))

        for i, (key, name, desc, _) in enumerate(BADGE_DEFS):
            unlocked = key in earned_set
            bc = tk.Frame(badge_frame, bg=p["card"] if unlocked else p["surface"],
                          highlightthickness=1, highlightbackground=p["border"])
            bc.grid(row=i // 5, column=i % 5, padx=4, pady=4, sticky="nsew")
            badge_frame.columnconfigure(i % 5, weight=1, uniform="bg")

            icon_bg = p["primary"] if unlocked else p["subtle"]
            tk.Label(bc, text="★", bg=icon_bg, fg=p["on_primary"] if unlocked else p["surface"],
                     font=self.bold_font).pack(padx=10, pady=(8, 2))
            tk.Label(bc, text=name, bg=bc.cget("bg"),
                     fg=p["text"] if unlocked else p["subtle"],
                     font=self.sm_font, wraplength=90, justify="center").pack(padx=6, pady=(0, 6))

        # ---- Quick actions ----
        tk.Frame(body, bg=p["border"], height=1).pack(fill="x", padx=20, pady=(4, 8))
        act_row = tk.Frame(body, bg=p["bg"])
        act_row.pack(anchor="w", padx=20, pady=(0, 20))
        self._btn(act_row, "Start MCQ", self.show_mcq).pack(side="left", padx=(0, 8))
        self._btn(act_row, "Typing Lab", self.show_typing, kind="ghost").pack(side="left")

    def _set_icon(self):
        try:
            sz = 32
            img = tk.PhotoImage(width=sz, height=sz)
            P = "#7C3AED"
            W = "#FFFFFF"
            for y in range(sz):
                row = []
                for x in range(sz):
                    in_vert  = (7 <= x <= 12) and (5 <= y <= 26)
                    in_horiz = (7 <= x <= 24) and (21 <= y <= 26)
                    row.append(W if (in_vert or in_horiz) else P)
                img.put("{" + " ".join(row) + "}", to=(0, y))
            self.iconphoto(True, img)
        except Exception:
            pass

    def _show_shortcuts(self, event=None):
        # Don't fire when typing in a text field
        fw = self.focus_get()
        if isinstance(fw, (tk.Entry, tk.Text)):
            return
        # Toggle: close if already open
        if hasattr(self, "_shortcuts_pop") and self._shortcuts_pop.winfo_exists():
            self._shortcuts_pop.destroy()
            return
        p = self.pal
        pop = tk.Toplevel(self)
        self._shortcuts_pop = pop
        pop.title("Keyboard Shortcuts")
        pop.geometry("380x320")
        pop.configure(bg=p["surface"])
        pop.resizable(False, False)
        pop.transient(self)

        wrap = tk.Frame(pop, bg=p["surface"])
        wrap.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(wrap, text="Keyboard Shortcuts", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", pady=(0, 14))

        shortcuts = [
            ("?",          "Show / hide this overlay"),
            ("Enter",      "Next question  ·  Next game round"),
            ("<- / ->",    "Navigate MCQ answer options"),
            ("Backspace",  "Spelling mode — erase last letter"),
            ("A-Z",        "Spelling mode — type letters"),
            ("Esc",        "Close this overlay"),
        ]
        for key, desc in shortcuts:
            row = tk.Frame(wrap, bg=p["surface"])
            row.pack(fill="x", pady=3)
            tk.Label(row, text=key, bg=p["tile"], fg=p["primary_xl"],
                     font=self.bold_font, width=12, anchor="center",
                     padx=8, pady=4).pack(side="left")
            tk.Label(row, text=desc, bg=p["surface"], fg=p["text2"],
                     font=self.sub_font).pack(side="left", padx=(12, 0))

        self._btn(wrap, "Close", pop.destroy, kind="ghost").pack(pady=(16, 0))
        pop.bind("<Escape>", lambda e: pop.destroy())

    def _show_welcome_banner(self, body):
        p = self.pal
        card = self._card(body)
        card.pack(fill="x", padx=4, pady=(4, 20))
        inner = tk.Frame(card, bg=p["card"])
        inner.pack(fill="both", expand=True, padx=28, pady=28)

        tk.Label(inner, text="Welcome to Lexio!", bg=p["card"],
                 fg=p["text"], font=self.h_font).pack(anchor="w")
        tk.Label(inner, text="Your TOEFL vocabulary assistant. Follow these steps to get started.",
                 bg=p["card"], fg=p["muted"], font=self.sub_font).pack(anchor="w", pady=(4, 20))

        steps_row = tk.Frame(inner, bg=p["card"])
        steps_row.pack(fill="x")
        steps_row.columnconfigure((0, 1, 2), weight=1, uniform="ws")
        steps = [
            ("1", "Add words",   "Type vocabulary words one by one via Add Word.",   self.show_add,    "primary"),
            ("2", "Import list", "Import a CSV or Excel file with your word list.",   self.show_import, "blue"),
            ("3", "Start studying", "Use MCQ, Spelling, and Games to master them.",  self.show_mcq,    "green"),
        ]
        for ci, (num, title, desc, cmd, color) in enumerate(steps):
            sc = self._card(steps_row)
            sc.grid(row=0, column=ci, sticky="nsew", padx=6)
            self._hover_card(sc)
            sf = tk.Frame(sc, bg=p["card"])
            sf.pack(fill="both", expand=True, padx=16, pady=16)
            tk.Label(sf, text=num, bg=p[color], fg=p["on_primary"],
                     font=self.bold_font, padx=10, pady=4).pack(anchor="w", pady=(0, 8))
            tk.Label(sf, text=title, bg=p["card"], fg=p["text"],
                     font=self.bold_font).pack(anchor="w")
            dl = tk.Label(sf, text=desc, bg=p["card"], fg=p["muted"],
                          font=self.sub_font, wraplength=220, justify="left")
            dl.pack(anchor="w", pady=(4, 12))
            self._register_label(dl, 0.22)
            self._btn(sf, "Go →", cmd).pack(anchor="w")

    # ------------------------------------------------------------------
    # Word List — all words, searchable, with edit / delete
    # ------------------------------------------------------------------
    def show_word_list(self):
        self.view = "word_list"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=24, pady=20)

        # Header + search bar
        hrow = tk.Frame(body, bg=p["bg"])
        hrow.pack(fill="x", pady=(0, 12))
        tk.Label(hrow, text="Word List", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left")
        self._help_btn(hrow,
            "All words in your active deck.\n\n"
            "• Click any row to view its definition, stats, and edit options.\n"
            "• From the popup you can edit the meaning, adjust repetitions, or delete.\n"
            "• Use the search bar to find a specific word quickly.\n\n"
            "Words with 0 repetitions remaining move to Mastered automatically."
        ).pack(side="left", padx=6)

        search_var = tk.StringVar()
        search_entry = self._entry(hrow, textvariable=search_var, width=24)
        search_entry.pack(side="right", ipady=4)
        tk.Label(hrow, text="Search:", bg=p["bg"], fg=p["muted"],
                 font=self.sub_font).pack(side="right", padx=(0, 6))

        tk.Label(body, text="All words in your active list.  Click a row for full details.",
                 bg=p["bg"], fg=p["muted"], font=self.sub_font).pack(anchor="w", pady=(0, 10))

        words = self.data["words"]
        if not words:
            self._empty_screen("No words yet",
                               "Add words or import a CSV to get started.", inside=body)
            return

        # Table header
        hdr = tk.Frame(body, bg=p["card2"],
                       highlightthickness=1, highlightbackground=p["border"])
        hdr.pack(fill="x")
        for txt, w2 in [("Word", 18), ("Attempts", 9), ("Wrong", 7),
                        ("Interval", 9), ("Next Review", 13), ("", 8)]:
            tk.Label(hdr, text=txt, bg=p["card2"], fg=p["muted"],
                     font=self.sm_font, width=w2, anchor="w").pack(
                side="left", padx=6, pady=6)

        scroll_outer, _, rows_frame = self._scrollable(body)
        scroll_outer.pack(fill="both", expand=True)

        all_rows = sorted(words.items())

        def _build_rows(query=""):
            for w in rows_frame.winfo_children():
                w.destroy()
            today = date.today().isoformat()
            shown = [(wrd, rec) for wrd, rec in all_rows
                     if query.lower() in wrd.lower()] if query else all_rows
            if not shown:
                tk.Label(rows_frame, text="No words match.", bg=p["bg"],
                         fg=p["muted"], font=self.sub_font).pack(pady=20)
                return
            for wrd, rec in shown:
                due = rec.get("next_review", today) <= today
                row = tk.Frame(rows_frame, bg=p["card"],
                               highlightthickness=1, highlightbackground=p["border"],
                               cursor="hand2")
                row.pack(fill="x", pady=1)
                fg_word = p["amber"] if due else p["primary_xl"]
                tk.Label(row, text=wrd, bg=p["card"], fg=fg_word,
                         font=self.bold_font, width=18, anchor="w").pack(
                    side="left", padx=8, pady=7)
                tk.Label(row, text=str(rec.get("attempts", 0)), bg=p["card"],
                         fg=p["text2"], font=self.body_font, width=9, anchor="w").pack(
                    side="left", padx=6)
                tk.Label(row, text=str(rec.get("wrong", 0)), bg=p["card"],
                         fg=p["danger_l"] if rec.get("wrong", 0) else p["muted"],
                         font=self.body_font, width=7, anchor="w").pack(side="left", padx=6)
                tk.Label(row, text=f"{rec.get('interval', 1)}d", bg=p["card"],
                         fg=p["text2"], font=self.body_font, width=9, anchor="w").pack(
                    side="left", padx=6)
                nr = rec.get("next_review", today)
                nr_color = p["amber"] if nr <= today else p["muted"]
                tk.Label(row, text=nr, bg=p["card"], fg=nr_color,
                         font=self.sub_font, width=13, anchor="w").pack(side="left", padx=6)
                self._btn(row, "Detail",
                          lambda w=wrd: self._word_detail_popup(w, self.show_word_list),
                          kind="ghost", font=self.sm_font).pack(side="right", padx=8)

                for widget in (row,):
                    widget.bind("<Enter>",
                                lambda e, r=row: r.configure(bg=p["tile"]) or
                                [c.configure(bg=p["tile"]) for c in r.winfo_children()
                                 if isinstance(c, tk.Label)])
                    widget.bind("<Leave>",
                                lambda e, r=row: r.configure(bg=p["card"]) or
                                [c.configure(bg=p["card"]) for c in r.winfo_children()
                                 if isinstance(c, tk.Label)])
                    widget.bind("<Button-1>",
                                lambda e, w=wrd: self._word_detail_popup(w, self.show_word_list))

        _build_rows()
        search_var.trace_add("write",
                             lambda *_: _build_rows(search_var.get()))

    def show_mastered(self):
        self.view = "mastered"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=24, pady=20)

        mastered_list = sorted(self._stats().get("mastered_words", []))

        hrow = tk.Frame(body, bg=p["bg"])
        hrow.pack(fill="x", pady=(0, 4))
        tk.Label(hrow, text="Mastered Words", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left")
        badge = tk.Label(hrow, text=f" {len(mastered_list)} ", bg=p["green"],
                         fg=p["on_primary"], font=self.bold_font, padx=6)
        self._help_btn(hrow,
            "Words you've fully learned — no longer in your active deck.\n\n"
            "• A word reaches here after its repetition count hits 0 (+25 XP).\n"
            "• Click 'Bring Back' to return it to your active list with 5 fresh reps.\n\n"
            "Mastering 1 word unlocks the Mastermind badge. 10 words → Polyglot."
        ).pack(side="right")
        badge.pack(side="left", padx=(10, 0))

        tk.Label(body,
                 text="Words you've fully learned. Click 'Bring Back' to re-add to your active list.",
                 bg=p["bg"], fg=p["muted"], font=self.sub_font).pack(anchor="w", pady=(0, 12))

        if not mastered_list:
            self._empty_screen("No mastered words yet",
                               "Keep practicing — words will appear here once mastered.",
                               inside=body)
            return

        scroll_outer, _, rows_frame = self._scrollable(body)
        scroll_outer.pack(fill="both", expand=True)

        mastered_data = self._stats().get("mastered_data", {})

        def _bring_back(word):
            s = self._stats()
            mw = s.get("mastered_words", [])
            if word in mw:
                mw.remove(word)
            self.data["words"][word] = importer.new_word(3, None)
            self.save()
            self.show_mastered()

        for word in mastered_list:
            meaning = mastered_data.get(word, "—")
            row = tk.Frame(rows_frame, bg=p["card"],
                           highlightthickness=1, highlightbackground=p["border"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text=word, bg=p["card"], fg=p["green_l"],
                     font=self.bold_font, width=20, anchor="w").pack(
                side="left", padx=12, pady=8)
            tk.Label(row, text=meaning, bg=p["card"], fg=p["muted"],
                     font=self.sub_font, anchor="w").pack(
                side="left", padx=8, fill="x", expand=True)
            self._btn(row, "Bring Back",
                      lambda w=word: _bring_back(w),
                      kind="ghost", font=self.sm_font).pack(side="right", padx=8, pady=4)

    def _draw_ring(self, parent):
        """Draw circular readiness ring on a canvas inside parent."""
        p = self.pal
        size = 160
        c = tk.Canvas(parent, width=size, height=size,
                      bg=p["card"], highlightthickness=0)
        c.pack(padx=16, pady=16)

        words = self.data["words"]
        mastered = len(self._stats().get("mastered_words", []))
        total = len(words) + mastered
        frac = mastered / total if total > 0 else 0.0

        cx, cy, r = size / 2, size / 2, 58
        # Track (background arc)
        c.create_arc(cx - r, cy - r, cx + r, cy + r,
                     start=90, extent=360,
                     style="arc", outline=p["border"], width=12)

        # Gradient arc: draw ~60 slices blending purple -> blue
        slices = 60
        sweep = frac * 360
        slice_deg = sweep / slices if slices > 0 else 0
        for i in range(slices):
            t = i / slices
            color = lerp_color(p["primary"], p["blue"], t)
            angle_start = 90 - i * slice_deg
            c.create_arc(cx - r, cy - r, cx + r, cy + r,
                         start=angle_start, extent=-slice_deg - 0.5,
                         style="arc", outline=color, width=12)

        # Center text
        pct = round(frac * 100)
        c.create_text(cx, cy - 8, text=f"{pct}%", fill=p["text"],
                      font=self.bold_font)
        c.create_text(cx, cy + 10, text="Readiness", fill=p["muted"],
                      font=self.sm_font)

    # ------------------------------------------------------------------
    # Vocabulary MCQ
    # ------------------------------------------------------------------
    def show_practice(self):
        self.view = "practice"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=24, pady=20)

        hrow = tk.Frame(body, bg=p["bg"])
        hrow.pack(fill="x", pady=(0, 4))
        tk.Label(hrow, text="Practice", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left")
        self._help_btn(hrow,
            "Pick a practice mode and start a session.\n\n"
            "• MCQ Quiz — see the word, choose its definition (+8 XP each).\n"
            "• Spelling — read the definition, type the word (+12 XP each).\n"
            "• Word Games — 3 TOEFL-style context challenges.\n\n"
            "All modes use the same word list. Mastering a word earns +25 XP."
        ).pack(side="right")
        tk.Label(body, text="Choose a practice mode to start your session.",
                 bg=p["bg"], fg=p["muted"], font=self.sub_font).pack(anchor="w", pady=(0, 20))

        modes = [
            ("▶", "MCQ Quiz",    p["primary"],  p["on_primary"],
             "Pick the correct definition\nfrom 4 choices.",
             self.show_mcq),
            ("Aa", "Spelling",   p["green"],    p["on_primary"],
             "Type the word from its\ndefinition. Tests recall.",
             self.show_spelling),
            ("◈", "Word Games",  p["accent"],   "#000000",
             "5 mini-games: collocation,\nparaphrase, bridge & more.",
             self.show_games),
        ]

        grid = tk.Frame(body, bg=p["bg"])
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(2, weight=1)

        for col, (ico, title, ic_bg, ic_fg, desc, cmd) in enumerate(modes):
            card = tk.Frame(grid, bg=p["card"], highlightthickness=1,
                            highlightbackground=p["border"], cursor="hand2")
            card.grid(row=0, column=col, padx=6, pady=4, sticky="nsew")

            tk.Label(card, text=ico, bg=ic_bg, fg=ic_fg,
                     font=self.h_font, pady=14).pack(fill="x")
            tk.Label(card, text=title, bg=p["card"], fg=p["text"],
                     font=self.bold_font).pack(anchor="w", padx=16, pady=(12, 4))
            tk.Label(card, text=desc, bg=p["card"], fg=p["muted"],
                     font=self.sub_font, justify="left").pack(anchor="w", padx=16)
            self._btn(card, "Start →", cmd).pack(anchor="w", padx=16, pady=16)

            card.bind("<Button-1>", lambda e, c=cmd: c())
            self._hover_card(card)

    def show_mcq(self):
        self.view = "mcq"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        if not self.data["words"]:
            self._empty_screen("No vocabulary yet",
                               "Add words or import a CSV to start MCQ practice.")
            return

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=24, pady=20)

        hrow = tk.Frame(body, bg=p["bg"])
        hrow.pack(fill="x", pady=(0, 8))
        tk.Button(hrow, text="← Practice", command=self.show_practice,
                  bg=p["bg"], fg=p["muted"], activebackground=p["bg"],
                  relief="flat", bd=0, font=self.sm_font, cursor="hand2").pack(side="left")
        self._help_btn(hrow,
            "See a word — pick the correct definition from 4 options.\n\n"
            "• Correct → +8 XP, repetition −1, review interval ×2.5\n"
            "• Wrong → word added to Mistake Bank, interval reset to 1 day\n"
            "• 0 repetitions left → word is Mastered (+25 XP)\n\n"
            "Press 'End Session' to see your session summary."
        ).pack(side="right")
        tk.Label(hrow, text="MCQ Quiz", bg=p["bg"], fg=p["text"],
                 font=self.bold_font).pack(side="left", padx=8)
        self._btn(hrow, "End Session", self._show_mcq_summary,
                  kind="ghost", font=self.sm_font).pack(side="right", padx=(0, 6))

        self._mcq_area = tk.Frame(body, bg=p["bg"])
        self._mcq_area.pack(fill="both", expand=True)
        self._start_mcq_session()

    def _start_mcq_session(self):
        for w in self._mcq_area.winfo_children():
            w.destroy()
        self._mcq_session = {
            "asked": 0, "correct": 0,
            "xp_start": self._stats().get("xp", 0),
            "mastered": [],
        }
        self._render_mcq_question()

    def _render_mcq_question(self):
        for w in self._mcq_area.winfo_children():
            w.destroy()
        p = self.pal
        words = self.data["words"]
        if not words:
            tk.Label(self._mcq_area, text="All words mastered!", bg=p["bg"],
                     fg=p["green_l"], font=self.h_font).pack(pady=40)
            return

        word = choose_word(words)
        rec = words[word]
        correct_def = rec.get("meaning") or ""

        # Try local dictionary when meaning is missing; save it back to avoid re-lookup
        if not correct_def:
            correct_def = dictionary.lookup_local(word) or ""
            if correct_def:
                rec["meaning"] = correct_def

        # If still no definition, try other words (up to 5 attempts)
        if not correct_def:
            tried = {word}
            for _ in range(5):
                candidates = [w for w in words if w not in tried]
                if not candidates:
                    break
                word = random.choice(candidates)
                rec = words[word]
                correct_def = rec.get("meaning") or dictionary.lookup_local(word) or ""
                if correct_def:
                    if not rec.get("meaning"):
                        rec["meaning"] = correct_def
                    break
                tried.add(word)

        if not correct_def:
            tk.Label(self._mcq_area,
                     text="No definitions available yet.\nAdd or import words with meanings first.",
                     bg=p["bg"], fg=p["text2"], font=self.body_font,
                     justify="center").pack(pady=40)
            return

        # Build distractor pool from other words + wordbank
        other_defs = [r.get("meaning") for w2, r in words.items()
                      if w2 != word and r.get("meaning")]
        if len(other_defs) < 6:
            for e in gdata.pick_words("random", 20):
                if e.get("definition") and e["definition"] not in other_defs:
                    other_defs.append(e["definition"])

        # ── Adaptive length: prefer distractors whose length is close to
        #    the correct answer so all 4 options feel comparable ──────────
        target_len = len(correct_def)
        close   = [d for d in other_defs if abs(len(d) - target_len) <= max(target_len * 0.35, 25)]
        medium  = [d for d in other_defs if d not in close
                   and abs(len(d) - target_len) <= max(target_len * 0.7, 50)]
        far     = [d for d in other_defs if d not in close and d not in medium]
        for pool in (close, medium, far):
            random.shuffle(pool)
        ranked = close + medium + far

        distractors = ranked[:3]
        while len(distractors) < 3:
            distractors.append("an academic vocabulary word used in formal contexts")

        options = distractors[:3] + [correct_def]
        random.shuffle(options)
        correct_idx = options.index(correct_def)

        # ── Flashcard ────────────────────────────────────────────────────
        card = self._card(self._mcq_area)
        card.pack(fill="x", pady=(0, 16))

        tk.Label(card, text=word, bg=p["card"], fg=p["primary_xl"],
                 font=self.h_font).pack(pady=(24, 4))
        tk.Label(card, text="Choose the correct definition:",
                 bg=p["card"], fg=p["muted"], font=self.sub_font).pack(pady=(0, 12))

        feedback_lbl = tk.Label(card, text="", bg=p["card"],
                                fg=p["green_l"], font=self.bold_font)
        feedback_lbl.pack(pady=(0, 6))

        answered = [False]

        # ── Option widget builder ────────────────────────────────────────
        # Each option: [letter badge] | [separator] | [definition text]
        LABELS = ["A", "B", "C", "D"]
        opts_frame = tk.Frame(card, bg=p["card"])
        opts_frame.pack(fill="x", padx=20, pady=(0, 10))

        btn_widgets = []   # list of (outer_frame, badge_lbl, text_lbl)

        def _color_opt(idx, bg_frame, bg_badge, fg_badge, fg_text):
            outer, badge, txt = btn_widgets[idx]
            outer.configure(bg=bg_frame, highlightbackground=bg_frame)
            badge.configure(bg=bg_badge, fg=fg_badge)
            txt.configure(bg=bg_frame, fg=fg_text)

        def answer(i):
            if answered[0]:
                return
            answered[0] = True

            # Unbind hover on all options
            for outer, badge, txt in btn_widgets:
                for w in (outer, badge, txt):
                    w.unbind("<Enter>")
                    w.unbind("<Leave>")
                    w.unbind("<Button-1>")

            if i == correct_idx:
                _color_opt(i, p["green"], p["green_l"], "#fff", "#fff")
                feedback_lbl.configure(text="Correct!  +8 XP", fg=p["green_l"])
                rec["attempts"] = rec.get("attempts", 0) + 1
                self._add_xp(XP_MCQ_CORRECT)
                self._inc_mission("learn_words")
                self._today_bucket()["correct"] = self._today_bucket().get("correct", 0) + 1
                rec["remaining"] = max(0, rec.get("remaining", 5) - 1)
                interval = rec.get("interval", 1)
                rec["interval"] = max(1, round(interval * 2.5))
                rec["next_review"] = (date.today() + timedelta(days=rec["interval"])).isoformat()
                if rec["remaining"] <= 0 and word not in self._stats().get("mastered_words", []):
                    self._stats().setdefault("mastered_words", []).append(word)
                    del self.data["words"][word]
                    self._add_xp(XP_WORD_MASTERED)
                    feedback_lbl.configure(text=f"Mastered '{word}'!  +25 XP", fg=p["amber_l"])
            else:
                _color_opt(i, p["danger"], p["danger_l"], "#fff", "#fff")
                _color_opt(correct_idx, p["green"], p["green_l"], "#fff", "#fff")
                feedback_lbl.configure(text="Incorrect", fg=p["danger_l"])
                rec["wrong"] = rec.get("wrong", 0) + 1
                rec["attempts"] = rec.get("attempts", 0) + 1
                rec["last_wrong_choice"] = options[i]
                rec["interval"] = 1
                rec["next_review"] = (date.today() + timedelta(days=1)).isoformat()
                self.data["stats"]["wrong_answers"] = self.data["stats"].get("wrong_answers", 0) + 1

            self.data["stats"]["total_questions"] = self.data["stats"].get("total_questions", 0) + 1
            self._today_bucket()["questions"] = self._today_bucket().get("questions", 0) + 1
            self.save()
            sess = getattr(self, "_mcq_session", {})
            sess["asked"] = sess.get("asked", 0) + 1
            if i == correct_idx:
                sess["correct"] = sess.get("correct", 0) + 1
            if sess.get("asked", 0) >= 10:
                next_btn.configure(text="See Session Summary",
                                   command=self._show_mcq_summary)
            next_btn.pack(pady=(4, 16))

        wl = max(300, int(self._content_w * 0.62))

        def _make_option(i, opt):
            outer = tk.Frame(opts_frame, bg=p["tile"], cursor="hand2",
                             highlightthickness=1, highlightbackground=p["border"])
            outer.pack(fill="x", pady=3)

            badge = tk.Label(outer, text=LABELS[i], bg=p["tile_h"], fg=p["text2"],
                             font=self.bold_font, width=3, padx=10, pady=12)
            badge.pack(side="left", fill="y")

            tk.Frame(outer, bg=p["border"], width=1).pack(side="left", fill="y")

            txt = tk.Label(outer, text=opt, bg=p["tile"], fg=p["text"],
                           font=self.body_font, wraplength=wl,
                           justify="left", anchor="w", padx=14, pady=12)
            txt.pack(side="left", fill="both", expand=True)

            btn_widgets.append((outer, badge, txt))

            def _click(e=None, idx=i): answer(idx)
            def _enter(e, o=outer, ba=badge, tl=txt):
                if not answered[0]:
                    o.configure(bg=p["tile_h"], highlightbackground=p["primary_l"])
                    ba.configure(bg=p["primary"], fg=p["on_primary"])
                    tl.configure(bg=p["tile_h"])
            def _leave(e, o=outer, ba=badge, tl=txt):
                if not answered[0]:
                    o.configure(bg=p["tile"], highlightbackground=p["border"])
                    ba.configure(bg=p["tile_h"], fg=p["text2"])
                    tl.configure(bg=p["tile"])

            for w in (outer, badge, txt):
                w.bind("<Button-1>", _click)
                w.bind("<Enter>", _enter)
                w.bind("<Leave>", _leave)

        for i, opt in enumerate(options):
            _make_option(i, opt)

        next_btn = self._btn(card, "Next Question", self._render_mcq_question)
        next_btn.pack_forget()

    def _show_mcq_summary(self):
        for w in self._mcq_area.winfo_children():
            w.destroy()
        p = self.pal
        session = getattr(self, "_mcq_session", {})
        asked   = session.get("asked", 0)
        correct = session.get("correct", 0)
        xp_earned = self._stats().get("xp", 0) - session.get("xp_start", self._stats().get("xp", 0))
        acc = round(correct / asked * 100) if asked else 0
        mastered = session.get("mastered", [])

        c = self._card(self._mcq_area)
        c.pack(fill="both", expand=True)
        inner = tk.Frame(c, bg=p["card"])
        inner.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(inner, text="Session Complete!", bg=p["card"], fg=p["text"],
                 font=self.h_font).pack(pady=(0, 16))

        stats_row = tk.Frame(inner, bg=p["card"])
        stats_row.pack(pady=(0, 12))
        for val, lbl in [(str(asked), "Questions"), (str(correct), "Correct"),
                         (f"{acc}%", "Accuracy"), (f"+{xp_earned}", "XP Earned")]:
            col = tk.Frame(stats_row, bg=p["card"])
            col.pack(side="left", padx=16)
            tk.Label(col, text=val, bg=p["card"], fg=p["primary_xl"],
                     font=self.num_font).pack()
            tk.Label(col, text=lbl, bg=p["card"], fg=p["muted"],
                     font=self.sm_font).pack()

        if mastered:
            tk.Label(inner, text="Words mastered: " + ", ".join(mastered),
                     bg=p["card"], fg=p["green_l"], font=self.sub_font,
                     wraplength=420, justify="center").pack(pady=(0, 14))

        brow = tk.Frame(inner, bg=p["card"])
        brow.pack(pady=(8, 0))
        self._btn(brow, "New Session", self._start_mcq_session).pack(side="left", padx=4)
        self._btn(brow, "Dashboard", self.show_dashboard, kind="ghost").pack(side="left", padx=4)

    # ------------------------------------------------------------------
    # Spelling quiz
    # ------------------------------------------------------------------
    def show_spelling(self):
        self.view = "spelling"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        if not self.data["words"]:
            self._empty_screen("No vocabulary yet",
                               "Add words or import a CSV to start spelling practice.")
            return

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=24, pady=20)

        hrow = tk.Frame(body, bg=p["bg"])
        hrow.pack(fill="x", pady=(0, 8))
        tk.Button(hrow, text="← Practice", command=self.show_practice,
                  bg=p["bg"], fg=p["muted"], activebackground=p["bg"],
                  relief="flat", bd=0, font=self.sm_font, cursor="hand2").pack(side="left")
        self._help_btn(hrow,
            "Read the definition and the letter hint — type the full word.\n\n"
            "• Correct → +12 XP, repetition −1, review interval ×2.5\n"
            "• Wrong → added to Mistake Bank, interval reset to 1 day\n"
            "• 3 failed attempts → answer shown, move on\n\n"
            "Choose how many words to practice, then press Start."
        ).pack(side="right")
        tk.Label(hrow, text="Spelling", bg=p["bg"], fg=p["text"],
                 font=self.bold_font).pack(side="left", padx=8)

        self.quiz = None
        self._quiz_area = tk.Frame(body, bg=p["bg"])
        self._quiz_area.pack(fill="both", expand=True)
        self._quiz_setup_inline()

    def _quiz_setup_inline(self):
        for w in self._quiz_area.winfo_children():
            w.destroy()
        p = self.pal
        c = self._card(self._quiz_area)
        c.pack(fill="x")
        tk.Label(c, text="Spelling Practice", bg=p["card"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", padx=20, pady=(18, 6))
        tk.Label(c, text="How many words?", bg=p["card"], fg=p["muted"],
                 font=self.sub_font).pack(anchor="w", padx=20)
        count_e = self._entry(c, justify="center")
        count_e.insert(0, "10")
        count_e.pack(fill="x", padx=20, ipady=7, pady=(8, 14))
        count_e.focus()
        count_e.select_range(0, "end")

        def begin():
            try:
                total = max(1, int(count_e.get()))
            except ValueError:
                total = 10
            self.data["stats"]["total_runs"] = self.data["stats"].get("total_runs", 0) + 1
            self.quiz = {"index": 0, "total": total, "correct": 0, "phase": "question"}
            self.save()
            self._next_spell_question()

        count_e.bind("<Return>", lambda e: begin())
        self._btn(c, "Start", begin).pack(anchor="w", padx=20, pady=(0, 18))

    def _next_spell_question(self):
        words = self.data["words"]
        if not self.quiz or self.quiz["index"] >= self.quiz["total"] or not words:
            self._show_spell_summary()
            return
        word = choose_word(words)
        self.quiz.update({
            "word": word, "masked": mask_word(word),
            "pos": 0, "correct_pos": set(), "errors": 0,
            "hint_shown": False, "index": self.quiz["index"] + 1, "done": False
        })
        self.data["stats"]["total_questions"] = self.data["stats"].get("total_questions", 0) + 1
        self._today_bucket()["questions"] = self._today_bucket().get("questions", 0) + 1
        self.save()
        self._render_spell_question()

    def _render_spell_question(self):
        for w in self._quiz_area.winfo_children():
            w.destroy()
        p = self.pal
        q = self.quiz
        word = q["word"]

        card = self._card(self._quiz_area)
        card.pack(fill="both", expand=True)

        top = tk.Frame(card, bg=p["card"])
        top.pack(fill="x", padx=20, pady=(18, 0))
        tk.Label(top, text=f"Question {q['index']} of {q['total']}", bg=p["card"],
                 fg=p["text"], font=self.bold_font).pack(side="left")

        meaning = self.data["words"].get(word, {}).get("meaning", "")
        if meaning:
            tk.Label(card, text=f"Hint: {meaning}", bg=p["card"], fg=p["muted"],
                     font=self.sub_font, wraplength=520).pack(pady=(12, 4))

        tk.Label(card, text="Type the complete word (blanks are hidden letters):",
                 bg=p["card"], fg=p["muted"], font=self.sub_font).pack(pady=(8, 8))

        cells_frame = tk.Frame(card, bg=p["card"])
        cells_frame.pack(pady=6)
        self._spell_cells = []
        for _ in range(len(word)):
            cell = tk.Label(cells_frame, width=2, font=self.tile_font,
                            bg=p["card"], fg=p["muted"])
            cell.pack(side="left", padx=3, ipady=6)
            self._spell_cells.append(cell)
        self._spell_paint()

        self._spell_feedback = tk.Label(card, text="", bg=p["card"],
                                        fg=p["muted"], font=self.bold_font)
        self._spell_feedback.pack(pady=(14, 2))

        self._spell_next = self._btn(card, "Next", self._next_spell_question)
        if q.get("done"):
            self._spell_next.pack(pady=(4, 14))
        else:
            self._spell_next.pack_forget()

        self.bind("<Key>",       self._on_spell_key)
        self.bind("<Return>",    self._spell_enter)
        self.bind("<BackSpace>", lambda e: self._spell_backspace())

    def _spell_paint(self):
        q = self.quiz
        p = self.pal
        word = q["word"]
        for i, cell in enumerate(self._spell_cells):
            if i in q["correct_pos"]:
                cell.config(text=word[i], bg=p["tile"], fg=p["text"])
            elif q["masked"][i] != "_":
                cell.config(text=word[i], bg=p["card"], fg=p["muted"])
            else:
                cell.config(text="_", bg=p["card"], fg=p["border"])
        pos = q["pos"]
        if pos < len(word) and not q.get("done"):
            base = word[pos] if (q["masked"][pos] != "_" or pos in q["correct_pos"]) else "_"
            self._spell_cells[pos].config(text=base, bg=p["primary"], fg=p["on_primary"])

    def _on_spell_key(self, event):
        if self.view != "spelling" or not self.quiz or self.quiz.get("done"):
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
            nxt = pos + 1
            while nxt < len(word) and nxt in q["correct_pos"]:
                nxt += 1
            q["pos"] = nxt
            self._spell_paint()
            if len(q["correct_pos"]) >= len(word):
                self._spell_complete()
        else:
            q["errors"] += 1
            try:
                self._spell_cells[pos].config(bg=self.pal["danger"], fg="#fff")
                self.after(150, self._spell_paint)
            except tk.TclError:
                pass
        return "break"

    def _spell_backspace(self):
        q = self.quiz
        if not q or q.get("done"):
            return "break"
        if q["pos"] > 0:
            q["pos"] -= 1
        q["correct_pos"].discard(q["pos"])
        self._spell_paint()
        return "break"

    def _spell_complete(self):
        q = self.quiz
        word = q["word"]
        clean = q["errors"] == 0
        rec = self.data["words"].get(word)
        if rec is not None:
            rec["attempts"] = rec.get("attempts", 0) + 1
            if clean:
                rec["remaining"] = max(0, rec.get("remaining", 5) - 1)
                interval = rec.get("interval", 1)
                rec["interval"] = max(1, round(interval * 2.5))
                rec["next_review"] = (date.today() + timedelta(days=rec["interval"])).isoformat()
            else:
                rec["wrong"] = rec.get("wrong", 0) + 1
                rec["interval"] = 1
                rec["next_review"] = (date.today() + timedelta(days=1)).isoformat()

        if clean:
            self.data["stats"]["correct_answers"] = self.data["stats"].get("correct_answers", 0) + 1
            self.quiz["correct"] += 1
            self._today_bucket()["correct"] = self._today_bucket().get("correct", 0) + 1
            self._add_xp(XP_SPELL_CORRECT)
            self._inc_mission("learn_words")
            msg = "Correct +12 XP"
        else:
            self.data["stats"]["wrong_answers"] = self.data["stats"].get("wrong_answers", 0) + 1
            msg = f"Got it - {q['errors']} error(s)"

        if rec is not None and rec.get("remaining", 1) <= 0:
            if word not in self.data["stats"].get("mastered_words", []):
                self.data["stats"].setdefault("mastered_words", []).append(word)
            if word in self.data["words"]:
                del self.data["words"][word]
            self._add_xp(XP_WORD_MASTERED)
            msg = f"Mastered '{word}'!"

        q["done"] = True
        p = self.pal
        self._spell_feedback.configure(text=msg,
            fg=p["green_l"] if clean else p["amber_l"])
        self._spell_paint()
        last = q["index"] >= q["total"] or not self.data["words"]
        self._spell_next.configure(text="See results" if last else "Next")
        self._spell_next.pack(pady=(4, 14))
        self.save()

    def _spell_enter(self, event=None):
        if self.quiz and self.quiz.get("done"):
            self._next_spell_question()
        return "break"

    def _show_spell_summary(self):
        for w in self._quiz_area.winfo_children():
            w.destroy()
        p = self.pal
        q = self.quiz or {}
        asked = q.get("index", 0)
        correct = q.get("correct", 0)
        acc = round(correct / asked * 100) if asked else 0

        c = self._card(self._quiz_area)
        c.pack(fill="both", expand=True)
        inner = tk.Frame(c, bg=p["card"])
        inner.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(inner, text="Spelling complete!", bg=p["card"], fg=p["text"],
                 font=self.h_font).pack(pady=(0, 8))
        tk.Label(inner, text=f"{correct}/{asked} correct  ({acc}%)",
                 bg=p["card"], fg=p["muted"], font=self.body_font).pack(pady=(0, 18))
        row = tk.Frame(inner, bg=p["card"])
        row.pack()
        self._btn(row, "Practice again", self._quiz_setup_inline).pack(side="left", padx=4)
        self._btn(row, "Dashboard", self.show_dashboard, kind="ghost").pack(side="left", padx=4)

    # ------------------------------------------------------------------
    # Typing Lab
    # ------------------------------------------------------------------
    def show_typing(self):
        self.view = "typing"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=16)

        th_row = tk.Frame(body, bg=p["bg"])
        th_row.pack(fill="x", pady=(0, 2))
        tk.Label(th_row, text="Typing Lab", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left")
        self._help_btn(th_row,
            "Paste any text, then retype it from memory.\n\n"
            "• Red highlight = mistyped word, saved to your Mistake Bank.\n"
            "• Type a mistake word correctly 3 times to clear it from the bank.\n"
            "• The heatmap below shows which keys you use most.\n\n"
            "Daily mission: type 250 words (+30 XP). Speed Demon badge: 60 WPM."
        ).pack(side="right")
        tk.Label(body, text="Paste a passage and retype it. Mistyped words are saved. "
                            "Watch the keyboard heatmap light up below.",
                 bg=p["bg"], fg=p["muted"], font=self.sub_font,
                 wraplength=700, justify="left").pack(anchor="w", pady=(2, 12))

        c = self._card(body)
        c.pack(fill="x")
        entry = tk.Text(c, height=6, wrap="word", font=self.body_font,
                        bg=p["card"], fg=p["text"],
                        insertbackground=p["text"], relief="flat",
                        padx=12, pady=10, highlightthickness=0)
        entry.pack(fill="both", expand=True, padx=12, pady=12)
        entry.focus()

        # Restore last passage
        saved_passage = self.data.get("typing_passage", "")
        if saved_passage:
            entry.insert("1.0", saved_passage)
            entry.see("end")

        def start():
            text = " ".join(entry.get("1.0", "end").split())
            if len(text) >= 2:
                self.data["typing_passage"] = text
                self.save()
                self._typing_start(text)

        self._btn(c, "Start Typing", start).pack(anchor="w", padx=12, pady=(0, 12))

        # Mistakes list
        mistakes = self.data["typing"]["mistakes"]
        if mistakes:
            tk.Frame(body, bg=p["border"], height=1).pack(fill="x", pady=(12, 6))
            tk.Label(body, text=f"Saved mistakes ({len(mistakes)})", bg=p["bg"],
                     fg=p["muted"], font=self.sub_font).pack(anchor="w")
            row = tk.Frame(body, bg=p["bg"])
            row.pack(fill="x")
            for w2, rec in list(sorted(mistakes.items()))[:8]:
                tk.Label(row, text=w2, bg=p["tile"], fg=p["text"],
                         font=self.sub_font, padx=8, pady=4).pack(side="left", padx=3, pady=3)

    def _typing_start(self, text):
        self.typing = {
            "text": text, "pos": 0, "errors": 0, "typed": 0,
            "start": None, "word_start": 0, "word_error": False,
            "session_added": set(), "key_counts": {},
        }
        self._typing_render()

    def _typing_render(self):
        self.view = "typing_run"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=12)

        # Stats bar
        self.typing_stats = tk.Label(body, text="0 WPM  ·  100%  · start typing",
                                     bg=p["bg"], fg=p["muted"], font=self.sub_font)
        self.typing_stats.pack(anchor="w", pady=(0, 6))

        # Text display
        big = pick_font(self, BODY_FONTS, 15)
        txt_card = self._card(body)
        txt_card.pack(fill="both", expand=True)
        txt = tk.Text(txt_card, wrap="word", font=big, bg=p["card"], fg=p["muted"],
                      relief="flat", padx=16, pady=14, highlightthickness=0, cursor="arrow")
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", self.typing["text"])
        txt.tag_configure("done",   foreground=p["text"])
        txt.tag_configure("cursor", background=p["primary"], foreground=p["on_primary"])
        txt.tag_configure("bad",    background=p["danger"],  foreground="#ffffff")
        txt.config(state="disabled")
        self.typing_widget = txt
        self._typing_update_tags()

        # Keyboard heatmap
        kb_card = self._card(body)
        kb_card.pack(fill="x", pady=(8, 0))
        tk.Label(kb_card, text="Key frequency heatmap", bg=p["card"],
                 fg=p["muted"], font=self.sm_font).pack(anchor="w", padx=12, pady=(6, 2))
        self._kb_canvas = tk.Canvas(kb_card, bg=p["card"], height=110,
                                    highlightthickness=0)
        self._kb_canvas.pack(fill="x", padx=12, pady=(0, 8))
        self._draw_keyboard()

        self.bind("<Key>", self._on_typing_key)
        self._blink(True)

    def _draw_keyboard(self):
        if not hasattr(self, "_kb_canvas"):
            return
        c = self._kb_canvas
        c.delete("all")
        p = self.pal
        key_counts = self.typing.get("key_counts", {}) if self.typing else {}
        max_count = max(key_counts.values(), default=1)

        key_w, key_h = 32, 28
        offsets = [0, 16, 32]
        row_y = [4, 38, 72]
        self._kb_key_items = {}

        for ri, row in enumerate(QWERTY_ROWS):
            x = offsets[ri] + 4
            y = row_y[ri]
            for ch in row:
                count = key_counts.get(ch, 0)
                t = count / max_count if max_count > 0 else 0
                if t > 0:
                    bg = lerp_color(p["tile"], p["primary"], min(t * 3, 1.0))
                else:
                    bg = p["tile"]
                rect = c.create_rectangle(x, y, x + key_w - 2, y + key_h - 2,
                                          fill=bg, outline=p["border"])
                c.create_text(x + key_w // 2 - 1, y + key_h // 2 - 1,
                              text=ch.upper(), fill=p["text"], font=self.sm_font)
                self._kb_key_items[ch] = (rect, x, y, key_w, key_h)
                x += key_w

    def _blink(self, on):
        if self.view != "typing_run" or not self.typing_widget:
            return
        p = self.pal
        try:
            self.typing_widget.tag_configure(
                "cursor",
                background=(p["primary"] if on else p["card"]),
                foreground=(p["on_primary"] if on else p["muted"]))
        except tk.TclError:
            return
        self._blink_id = self.after(530, lambda: self._blink(not on))

    def _typing_update_tags(self):
        t = self.typing_widget
        if not t:
            return
        pos = self.typing["pos"]
        n = len(self.typing["text"])
        t.tag_remove("done",   "1.0", "end")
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

        # Track heatmap
        if ch.isalpha():
            key = ch.lower()
            T["key_counts"][key] = T["key_counts"].get(key, 0) + 1
            self._update_key_color(key)

        if ch == target:
            T["pos"] = pos + 1
            self._typing_update_tags()
            if target == " ":
                self._record_typing_word(text[T["word_start"]:pos])
                T["word_start"] = T["pos"]
                T["word_error"] = False
            if T["pos"] >= len(text):
                if target != " ":
                    self._record_typing_word(text[T["word_start"]:])
                self._typing_finish()
                return "break"
        else:
            T["errors"] += 1
            T["word_error"] = True
            self._flash_typing_bad(pos)

        self._update_typing_stats_label()
        return "break"

    def _update_key_color(self, key):
        if not hasattr(self, "_kb_canvas") or not self.typing:
            return
        counts = self.typing.get("key_counts", {})
        max_c = max(counts.values(), default=1)
        item_data = getattr(self, "_kb_key_items", {}).get(key)
        if item_data is None:
            return
        rect = item_data[0]
        t = counts.get(key, 0) / max_c
        p = self.pal
        bg = lerp_color(p["tile"], p["primary"], min(t * 3, 1.0))
        try:
            self._kb_canvas.itemconfig(rect, fill=bg)
        except tk.TclError:
            pass

    def _flash_typing_bad(self, pos):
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

    def _record_typing_word(self, word):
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

    def _typing_metrics(self):
        T = self.typing
        elapsed = (time.time() - T["start"]) if T["start"] else 0
        wpm = round((T["pos"] / 5) / (elapsed / 60)) if elapsed > 0 else 0
        acc = round((T["typed"] - T["errors"]) / T["typed"] * 100) if T["typed"] else 100
        return wpm, acc, elapsed

    def _update_typing_stats_label(self):
        wpm, acc, _ = self._typing_metrics()
        if self.typing_stats:
            try:
                self.typing_stats.configure(text=f"{wpm} WPM  ·  {acc}% accuracy")
            except tk.TclError:
                pass

    def _typing_finish(self):
        self.unbind("<Key>")
        wpm, acc, elapsed = self._typing_metrics()

        # Save best WPM
        s = self._stats()
        if wpm > s.get("best_wpm", 0):
            s["best_wpm"] = wpm

        # Count words typed for mission
        word_count = len(self.typing["text"].split())
        self._inc_mission("type_words", word_count)
        self._add_xp(max(0, wpm // 10))  # small bonus based on WPM
        self._check_badges()
        self.save()

        # Result screen
        self.view = "typing_result"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=20)

        c = self._card(body)
        c.pack(fill="both", expand=True)
        inner = tk.Frame(c, bg=p["card"])
        inner.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(inner, text="Session complete!", bg=p["card"], fg=p["text"],
                 font=self.h_font).pack(pady=(0, 12))

        row = tk.Frame(inner, bg=p["card"])
        row.pack(pady=(0, 16))
        for num, label in [(str(wpm), "WPM"), (f"{acc}%", "Accuracy"), (f"{int(elapsed)}s", "Time")]:
            cell = tk.Frame(row, bg=p["card"])
            cell.pack(side="left", padx=20)
            tk.Label(cell, text=num, bg=p["card"], fg=p["text"], font=self.num_font).pack()
            tk.Label(cell, text=label, bg=p["card"], fg=p["muted"], font=self.sub_font).pack()

        added = sorted(self.typing.get("session_added", set()))
        msg = ("No new mistakes — great run!" if not added
               else "Saved: " + ", ".join(added[:8]) + (" ..." if len(added) > 8 else ""))
        tk.Label(inner, text=msg, bg=p["card"], fg=p["muted"], font=self.sub_font,
                 wraplength=460, justify="center").pack(pady=(0, 16))

        brow = tk.Frame(inner, bg=p["card"])
        brow.pack()
        self._btn(brow, "New Text",    self.show_typing).pack(side="left", padx=4)
        self._btn(brow, "Dashboard", self.show_dashboard, kind="ghost").pack(side="left", padx=4)

    # ------------------------------------------------------------------
    # Mistake Bank
    # ------------------------------------------------------------------
    def show_mistakes(self):
        self.view = "mistakes"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=16)

        hrow = tk.Frame(body, bg=p["bg"])
        hrow.pack(fill="x", pady=(0, 4))
        tk.Label(hrow, text="Mistake Bank", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left")
        self._help_btn(hrow,
            "Words you've answered wrong in MCQ or Spelling, sorted by error count.\n\n"
            "• Click any row to review its definition.\n"
            "• Answer a word correctly in practice and it moves down the list.\n\n"
            "Review your top mistakes here before starting a new session."
        ).pack(side="left", padx=6)
        search_var = tk.StringVar()
        search_entry = self._entry(hrow, textvariable=search_var, width=22)
        search_entry.pack(side="right", ipady=4)
        tk.Label(hrow, text="Search:", bg=p["bg"], fg=p["muted"],
                 font=self.sub_font).pack(side="right", padx=(0, 6))

        tk.Label(body, text="Words where you've chosen the wrong answer in MCQ or Spelling.",
                 bg=p["bg"], fg=p["muted"], font=self.sub_font).pack(anchor="w", pady=(0, 10))

        mistake_words = [(w, r) for w, r in self.data["words"].items()
                         if r.get("wrong", 0) > 0]
        mistake_words.sort(key=lambda wr: wr[1].get("wrong", 0), reverse=True)

        if not mistake_words:
            self._empty_screen("No mistakes yet",
                               "Keep practicing — mistakes will appear here.", inside=body)
            return

        hdr = tk.Frame(body, bg=p["card2"],
                       highlightthickness=1, highlightbackground=p["border"])
        hdr.pack(fill="x")
        for txt, w2 in [("Word", 18), ("Wrong", 7), ("Last Wrong Choice", 26),
                        ("Definition", 32), ("", 8)]:
            tk.Label(hdr, text=txt, bg=p["card2"], fg=p["muted"],
                     font=self.sm_font, width=w2, anchor="w").pack(
                side="left", padx=6, pady=6)

        scroll_outer, _, rows_frame = self._scrollable(body)
        scroll_outer.pack(fill="both", expand=True, pady=(0, 16))

        def _build_rows(query=""):
            for w in rows_frame.winfo_children():
                w.destroy()
            shown = [(wrd, rec) for wrd, rec in mistake_words
                     if query.lower() in wrd.lower()] if query else mistake_words
            if not shown:
                tk.Label(rows_frame, text="No matches.", bg=p["bg"],
                         fg=p["muted"], font=self.sub_font).pack(pady=20)
                return
            for word, rec in shown:
                row = tk.Frame(rows_frame, bg=p["card"],
                               highlightthickness=1, highlightbackground=p["border"],
                               cursor="hand2")
                row.pack(fill="x", pady=1)
                wrong_choice = rec.get("last_wrong_choice", "—")
                correct_def  = (rec.get("meaning") or "—")
                tk.Label(row, text=word, bg=p["card"], fg=p["primary_xl"],
                         font=self.bold_font, width=18, anchor="w").pack(
                    side="left", padx=8, pady=7)
                tk.Label(row, text=str(rec.get("wrong", 0)), bg=p["card"],
                         fg=p["danger_l"], font=self.body_font, width=7, anchor="w").pack(
                    side="left", padx=6)
                tk.Label(row, text=wrong_choice[:30], bg=p["card"], fg=p["amber_l"],
                         font=self.sub_font, width=26, anchor="w").pack(side="left", padx=6)
                tk.Label(row, text=correct_def[:34], bg=p["card"], fg=p["text2"],
                         font=self.sub_font, width=32, anchor="w").pack(side="left", padx=6)
                self._btn(row, "Detail",
                          lambda wrd=word: self._word_detail_popup(wrd, self.show_mistakes),
                          kind="ghost", font=self.sm_font).pack(side="right", padx=8)
                row.bind("<Button-1>",
                         lambda e, wrd=word: self._word_detail_popup(wrd, self.show_mistakes))
                row.bind("<Enter>",
                         lambda e, r=row: r.configure(bg=p["tile"]) or
                         [c.configure(bg=p["tile"]) for c in r.winfo_children()
                          if isinstance(c, tk.Label)])
                row.bind("<Leave>",
                         lambda e, r=row: r.configure(bg=p["card"]) or
                         [c.configure(bg=p["card"]) for c in r.winfo_children()
                          if isinstance(c, tk.Label)])

        _build_rows()
        search_var.trace_add("write", lambda *_: _build_rows(search_var.get()))

    def _word_detail_popup(self, word, refresh_cmd=None):
        rec = self.data["words"].get(word)
        if rec is None:
            return
        p = self.pal
        pop = tk.Toplevel(self)
        pop.title(word)
        pop.geometry("500x430")
        pop.configure(bg=p["surface"])
        pop.resizable(False, False)
        pop.transient(self)
        pop.grab_set()

        wrap = tk.Frame(pop, bg=p["surface"],
                        highlightthickness=1, highlightbackground=p["border"])
        wrap.pack(fill="both", expand=True, padx=14, pady=14)

        # Word heading
        tk.Label(wrap, text=word, bg=p["surface"], fg=p["primary_xl"],
                 font=self.h_font).pack(anchor="w", padx=20, pady=(18, 4))

        meaning = rec.get("meaning") or "No definition saved."
        meaning_lbl = tk.Label(wrap, text=meaning, bg=p["surface"], fg=p["text2"],
                               font=self.sub_font, wraplength=440,
                               justify="left")
        meaning_lbl.pack(anchor="w", padx=20, pady=(0, 12))

        tk.Frame(wrap, bg=p["border"], height=1).pack(fill="x", padx=20)

        # Stats grid
        stats_row = tk.Frame(wrap, bg=p["surface"])
        stats_row.pack(fill="x", padx=20, pady=14)
        today = date.today().isoformat()
        attempts = rec.get("attempts", 0)
        wrong    = rec.get("wrong", 0)
        err_rate = f"{round(wrong/attempts*100)}%" if attempts else "—"
        nr = rec.get("next_review", today)
        nr_str = "Due today" if nr <= today else nr
        for val, lbl in [
            (str(attempts),                   "Attempts"),
            (str(wrong),                      "Wrong"),
            (err_rate,                        "Error rate"),
            (f"{rec.get('interval', 1)}d",    "SRS interval"),
            (nr_str,                          "Next review"),
        ]:
            col = tk.Frame(stats_row, bg=p["surface"])
            col.pack(side="left", expand=True)
            tk.Label(col, text=val, bg=p["surface"], fg=p["text"],
                     font=self.bold_font).pack()
            tk.Label(col, text=lbl, bg=p["surface"], fg=p["muted"],
                     font=self.sm_font).pack()

        if rec.get("last_wrong_choice"):
            tk.Frame(wrap, bg=p["border"], height=1).pack(fill="x", padx=20)
            tk.Label(wrap, text=f"Last wrong choice:  {rec['last_wrong_choice']}",
                     bg=p["surface"], fg=p["amber"], font=self.sub_font).pack(
                anchor="w", padx=20, pady=8)

        tk.Frame(wrap, bg=p["border"], height=1).pack(fill="x", padx=20)

        btn_row = tk.Frame(wrap, bg=p["surface"])
        btn_row.pack(pady=14)

        def _do_delete():
            if word in self.data["words"]:
                del self.data["words"][word]
                self.save()
            pop.destroy()
            if refresh_cmd:
                refresh_cmd()

        self._btn(btn_row, "Edit",
                  lambda: self._word_edit_dialog(word, rec, pop, refresh_cmd)).pack(
            side="left", padx=5)
        self._btn(btn_row, "Delete", _do_delete, kind="danger").pack(side="left", padx=5)
        self._btn(btn_row, "Close", pop.destroy, kind="ghost").pack(side="left", padx=5)

    def _word_edit_dialog(self, word, rec, parent_popup, refresh_cmd=None):
        p = self.pal
        dlg = tk.Toplevel(self)
        dlg.title(f"Edit: {word}")
        dlg.geometry("400x300")
        dlg.configure(bg=p["surface"])
        dlg.resizable(False, False)
        dlg.transient(parent_popup)
        dlg.grab_set()

        wrap = tk.Frame(dlg, bg=p["surface"])
        wrap.pack(fill="both", expand=True, padx=20, pady=20)

        tk.Label(wrap, text=f"Editing:  {word}", bg=p["surface"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", pady=(0, 14))

        tk.Label(wrap, text="Definition / Meaning:", bg=p["surface"],
                 fg=p["muted"], font=self.sub_font).pack(anchor="w")
        meaning_var = tk.StringVar(value=rec.get("meaning") or "")
        meaning_entry = self._entry(wrap, textvariable=meaning_var)
        meaning_entry.pack(fill="x", ipady=4, pady=(2, 12))

        tk.Label(wrap, text="Remaining repetitions:", bg=p["surface"],
                 fg=p["muted"], font=self.sub_font).pack(anchor="w")
        rem_var = tk.StringVar(value=str(rec.get("remaining", 5)))
        rem_entry = self._entry(wrap, textvariable=rem_var, width=8)
        rem_entry.pack(anchor="w", ipady=4, pady=(2, 16))

        def _save():
            rec["meaning"] = meaning_var.get().strip() or rec.get("meaning")
            try:
                rec["remaining"] = max(0, int(rem_var.get()))
            except ValueError:
                pass
            self.save()
            dlg.destroy()
            parent_popup.destroy()
            if refresh_cmd:
                refresh_cmd()

        brow = tk.Frame(wrap, bg=p["surface"])
        brow.pack()
        self._btn(brow, "Save", _save).pack(side="left", padx=5)
        self._btn(brow, "Cancel", dlg.destroy, kind="ghost").pack(side="left", padx=5)

    # ------------------------------------------------------------------
    # Progress
    # ------------------------------------------------------------------
    def show_progress(self):
        self.view = "progress"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal
        s = self._stats()
        hist = s.get("history", {})

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=16)

        ph_row = tk.Frame(body, bg=p["bg"])
        ph_row.pack(fill="x", pady=(0, 12))
        tk.Label(ph_row, text="Progress", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left")
        self._help_btn(ph_row,
            "Your learning stats and XP history.\n\n"
            "• Heatmap — 7-week calendar, darker = more questions that day.\n"
            "• XP earned: MCQ +8, Spelling +12, Mastered +25, Mission +30.\n"
            "• Level bar shows XP needed for your next level (10 levels total).\n\n"
            "Study every day to keep your streak alive."
        ).pack(side="right")

        active_days = sum(1 for v in hist.values() if v.get("questions", 0) > 0)
        total_q = s.get("total_questions", 0)
        acc = round(s.get("correct_answers", 0) / total_q * 100) if total_q else 0
        mastered = len(s.get("mastered_words", []))
        xp = s.get("xp", 0)
        lvl = s.get("level", 0)
        _, xp_in, xp_need = self._xp_progress()

        strip = tk.Frame(body, bg=p["bg"])
        strip.pack(fill="x", pady=(0, 16))
        strip.columnconfigure((0, 1, 2, 3), weight=1, uniform="ps")
        for ci, (val, lbl) in enumerate([
            (str(active_days), "Active Days"),
            (f"{acc}%",        "Accuracy"),
            (str(mastered),    "Mastered"),
            (f"{xp} XP",       f"Level {lvl}"),
        ]):
            cc = self._card(strip)
            cc.grid(row=0, column=ci, sticky="nsew", padx=3)
            tk.Label(cc, text=val, bg=p["card"], fg=p["text"],
                     font=self.num_font).pack(anchor="w", padx=14, pady=(12, 2))
            tk.Label(cc, text=lbl, bg=p["card"], fg=p["muted"],
                     font=self.sub_font).pack(anchor="w", padx=14, pady=(0, 12))

        # ---- Activity Heatmap (7 weeks × 7 days) ----
        hm_card = self._card(body)
        hm_card.pack(fill="x", pady=(0, 12))
        tk.Label(hm_card, text="Activity (last 7 weeks)", bg=p["card"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", padx=16, pady=(10, 4))
        cell_sz, gap = 18, 2
        cols_w = 7 * (cell_sz + gap)
        rows_h = 7 * (cell_sz + gap)
        hm_canvas = tk.Canvas(hm_card, bg=p["card"], width=cols_w, height=rows_h + 20,
                              highlightthickness=0)
        hm_canvas.pack(anchor="w", padx=16, pady=(0, 10))
        today_d = date.today()
        # day-of-week offset: Monday=0, Sunday=6
        dow_today = today_d.weekday()  # 0=Mon … 6=Sun
        for week_col in range(7):
            for dow_row in range(7):
                # week_col 0 = 6 weeks ago, 6 = this week
                # dow_row 0 = Mon, 6 = Sun
                days_back = (6 - week_col) * 7 + (dow_today - dow_row)
                d = today_d - timedelta(days=days_back)
                if d > today_d:
                    continue
                q_count = hist.get(d.isoformat(), {}).get("questions", 0)
                color = lerp_color(p["border"], p["primary"], min(q_count / 10.0, 1.0))
                x0 = week_col * (cell_sz + gap)
                y0 = dow_row * (cell_sz + gap)
                hm_canvas.create_rectangle(x0, y0, x0 + cell_sz, y0 + cell_sz,
                                           fill=color, outline="")
        days_labels = ["M", "T", "W", "T", "F", "S", "S"]
        for i, lbl in enumerate(days_labels):
            hm_canvas.create_text(cols_w + 14, i * (cell_sz + gap) + cell_sz // 2,
                                  text=lbl, fill=p["muted"], font=self.sm_font)

        # ---- Personal Records ----
        pr_frame = tk.Frame(body, bg=p["bg"])
        pr_frame.pack(fill="x", pady=(0, 12))
        pr_frame.columnconfigure((0, 1, 2, 3), weight=1, uniform="pr")
        longest_streak = _streak_from_hist(s)
        best_day_q = max((v.get("questions", 0) for v in hist.values()), default=0)
        best_wpm = s.get("best_wpm", 0)
        total_xp = xp
        for ci, (val, lbl) in enumerate([
            (str(longest_streak), "Longest Streak"),
            (str(best_day_q),     "Best Day (Q)"),
            (f"{best_wpm} WPM",   "Best WPM"),
            (f"{total_xp} XP",    "Total XP"),
        ]):
            cc = self._card(pr_frame)
            cc.grid(row=0, column=ci, sticky="nsew", padx=3)
            tk.Label(cc, text=val, bg=p["card"], fg=p["primary_xl"],
                     font=self.num_font).pack(anchor="w", padx=14, pady=(10, 2))
            tk.Label(cc, text=lbl, bg=p["card"], fg=p["muted"],
                     font=self.sub_font).pack(anchor="w", padx=14, pady=(0, 10))

        # XP level progress bar
        xp_card = self._card(body)
        xp_card.pack(fill="x", pady=(0, 12))
        xp_inner = tk.Frame(xp_card, bg=p["card"])
        xp_inner.pack(fill="x", padx=16, pady=10)
        tk.Label(xp_inner, text=f"Level {lvl}  →  Level {lvl + 1}  ({xp_in}/{xp_need} XP)",
                 bg=p["card"], fg=p["text"], font=self.sub_font).pack(anchor="w", pady=(0, 4))
        xp_bg = tk.Frame(xp_inner, bg=p["border"], height=8)
        xp_bg.pack(fill="x")

        def _draw_xp_bar(f=xp_bg):
            f.update_idletasks()
            frac = min(xp_in / xp_need, 1.0) if xp_need > 0 else 1.0
            fill_w = max(4, int(f.winfo_width() * frac))
            tk.Frame(f, bg=p["primary"], height=8, width=fill_w).place(x=0, y=0)
        xp_card.after(60, _draw_xp_bar)

        # 30-day chart
        chart_card = self._card(body)
        chart_card.pack(fill="both", expand=True)
        tk.Label(chart_card, text="Last 30 days", bg=p["card"], fg=p["text"],
                 font=self.bold_font).pack(anchor="w", padx=16, pady=(14, 0))

        days = [date.today() - timedelta(days=i) for i in range(29, -1, -1)]
        series = [(d, hist.get(d.isoformat(), {"questions": 0, "correct": 0})) for d in days]

        canvas = tk.Canvas(chart_card, bg=p["card"], highlightthickness=0, height=200)
        canvas.pack(fill="both", expand=True, padx=16, pady=(8, 16))
        canvas.bind("<Configure>", lambda e: self._draw_chart(canvas, series))

    def _draw_chart(self, canvas, series):
        p = self.pal
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w < 10:
            return
        ml, mr, mt, mb = 8, 8, 8, 24
        plot_w = w - ml - mr
        plot_h = h - mt - mb
        x0, y0 = ml, mt

        if not any(v.get("questions", 0) for _, v in series):
            canvas.create_text(w / 2, h / 2,
                               text="No practice yet.",
                               fill=p["muted"], font=self.sub_font)
            return

        max_q = max(max((v.get("questions", 0) for _, v in series), default=1), 1)
        n = len(series)
        slot = plot_w / n
        bw = max(slot * 0.55, 2)

        for frac in (0.25, 0.5, 0.75, 1.0):
            gy = y0 + plot_h * (1 - frac)
            canvas.create_line(x0, gy, x0 + plot_w, gy,
                               fill=p["border"], dash=(4, 6))

        points = []
        for i, (d, v) in enumerate(series):
            cx = x0 + slot * (i + 0.5)
            q = v.get("questions", 0)
            bh = plot_h * (q / max_q)
            if bh > 1:
                top = y0 + plot_h - bh
                r = min(3, bh / 2)
                canvas.create_rectangle(cx - bw / 2, top + r, cx + bw / 2, y0 + plot_h,
                                        fill=p["primary"], outline="")
                canvas.create_oval(cx - bw / 2, top, cx + bw / 2, top + r * 2,
                                   fill=p["primary"], outline="")
            if q:
                rate = v.get("correct", 0) / q
                points.append((cx, y0 + plot_h * (1 - rate)))
            if i % 5 == 0:
                try:
                    canvas.create_text(cx, y0 + plot_h + 14,
                                       text=d.strftime("%-d %b"),
                                       fill=p["muted"], font=self.sub_font)
                except Exception:
                    canvas.create_text(cx, y0 + plot_h + 14,
                                       text=d.strftime("%d %b"),
                                       fill=p["muted"], font=self.sub_font)

        if len(points) > 1:
            flat = [c for pt in points for c in pt]
            canvas.create_line(*flat, fill=p["amber"], width=2, smooth=True)
        for cx, cy in points:
            canvas.create_oval(cx - 3, cy - 3, cx + 3, cy + 3,
                               fill=p["amber"], outline=p["card"], width=2)

    # ------------------------------------------------------------------
    # Add Word
    # ------------------------------------------------------------------
    def show_add(self):
        self.view = "add"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=16)

        ah_row = tk.Frame(body, bg=p["bg"])
        ah_row.pack(fill="x", pady=(0, 8))
        tk.Label(ah_row, text="Add a Word", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left")
        self._help_btn(ah_row,
            "Add one word at a time to your study deck.\n\n"
            "1. Type the word and press Tab — definition auto-fills (offline).\n"
            "2. Edit the definition if needed.\n"
            "3. Set repetitions: 3 = almost know it, 5 = new word, 10 = very hard.\n"
            "4. Press Add.\n\n"
            "To add many words at once, use Import instead."
        ).pack(side="right")

        c = self._card(body)
        c.pack(fill="x")
        tk.Label(c, text="Add a Word", bg=p["card"], fg=p["text"],
                 font=self.h_font).pack(anchor="w", padx=20, pady=(18, 10))

        tk.Label(c, text="Word", bg=p["card"], fg=p["muted"],
                 font=self.sub_font).pack(anchor="w", padx=20)
        word_e = self._entry(c)
        word_e.pack(fill="x", padx=20, ipady=7, pady=(2, 8))
        word_e.focus()

        lookup_status = tk.Label(c, text="Tab out of the word field to auto-fetch its definition.",
                                 bg=p["card"], fg=p["subtle"], font=self.sub_font)
        lookup_status.pack(anchor="w", padx=20)

        tk.Label(c, text="Definition / Meaning  (auto-filled or type your own)",
                 bg=p["card"], fg=p["muted"], font=self.sub_font).pack(anchor="w", padx=20, pady=(8, 0))
        meaning_e = self._entry(c)
        meaning_e.pack(fill="x", padx=20, ipady=7, pady=(2, 8))

        tk.Label(c, text="Repetitions to master", bg=p["card"], fg=p["muted"],
                 font=self.sub_font).pack(anchor="w", padx=20)
        rep_e = self._entry(c)
        rep_e.insert(0, "5")
        rep_e.pack(fill="x", padx=20, ipady=7, pady=(2, 12))

        result_lbl = tk.Label(c, text="", bg=p["card"], fg=p["muted"],
                              font=self.sub_font, wraplength=560, justify="left")
        result_lbl.pack(anchor="w", padx=20, pady=(0, 10))

        def _fetch_meaning(event=None):
            word = word_e.get().strip().lower()
            if not word:
                return
            # Don't re-fetch if user already typed something in meaning_e
            if meaning_e.get().strip():
                return
            lookup_status.configure(text="Fetching definition...", fg=p["muted"])
            def _worker():
                result = dictionary.lookup(word)
                def _done():
                    if result:
                        meaning_e.delete(0, "end")
                        meaning_e.insert(0, result)
                        lookup_status.configure(text="Definition found. Edit it if needed.",
                                                fg=p["green_l"])
                    else:
                        lookup_status.configure(
                            text="Not found online or offline — type your own definition above.",
                            fg=p["amber"])
                try:
                    self.after(0, _done)
                except tk.TclError:
                    pass
            threading.Thread(target=_worker, daemon=True).start()

        word_e.bind("<FocusOut>", _fetch_meaning)
        word_e.bind("<Return>", lambda e: (meaning_e.focus(), _fetch_meaning()))

        def add():
            word = word_e.get().strip().lower()
            if not word:
                result_lbl.configure(text="Type a word first.", fg=p["danger"])
                return
            if word in self.data["words"]:
                result_lbl.configure(text=f"'{word}' is already in your list.", fg=p["danger"])
                return
            try:
                rep = int(rep_e.get())
            except ValueError:
                rep = 5
            meaning = meaning_e.get().strip() or None
            self.data["words"][word] = importer.new_word(rep, meaning)
            self._check_badges()
            self.save()
            word_e.delete(0, "end")
            meaning_e.delete(0, "end")
            lookup_status.configure(text="Tab out of the word field to auto-fetch its definition.",
                                    fg=p["subtle"])
            result_lbl.configure(
                text=f"Added '{word}'." + (f"  Meaning: {meaning[:60]}" if meaning else "  No meaning saved yet."),
                fg=p["green_l"])
            word_e.focus()

        self._btn(c, "Add Word", add).pack(anchor="w", padx=20, pady=(0, 18))

    # ------------------------------------------------------------------
    # Import
    # ------------------------------------------------------------------
    def show_import(self):
        self.view = "import"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=16)

        ih_row = tk.Frame(body, bg=p["bg"])
        ih_row.pack(fill="x", pady=(0, 8))
        tk.Label(ih_row, text="Import / Export", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left")
        self._help_btn(ih_row,
            "Import a CSV or Excel file to add words in bulk.\n\n"
            "• Required column: word\n"
            "• Optional columns: meaning, repetition (defaults to 5)\n"
            "• Duplicate words are skipped — progress is never overwritten.\n\n"
            "Use Export to download your full word list as a CSV backup."
        ).pack(side="right")

        c = self._card(body)
        c.pack(fill="x")
        tk.Label(c, text="Import Vocabulary", bg=p["card"], fg=p["text"],
                 font=self.h_font).pack(anchor="w", padx=20, pady=(18, 6))
        tk.Label(c, text="CSV or Excel (.xlsx). Columns: word (required), repetition, meaning.\n"
                          "Existing words are skipped so progress is never reset.",
                 bg=p["card"], fg=p["muted"], font=self.sub_font,
                 wraplength=600, justify="left").pack(anchor="w", padx=20)

        result_lbl = tk.Label(c, text="", bg=p["card"], fg=p["muted"],
                              font=self.sub_font, wraplength=560, justify="left")
        result_lbl.pack(anchor="w", padx=20, pady=10)

        def pick():
            path = filedialog.askopenfilename(
                filetypes=[("Vocab files", "*.csv *.xlsx"), ("All files", "*.*")])
            if not path:
                return
            try:
                incoming = importer.import_words(path)
            except (FileNotFoundError, ValueError, RuntimeError) as err:
                result_lbl.configure(text=f"Import failed: {err}", fg=p["danger"])
                return
            added = 0
            for w, rec in incoming.items():
                if w not in self.data["words"]:
                    self.data["words"][w] = rec
                    added += 1
            self._check_badges()
            self.save()
            result_lbl.configure(
                text=f"Imported {added} new words ({len(incoming) - added} already existed).",
                fg=p["green_l"])

        self._btn(c, "Choose File...", pick).pack(anchor="w", padx=20, pady=(0, 18))

        tk.Frame(c, bg=self.pal["border"], height=1).pack(fill="x", padx=20, pady=(0, 10))
        tk.Label(c, text="Export your word list to CSV for backup or sharing.",
                 bg=p["card"], fg=p["muted"], font=self.sub_font).pack(anchor="w", padx=20)

        export_status = tk.Label(c, text="", bg=p["card"], fg=p["muted"],
                                 font=self.sub_font, wraplength=560, justify="left")
        export_status.pack(anchor="w", padx=20, pady=(4, 4))

        def export():
            path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV", "*.csv")],
                initialfile=f"{self.profile}_words.csv")
            if not path:
                return
            try:
                with open(path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(["word", "meaning", "attempts", "wrong",
                                     "remaining", "interval", "next_review"])
                    for word, rec in sorted(self.data["words"].items()):
                        writer.writerow([
                            word,
                            rec.get("meaning", ""),
                            rec.get("attempts", 0),
                            rec.get("wrong", 0),
                            rec.get("remaining", 5),
                            rec.get("interval", 1),
                            rec.get("next_review", ""),
                        ])
                    for word in sorted(self._stats().get("mastered_words", [])):
                        writer.writerow([word, "", "", "", "", "", "mastered"])
                export_status.configure(
                    text=f"Exported to {os.path.basename(path)}.", fg=p["green_l"])
            except Exception as err:
                export_status.configure(text=f"Export failed: {err}", fg=p["danger"])

        self._btn(c, "Export Words", export, kind="ghost").pack(anchor="w", padx=20, pady=(0, 18))

    # ------------------------------------------------------------------
    # Word Games
    # ------------------------------------------------------------------
    GAMES = [
        ("collocation", "Collocation Constellation", "✦",
         "Pick every word that naturally pairs with the target word.",
         "TOEFL writing  ·  collocational accuracy"),
        ("paraphrase",  "Paraphrase Duel",  "≡",
         "Read an academic definition and identify the matching word.",
         "TOEFL reading  ·  vocabulary in context"),
        ("bridge",      "Bridge the Idea",  "→",
         "Choose the discourse connector that logically links two sentences.",
         "TOEFL writing  ·  cohesion & coherence"),
    ]

    def show_games(self):
        self.view = "games"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=24, pady=20)

        wgh_row = tk.Frame(body, bg=p["bg"])
        wgh_row.pack(fill="x", pady=(0, 2))
        tk.Button(wgh_row, text="← Practice", command=self.show_practice,
                  bg=p["bg"], fg=p["muted"], activebackground=p["bg"],
                  relief="flat", bd=0, font=self.sm_font, cursor="hand2").pack(side="left")
        self._help_btn(wgh_row,
            "3 TOEFL-style mini-games. Pick one, choose difficulty, play.\n\n"
            "• Collocation — pick words that naturally pair with the target.\n"
            "• Paraphrase Duel — match a definition to the right word.\n"
            "• Bridge the Idea — choose the connector that links two sentences.\n\n"
            "Finish a set to earn a grade: S A B C D."
        ).pack(side="right")
        tk.Label(wgh_row, text="Word Games", bg=p["bg"], fg=p["text"],
                 font=self.h_font).pack(side="left", padx=8)
        sub = tk.Label(body,
                       text="Activate TOEFL vocabulary in interactive, context-rich challenges.",
                       bg=p["bg"], fg=p["muted"], font=self.sub_font, anchor="w")
        sub.pack(anchor="w", pady=(2, 20))
        self._register_label(sub, 0.88)

        grid = tk.Frame(body, bg=p["bg"])
        grid.pack(fill="both", expand=True)
        grid.columnconfigure((0, 1), weight=1, uniform="g")
        grid.rowconfigure((0, 1), weight=1, uniform="g")

        for i, (key, title, icon, desc, ctx) in enumerate(self.GAMES):
            c = self._card(grid)
            c.grid(row=i // 2, column=i % 2, sticky="nsew", padx=8, pady=8)
            self._hover_card(c)

            inner = tk.Frame(c, bg=p["card"])
            inner.pack(fill="both", expand=True, padx=20, pady=18)

            hrow = tk.Frame(inner, bg=p["card"])
            hrow.pack(fill="x", pady=(0, 10))
            tk.Label(hrow, text=icon, bg=p["primary"], fg=p["on_primary"],
                     font=self.bold_font, padx=10, pady=5).pack(side="left")
            tk.Label(hrow, text=title, bg=p["card"], fg=p["text"],
                     font=self.bold_font).pack(side="left", padx=(12, 0))

            dl = tk.Label(inner, text=desc, bg=p["card"], fg=p["text2"],
                          font=self.body_font, wraplength=280, justify="left", anchor="w")
            dl.pack(anchor="w")
            self._register_label(dl, 0.33)

            cl = tk.Label(inner, text=ctx, bg=p["card"], fg=p["muted"],
                          font=self.sm_font, wraplength=280, justify="left", anchor="w")
            cl.pack(anchor="w", pady=(4, 14))
            self._register_label(cl, 0.33)

            self._btn(inner, "Play  →",
                      lambda k=key: self._show_game_difficulty(k)).pack(anchor="w")

    def _show_game_difficulty(self, key):
        self.view = "game_setup"
        self.game = {"key": key}
        self._clear_content()
        self._draw_sidebar()
        p = self.pal
        title = next(t for k, t, *_ in self.GAMES if k == key)
        icon  = next(ic for k, _, ic, *_ in self.GAMES if k == key)
        desc  = next(d for k, _, _, d, *_ in self.GAMES if k == key)

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True)

        card = tk.Frame(body, bg=p["card"],
                        highlightthickness=1, highlightbackground=p["border"])
        card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.55, relheight=0.62)

        tk.Label(card, text=icon, bg=p["primary"], fg=p["on_primary"],
                 font=self.num_font, padx=20, pady=10).pack(pady=(32, 0))
        tk.Label(card, text=title, bg=p["card"], fg=p["text"],
                 font=self.h_font).pack(pady=(12, 4))
        dl = tk.Label(card, text=desc, bg=p["card"], fg=p["muted"],
                      font=self.sub_font, wraplength=340, justify="center")
        dl.pack(pady=(0, 24))
        self._register_label(dl, 0.45)

        tk.Label(card, text="Choose a difficulty", bg=p["card"], fg=p["subtle"],
                 font=self.sm_font).pack(pady=(0, 10))

        diff_row = tk.Frame(card, bg=p["card"])
        diff_row.pack(pady=(0, 16))
        for lvl, kind in [("Easy", "success"), ("Medium", "primary"),
                          ("Hard", "danger"), ("Random", "ghost")]:
            self._btn(diff_row, lvl,
                      lambda lv=lvl.lower(): self._start_game(key, lv),
                      kind=kind).pack(side="left", padx=5)

        self._btn(card, "← Back", self.show_games, kind="ghost").pack(pady=(4, 20))

    def _start_game(self, key, difficulty):
        if key in ("collocation", "bridge"):
            src = gdata.COLLOCATIONS if key == "collocation" else gdata.BRIDGES
            pool = gdata.by_difficulty(src, difficulty)[:]
            random.shuffle(pool)
        else:
            pool = gdata.pick_words(difficulty, GAME_ROUNDS)
        self.game = {
            "key": key, "difficulty": difficulty, "round": 0,
            "total": min(GAME_ROUNDS, len(pool)) or 1,
            "score": 0, "pool": pool,
        }
        self.view = "game_play"
        self._next_game_round()

    def _next_game_round(self):
        g = self.game
        if g["round"] >= g["total"] or g["round"] >= len(g["pool"]):
            self._render_game_over()
            return
        item = g["pool"][g["round"]]
        g["data"] = self._build_game_round(g["key"], item, g["difficulty"])
        g["answered"] = False
        g["round"] += 1
        self._render_game()

    def _build_game_round(self, key, item, diff):
        if key == "collocation":
            chips = item["good"] + item["bad"]
            random.shuffle(chips)
            return {"word": item["word"], "good": set(item["good"]),
                    "chips": chips, "selected": set()}
        if key == "bridge":
            opts = item["options"][:]
            random.shuffle(opts)
            return {"a": item["a"], "b": item["b"],
                    "answer": item["answer"], "options": opts}
        if key == "paraphrase":
            answer = item["word"]
            distractors = [w["word"] for w in gdata.pick_words(diff, 8)
                           if w["word"] != answer][:3]
            opts = distractors + [answer]
            random.shuffle(opts)
            pos, clean = self._clean_def(item)
            example = (item.get("example") or "").strip()
            return {"definition": clean, "pos": pos, "example": example,
                    "answer": answer, "options": opts}

    def _render_game(self):
        g = self.game
        self._clear_content()
        self._draw_sidebar()
        p = self.pal

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=16)

        # Header: game name · round · score
        hdr = tk.Frame(body, bg=p["bg"])
        hdr.pack(fill="x", pady=(0, 8))
        title = next(t for k, t, *_ in self.GAMES if k == g["key"])
        tk.Label(hdr, text=title, bg=p["bg"], fg=p["muted"],
                 font=self.sub_font).pack(side="left")
        tk.Label(hdr, text=f"Score  {g['score']}", bg=p["bg"],
                 fg=p["primary_xl"], font=self.bold_font).pack(side="right")
        tk.Label(hdr, text=f"Round {g['round']} / {g['total']}", bg=p["bg"],
                 fg=p["text2"], font=self.bold_font).pack(side="right", padx=(0, 16))

        # Round progress dots
        dots = tk.Frame(body, bg=p["bg"])
        dots.pack(fill="x", pady=(0, 12))
        for i in range(g["total"]):
            tk.Frame(dots, bg=p["primary"] if i < g["round"] else p["border"],
                     width=28, height=4).pack(side="left", padx=2)

        # Game card
        c = self._card(body)
        c.pack(fill="both", expand=True)

        content = tk.Frame(c, bg=p["card"])
        content.pack(fill="both", expand=True, padx=24, pady=18)
        getattr(self, f"_render_{g['key']}")(content)

        self.game_feedback = tk.Label(c, text="", bg=p["card"],
                                      fg=p["muted"], font=self.bold_font, wraplength=560)
        self.game_feedback.pack(pady=(6, 2))
        self._register_label(self.game_feedback, 0.72)

        next_txt = "See results" if g["round"] >= g["total"] else "Next  →"
        self.game_next = self._btn(c, next_txt, self._next_game_round)
        if g.get("answered"):
            self.game_next.pack(pady=(4, 18))
        else:
            self.game_next.pack_forget()
        self.bind("<Return>",
                  lambda e: self._next_game_round() if self.game.get("answered") else None)

    def _after_game_answer(self, text, color):
        g = self.game
        g["answered"] = True
        self.game_feedback.configure(text=text, fg=color)
        next_txt = "See results" if g["round"] >= g["total"] else "Next  →"
        self.game_next.configure(text=next_txt)
        self.game_next.pack(pady=(4, 18))
        self.game_next.focus()

    def _option_btn(self, parent, text, command, wraplength=220):
        p = self.pal
        b = tk.Button(parent, text=text, command=command, font=self.body_font,
                      bg=p["tile"], fg=p["text"],
                      activebackground=p["tile_h"], activeforeground=p["text"],
                      relief="flat", bd=0, padx=16, pady=12,
                      cursor="hand2", wraplength=wraplength, justify="center")
        b.bind("<Enter>", lambda e: b.configure(bg=p["tile_h"]))
        b.bind("<Leave>", lambda e: b.configure(bg=b._base_bg
               if hasattr(b, "_base_bg") else p["tile"]))
        b._base_bg = p["tile"]
        return b

    # ── Collocation ──────────────────────────────────────────────────
    def _render_collocation(self, frame):
        p = self.pal
        d = self.game["data"]

        tk.Label(frame, text=d["word"], bg=p["card"], fg=p["primary_xl"],
                 font=self.h_font).pack(pady=(8, 2))
        instr = tk.Label(frame,
                         text=f'Select ALL words that naturally pair with  "{d["word"]}"',
                         bg=p["card"], fg=p["muted"], font=self.sub_font)
        instr.pack(pady=(0, 14))
        self._register_label(instr, 0.7)

        chips_f = tk.Frame(frame, bg=p["card"])
        chips_f.pack(fill="x")
        self.coll_chips = {}
        cols = max(3, min(5, len(d["chips"])))
        for ci, word in enumerate(d["chips"]):
            lab = tk.Label(chips_f, text=word, bg=p["tile"], fg=p["text"],
                           font=self.body_font, padx=14, pady=9, cursor="hand2")
            lab.grid(row=ci // cols, column=ci % cols, padx=5, pady=5, sticky="ew")
            chips_f.columnconfigure(ci % cols, weight=1)
            lab.bind("<Button-1>", lambda e, w=word: self._coll_toggle(w))
            lab.bind("<Enter>",
                     lambda e, l=lab, w=word: l.configure(bg=p["tile_h"])
                     if w not in self.game["data"]["selected"] else None)
            lab.bind("<Leave>",
                     lambda e, l=lab, w=word: l.configure(
                         bg=p["primary"] if w in self.game["data"]["selected"]
                         else p["tile"]))
            self.coll_chips[word] = lab

        self._btn(frame, "Check answers", self._coll_check).pack(pady=(16, 6))

    def _coll_toggle(self, word):
        if self.game.get("answered"):
            return
        sel = self.game["data"]["selected"]
        p = self.pal
        if word in sel:
            sel.discard(word)
            self.coll_chips[word].config(bg=p["tile"], fg=p["text"])
        else:
            sel.add(word)
            self.coll_chips[word].config(bg=p["primary"], fg=p["on_primary"])

    def _coll_check(self):
        if self.game.get("answered"):
            return
        d = self.game["data"]
        p = self.pal
        correct = d["selected"] & d["good"]
        for word, lab in self.coll_chips.items():
            if word in d["good"]:
                lab.config(bg=p["green"], fg="#fff")
            elif word in d["selected"]:
                lab.config(bg=p["danger"], fg="#fff")
            else:
                lab.config(bg=p["tile"], fg=p["muted"])
        self.game["score"] += len(correct)
        wrong = len(d["selected"] - d["good"])
        missed = len(d["good"] - d["selected"])
        if not wrong and not missed:
            msg, color = f"Perfect!  All {len(d['good'])} collocates found.", p["green_l"]
        else:
            parts = []
            if correct: parts.append(f"{len(correct)} correct")
            if wrong:   parts.append(f"{wrong} wrong")
            if missed:  parts.append(f"{missed} missed")
            msg, color = "  ·  ".join(parts), p["amber"]
        self._after_game_answer(msg, color)

    # ── Paraphrase ───────────────────────────────────────────────────
    def _render_paraphrase(self, frame):
        p = self.pal
        d = self.game["data"]

        if d.get("pos"):
            tk.Label(frame, text=d["pos"].upper(), bg=p["primary"], fg=p["on_primary"],
                     font=self.sm_font, padx=10, pady=3).pack(pady=(4, 8))

        tk.Label(frame, text="Which word matches this definition?",
                 bg=p["card"], fg=p["muted"], font=self.sub_font).pack(pady=(0, 6))

        def_card = tk.Frame(frame, bg=p["card2"],
                            highlightthickness=1, highlightbackground=p["border"])
        def_card.pack(fill="x", pady=(0, 6))
        def_lbl = tk.Label(def_card, text=d["definition"], bg=p["card2"], fg=p["text"],
                            font=self.bold_font, wraplength=520, justify="center",
                            padx=20, pady=16)
        def_lbl.pack(fill="x")
        self._register_label(def_lbl, 0.64)

        if d.get("example"):
            ex = tk.Label(frame, text=f'“{d["example"]}”',
                          bg=p["card"], fg=p["muted"], font=self.sub_font,
                          wraplength=480, justify="center", pady=4)
            ex.pack(fill="x", pady=(0, 12))
            self._register_label(ex, 0.6)
        else:
            tk.Frame(frame, bg=p["card"], height=10).pack()

        self.opt_btns = {}
        grid = tk.Frame(frame, bg=p["card"])
        grid.pack(fill="x")
        grid.columnconfigure((0, 1), weight=1, uniform="opt")
        for i, word in enumerate(d["options"]):
            b = self._option_btn(grid, word, lambda w=word: self._para_answer(w),
                                 wraplength=200)
            b.grid(row=i // 2, column=i % 2, sticky="ew", padx=5, pady=5)
            self.opt_btns[word] = b

    def _para_answer(self, choice):
        if self.game.get("answered"):
            return
        d = self.game["data"]
        p = self.pal
        for b in self.opt_btns.values():
            b.unbind("<Enter>")
            b.unbind("<Leave>")
        self.opt_btns[d["answer"]].config(bg=p["green"], fg="#fff",
                                           activebackground=p["green"])
        if choice == d["answer"]:
            self.game["score"] += 1
            self._after_game_answer("Correct!", p["green_l"])
        else:
            self.opt_btns[choice].config(bg=p["danger"], fg="#fff",
                                          activebackground=p["danger"])
            self._after_game_answer(f'The answer was:  “{d["answer"]}”',
                                    p["danger"])

    # ── Bridge ───────────────────────────────────────────────────────
    def _render_bridge(self, frame):
        p = self.pal
        d = self.game["data"]

        tk.Label(frame,
                 text="Choose the connector that best links these two sentences:",
                 bg=p["card"], fg=p["muted"], font=self.sub_font).pack(anchor="w", pady=(4, 10))

        a_card = tk.Frame(frame, bg=p["tile"],
                          highlightthickness=1, highlightbackground=p["border"])
        a_card.pack(fill="x", pady=(0, 4))
        a_lbl = tk.Label(a_card, text=d["a"], bg=p["tile"], fg=p["text"],
                          font=self.body_font, wraplength=520, justify="left",
                          anchor="w", padx=16, pady=12)
        a_lbl.pack(fill="x")
        self._register_label(a_lbl, 0.64)

        b_card = tk.Frame(frame, bg=p["card2"],
                          highlightthickness=1, highlightbackground=p["border"])
        b_card.pack(fill="x", pady=(0, 16))
        b_lbl = tk.Label(b_card, text=d["b"], bg=p["card2"], fg=p["text2"],
                          font=self.body_font, wraplength=520, justify="left",
                          anchor="w", padx=16, pady=12)
        b_lbl.pack(fill="x")
        self._register_label(b_lbl, 0.64)

        self.opt_btns = {}
        og = tk.Frame(frame, bg=p["card"])
        og.pack(fill="x")
        og.columnconfigure((0, 1), weight=1, uniform="bopt")
        for i, word in enumerate(d["options"]):
            b = self._option_btn(og, word, lambda w=word: self._bridge_answer(w),
                                 wraplength=180)
            b.grid(row=i // 2, column=i % 2, sticky="ew", padx=5, pady=5)
            self.opt_btns[word] = b

    def _bridge_answer(self, choice):
        if self.game.get("answered"):
            return
        d = self.game["data"]
        p = self.pal
        for b in self.opt_btns.values():
            b.unbind("<Enter>")
            b.unbind("<Leave>")
        self.opt_btns[d["answer"]].config(bg=p["green"], fg="#fff",
                                           activebackground=p["green"])
        consequence = d["b"].replace("___ ", "")
        if choice == d["answer"]:
            self.game["score"] += 1
            self._after_game_answer(
                f'{d["answer"]},  {consequence}', p["green_l"])
        else:
            self.opt_btns[choice].config(bg=p["danger"], fg="#fff",
                                          activebackground=p["danger"])
            self._after_game_answer(
                f'Correct connector:  “{d["answer"]}”', p["danger"])

    # ── Game Over ────────────────────────────────────────────────────
    def _render_game_over(self):
        self.view = "game_over"
        self._clear_content()
        self._draw_sidebar()
        p = self.pal
        g = self.game

        body = tk.Frame(self._content, bg=p["bg"])
        body.pack(fill="both", expand=True)

        card = tk.Frame(body, bg=p["card"],
                        highlightthickness=1, highlightbackground=p["border"])
        card.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.58, relheight=0.68)

        pct = round(g["score"] / g["total"] * 100) if g["total"] else 0
        grade = ("S" if pct == 100 else "A" if pct >= 80 else
                 "B" if pct >= 60 else "C" if pct >= 40 else "D")
        gc = (p["primary"] if pct == 100 else p["green"] if pct >= 80 else
              p["blue"] if pct >= 60 else p["amber"] if pct >= 40 else p["danger"])
        title = next(t for k, t, *_ in self.GAMES if k == g["key"])

        tk.Label(card, text=grade, bg=gc, fg="#fff",
                 font=self.num_font, padx=28, pady=10).pack(pady=(36, 0))
        tk.Label(card, text="Game Complete!", bg=p["card"],
                 fg=p["text"], font=self.h_font).pack(pady=(14, 2))
        tk.Label(card, text=title, bg=p["card"],
                 fg=p["muted"], font=self.sub_font).pack(pady=(0, 20))

        stats_row = tk.Frame(card, bg=p["card"])
        stats_row.pack(pady=(0, 20))
        for val, lbl in [(f"{g['score']}/{g['total']}", "Score"),
                         (f"{pct}%", "Accuracy"),
                         (g["difficulty"].capitalize(), "Difficulty")]:
            col = tk.Frame(stats_row, bg=p["card"])
            col.pack(side="left", padx=20)
            tk.Label(col, text=val, bg=p["card"], fg=p["primary_xl"],
                     font=self.num_font).pack()
            tk.Label(col, text=lbl, bg=p["card"], fg=p["muted"],
                     font=self.sm_font).pack()

        tk.Frame(card, bg=p["border"], height=1).pack(fill="x", padx=28, pady=(0, 18))

        btn_row = tk.Frame(card, bg=p["card"])
        btn_row.pack()
        self._btn(btn_row, "Play again",
                  lambda: self._start_game(g["key"], g["difficulty"])).pack(side="left", padx=5)
        self._btn(btn_row, "Change difficulty",
                  lambda: self._show_game_difficulty(g["key"]),
                  kind="ghost").pack(side="left", padx=5)
        self._btn(btn_row, "Games menu",
                  self.show_games, kind="ghost").pack(side="left", padx=5)

    # ------------------------------------------------------------------
    # Utility screens
    # ------------------------------------------------------------------
    def _empty_screen(self, title, msg, inside=None):
        p = self.pal
        parent = inside or self._content
        tk.Label(parent, text=title, bg=p["bg"], fg=p["text"],
                 font=self.bold_font).pack(pady=(40, 4))
        tk.Label(parent, text=msg, bg=p["bg"], fg=p["muted"],
                 font=self.sub_font, wraplength=480, justify="center").pack()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    App().mainloop()
