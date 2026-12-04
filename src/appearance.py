"""桌面界面的配色、圆角面板和进度显示。"""
import ctypes
import sys
import tkinter as tk
from tkinter import ttk
from dataclasses import dataclass

import customtkinter as ctk


FONT = "Microsoft YaHei UI"
ctk.deactivate_automatic_dpi_awareness()


@dataclass(frozen=True)
class Palette:
    base: str
    panel: str
    inset: str
    edge: str
    ink: str
    muted: str
    accent: str
    action: str
    hover: str
    tint: str
    ok: str
    warn: str


DAY = Palette("#edf2f8", "#ffffff", "#f3f6fb", "#d8e1ee", "#172c4c", "#526880",
              "#205dc3", "#225dc1", "#174a9d", "#deebff", "#197154", "#8b5109")
NIGHT = Palette("#1c1a20", "#2b282f", "#211f25", "#45404a", "#f2edf6", "#b6adbf",
                "#d699f3", "#8138a3", "#9844bb", "#49334f", "#88d2b1", "#edbf7b")


def pair(key):
    return getattr(DAY, key), getattr(NIGHT, key)


def current():
    return NIGHT if ctk.get_appearance_mode() == "Dark" else DAY


def apply_style(root, night):
    ctk.set_appearance_mode("dark" if night else "light")
    p = current()
    s = ttk.Style(root)
    if s.theme_use() != "clam":
        s.theme_use("clam")
    s.configure(".", font=(FONT, 10), foreground=p.ink, background=p.panel,
                bordercolor=p.edge, lightcolor=p.edge, darkcolor=p.edge,
                troughcolor=p.inset, arrowcolor=p.muted)
    s.configure("TFrame", background=p.panel)
    s.configure("TLabel", foreground=p.ink, background=p.panel)
    s.configure("Canvas.TFrame", background=p.base)
    s.configure("Title.TLabel", font=(FONT, 20, "bold"))
    s.configure("Section.TLabel", font=(FONT, 12, "bold"))
    s.configure("Muted.TLabel", foreground=p.muted, font=(FONT, 9))
    s.configure("Accent.TLabel", foreground=p.accent, font=("Segoe UI", 21, "bold"))
    s.configure("TCheckbutton", background=p.panel, foreground=p.muted, focuscolor=p.accent,
                indicatorbackground=p.inset)
    s.map("TCheckbutton", background=[("active", p.panel)],
          indicatorbackground=[("selected", p.accent)])
    s.configure("Vertical.TScrollbar", background=p.edge, troughcolor=p.inset,
                bordercolor=p.inset, arrowcolor=p.muted)
    root.configure(bg=p.base)


def titlebar(win):
    if sys.platform == "win32" and win.winfo_exists():
        try:
            handle = int(win.wm_frame(), 0)
            flag = ctypes.c_int(current() is NIGHT)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(handle), 20,
                ctypes.byref(flag), ctypes.sizeof(flag))
        except (ValueError, OSError, tk.TclError):
            pass


def card(parent, **pack):
    shell = ctk.CTkFrame(parent, fg_color=pair("panel"), bg_color=pair("base"),
                         border_color=pair("edge"), border_width=1, corner_radius=15)
    shell.pack(**pack)
    frame = ttk.Frame(shell)
    frame.pack(fill="both", expand=True, padx=19, pady=16)
    return frame


def button(parent, text, command, primary=False, width=100):
    btn = ctk.CTkButton(parent, text=text, command=command, width=width,
        height=37, corner_radius=9, border_width=0 if primary else 1,
        bg_color=pair("panel"), fg_color=pair("action" if primary else "inset"),
        hover_color=pair("hover" if primary else "tint"), border_color=pair("edge"),
        text_color="white" if primary else pair("ink"), text_color_disabled=pair("muted"),
        font=(FONT, 14, "bold" if primary else "normal"))
    return btn


class Progress(ctk.CTkProgressBar):
    def __init__(self, parent):
        super().__init__(parent, height=10, corner_radius=5, bg_color=pair("panel"),
                         fg_color=pair("inset"), progress_color=pair("accent"))
        self.animation = None
        self.set(0)

    def move_to(self, target):
        if self.animation is not None:
            self.after_cancel(self.animation)
            self.animation = None
        if target <= self.get():
            self.set(target)
            return

        def step():
            delta = target - self.get()
            if delta < 0.003:
                self.set(target)
                self.animation = None
            else:
                self.set(self.get() + delta * 0.28)
                self.animation = self.after(16, step)
        step()
