"""网易云音乐存档桌面版。网络请求在线程中运行，控件只由主线程更新。"""
import json
import logging
import os
from pathlib import Path
from queue import Empty, Queue
import tempfile
from datetime import datetime
from threading import Thread
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
import customtkinter as ctk
from appearance import FONT, Progress, apply_style, button, card, current, pair, titlebar

import netease_snapshot as snapshots
from netease_api import NetEaseSession
from phone_login import login_with_captcha, send_captcha
from storage import MusicStorage


TASKS = [
    ("我喜欢的音乐", snapshots.snapshot_liked),
    ("最近播放", snapshots.snapshot_recent_plays),
    ("每日推荐", snapshots.snapshot_daily_recommend),
    ("私人雷达", snapshots.snapshot_private_radar),
    ("排行榜", snapshots.snapshot_charts),
]

def record_mark(parent):
    mark = tk.Canvas(parent, width=50, height=50, highlightthickness=0)
    def paint(_event=None):
        p = current()
        mark.configure(bg=p.panel)
        mark.delete("all")
        mark.create_oval(2, 2, 48, 48, fill=p.tint, outline="")
        for radius in (16, 12):
            mark.create_arc(25-radius, 25-radius, 25+radius, 25+radius, start=35,
                            extent=240, style="arc", outline=p.accent, width=2)
        mark.create_oval(20, 20, 30, 30, fill=p.action, outline="")
    paint()
    mark.bind("<<PaletteChanged>>", paint)
    return mark


def save_login(path, cookies):
    if not cookies or not cookies.get("MUSIC_U"):
        raise ValueError("登录未成功，请检查短信验证码，过期后重新获取。")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as file:
        temp = Path(file.name)
        try:
            json.dump(cookies, file)
            file.close()
            temp.replace(path)
        finally:
            file.close()
            temp.unlink(missing_ok=True)


class TaskLog(logging.Handler):
    def __init__(self, notify):
        super().__init__(logging.INFO)
        self.notify = notify
        self.warning = False

    def emit(self, record):
        if record.levelno >= logging.WARNING:
            self.warning = True
        severity = "error" if record.levelno >= logging.ERROR else (
            "warn" if record.levelno >= logging.WARNING else "info")
        self.notify(record.getMessage(), severity)


def run_snapshot(folder, notify, advance):
    # 一次运行使用一个登录会话和一个明确的数据目录。
    snapshots._SESSION = NetEaseSession.from_cookie_file(str(folder / "cookie.json"))
    snapshots._STORAGE = MusicStorage(folder)
    snapshots.CONFIG.setdefault("charts", [{"name": "douyin", "playlist_id": 7768317842}])
    handler = TaskLog(notify)
    snapshots.logger.addHandler(handler)
    issues = 0
    try:
        for index, (name, task) in enumerate(TASKS, 1):
            handler.warning = False
            advance(index - 1, "进行中")
            try:
                task(folder / "cookie.json")
            except Exception as exc:
                handler.warning = True
                notify(str(exc), "error")
            if handler.warning:
                issues += 1
            state = "有异常" if handler.warning else "已完成"
            advance(index - 1, state)
            notify(f"{name} · {state}", "warn" if handler.warning else "ok")
        summary = f"已处理 {len(TASKS)} 项，其中 {issues} 项报告异常"
        return summary
    finally:
        snapshots.logger.removeHandler(handler)


def archive_files(folder):
    files = [folder / "liked.json", folder / "recent_plays.jsonl"]
    files += sorted((folder / "snapshots").rglob("*.json"), reverse=True)
    files += sorted((folder / "songs").glob("*.md"))
    return [p for p in files if p.is_file()]


def text_view(parent, **options):
    view = scrolledtext.ScrolledText(parent, **options)
    view.vbar.pack_forget()
    view.vbar = ctk.CTkScrollbar(view.frame, width=12, bg_color=pair("inset"),
        fg_color=pair("inset"), button_color=pair("edge"), button_hover_color=pair("muted"),
        command=view.yview)
    view.vbar.pack(side="right", fill="y", before=view._w)
    view.configure(yscrollcommand=view.vbar.set)
    return view


def results_window(root, folder):
    win = tk.Toplevel(root)
    win.title("存档结果")
    win.geometry("880x510")
    frame = ttk.Frame(win, padding=16)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="存档结果", font=("Microsoft YaHei UI", 16, "bold")).pack(anchor="w")
    ttk.Label(frame, text=str(folder), wraplength=700).pack(anchor="w", pady=(2, 12))
    panes = ttk.Panedwindow(frame, orient="horizontal")
    panes.pack(fill="both", expand=True)
    left = ttk.Frame(panes)
    panes.add(left, weight=1)
    listing = tk.Listbox(left, width=33, exportselection=False, font=(FONT, 10),
                         relief="flat", bd=0, highlightthickness=1, activestyle="none")
    scroll = ttk.Scrollbar(left, command=listing.yview)
    listing.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    listing.pack(fill="both", expand=True)
    preview = text_view(panes, width=45, wrap="word", padx=14, pady=12,
                                        relief="flat", font=(FONT, 10))
    panes.add(preview, weight=3)

    def recolor(_event=None):
        p = current()
        listing.configure(bg=p.panel, fg=p.ink, selectbackground=p.tint, selectforeground=p.ink,
                          highlightbackground=p.edge, highlightcolor=p.accent)
        preview.configure(bg=p.inset, fg=p.ink, selectbackground=p.tint, selectforeground=p.ink)
        titlebar(win)
    win.bind("<<PaletteChanged>>", recolor)
    win.after_idle(recolor)

    def show(text):
        preview.configure(state="normal")
        preview.delete("1.0", "end")
        preview.insert("1.0", text)
        preview.configure(state="disabled")

    def select(_event=None):
        if not listing.curselection():
            return
        path = files[listing.curselection()[0]]
        try:
            with path.open(encoding="utf-8") as file:
                content = file.read(100001)
            show(content[:100000] + ("\n…（仅预览前 10 万字）" if len(content) > 100000 else ""))
        except (OSError, UnicodeError) as exc:
            show(f"读取文件失败：{exc}")

    files = archive_files(folder)
    for path in files:
        listing.insert("end", str(path.relative_to(folder)))
    listing.bind("<<ListboxSelect>>", select)
    if files:
        listing.selection_set(0)
        select()
    else:
        show("还没有存档。登录后点击「创建快照」即可生成。")
    return win


class ArchiveApp:
    def __init__(self, root, folder):
        self.root, self.folder = root, folder
        self.cookie = folder / "cookie.json"
        self.queue = Queue()
        self.busy = False
        self.pref = folder / "appearance.txt"
        try:
            mode = self.pref.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeError):
            mode = "黑夜"
        self.mode = tk.StringVar(value="白天" if mode == "白天" else "黑夜")
        apply_style(root, self.mode.get() == "黑夜")
        root.title("网易云音乐存档")
        root.minsize(760, 530)
        root.geometry("960x620")
        header = ttk.Frame(root, padding=(22, 12))
        header.pack(fill="x")
        self.mark = record_mark(header)
        self.mark.pack(side="left", padx=(0, 12))
        ttk.Label(header, text="网易云音乐存档", style="Title.TLabel").pack(side="left")
        button(header, "查看存档结果  ›", lambda: results_window(root, folder), width=122).pack(side="right")
        self.switch = ctk.CTkSegmentedButton(header, values=["白天", "黑夜"], variable=self.mode,
            height=35, corner_radius=10, font=(FONT, 14), bg_color=pair("panel"),
            fg_color=pair("inset"), selected_color=pair("tint"), selected_hover_color=pair("tint"),
            unselected_color=pair("inset"), unselected_hover_color=pair("tint"),
            text_color=pair("ink"), command=self.change_theme)
        self.switch.pack(side="right", padx=14)
        body = ttk.Frame(root, style="Canvas.TFrame", padding=(16, 14))
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        side = ttk.Frame(body, style="Canvas.TFrame")
        side.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        panel = card(side, fill="x")
        panel.columnconfigure(0, weight=1)
        ttk.Label(panel, text="账号登录", style="Section.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.phone = self.field(panel, 1, "手机号（+86）")
        self.code = self.field(panel, 3, "短信验证码")
        self.send = button(panel, "获取验证码", lambda: self.login(False))
        self.send.grid(row=2, column=1, padx=(6, 0))
        self.sign = button(panel, "登录", lambda: self.login(True))
        self.sign.grid(row=4, column=1, padx=(6, 0), sticky="ew")
        self.status = tk.StringVar(value="已保存登录，可以创建快照。" if self.cookie.is_file()
                                   else "输入手机号，获取短信验证码。")
        ttk.Label(panel, textvariable=self.status, wraplength=250, style="Muted.TLabel").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(12, 0))
        actions = card(side, fill="x", pady=(12, 0))
        ttk.Label(actions, text="本次快照", style="Section.TLabel").pack(anchor="w")
        ttk.Label(actions, text="收藏、播放记录、推荐与榜单", style="Muted.TLabel").pack(
            anchor="w", pady=(4, 12))
        self.start = button(actions, "创建快照", self.snapshot, primary=True)
        self.start.pack(fill="x")
        right = ttk.Frame(body, style="Canvas.TFrame")
        right.grid(row=0, column=1, sticky="nsew")
        overview = card(right, fill="x")
        self.count = tk.StringVar(value=f"0 / {len(TASKS)}")
        ttk.Label(overview, text="任务进度", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        self.percent = tk.StringVar(value="0%")
        ttk.Label(overview, textvariable=self.percent, style="Accent.TLabel").grid(row=0, column=1, sticky="e")
        overview.columnconfigure(0, weight=1)
        self.bar = Progress(overview)
        self.bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 8))
        self.rows = []
        self.detail = tk.StringVar(value="等待开始")
        ttk.Label(overview, textvariable=self.detail, style="Muted.TLabel").grid(row=2, column=0, sticky="w")
        ttk.Label(overview, textvariable=self.count, style="Muted.TLabel").grid(row=2, column=1, sticky="e")
        for i, (name, _) in enumerate(TASKS, 3):
            ttk.Label(overview, text=name).grid(row=i, column=0, sticky="w", pady=3)
            label = ttk.Label(overview, text="待开始", style="Muted.TLabel")
            label.grid(row=i, column=1, sticky="e")
            self.rows.append(label)
        logs = card(right, fill="both", expand=True, pady=(12, 0))
        toolbar = ttk.Frame(logs)
        toolbar.pack(fill="x", pady=(0, 8))
        ttk.Label(toolbar, text="运行日志", style="Section.TLabel").pack(side="left")
        self.only_problems = tk.BooleanVar()
        ttk.Checkbutton(toolbar, text="只看异常", variable=self.only_problems,
                        command=self.filter_logs).pack(side="right")
        self.log = text_view(logs, width=32, height=5, state="disabled", wrap="word",
            font=(FONT, 9), relief="flat", bd=0, padx=10, pady=8)
        self.log.pack(fill="both", expand=True)
        self.paint()
        root.after_idle(lambda: titlebar(root))
        self.append_log("准备就绪，等待创建快照。", "info")
        self.controls(False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(80, self.poll)

    @staticmethod
    def field(panel, row, label):
        ttk.Label(panel, text=label, style="Muted.TLabel").grid(row=row, column=0, sticky="w", pady=(4, 2))
        entry = ctk.CTkEntry(panel, width=150, height=36, corner_radius=8, font=(FONT, 14),
            bg_color=pair("panel"), fg_color=pair("inset"), text_color=pair("ink"),
            border_color=pair("edge"), border_width=1)
        entry.grid(row=row+1, column=0, sticky="ew", pady=2)
        return entry

    def close(self):
        if self.busy:
            messagebox.showinfo("任务进行中", "请等当前操作结束后再退出。", parent=self.root)
        else:
            self.root.destroy()

    def controls(self, busy):
        self.busy = busy
        for widget in (self.send, self.sign, self.phone, self.code):
            widget.configure(state="disabled" if busy else "normal")
        enabled = not busy and self.cookie.is_file()
        self.start.configure(state="normal" if enabled else "disabled",
                             fg_color=pair("action" if enabled else "inset"))

    def change_theme(self, mode):
        self.mode.set(mode)
        apply_style(self.root, mode == "黑夜")
        self.paint()
        titlebar(self.root)
        for win in self.root.winfo_children():
            if isinstance(win, tk.Toplevel):
                win.event_generate("<<PaletteChanged>>")
        try:
            self.pref.parent.mkdir(parents=True, exist_ok=True)
            self.pref.write_text(mode, encoding="utf-8")
        except OSError:
            self.append_log("主题已切换，本次偏好未能保存。", "warn")

    def paint(self):
        p = current()
        self.mark.event_generate("<<PaletteChanged>>")
        self.log.configure(bg=p.inset, fg=p.ink, selectbackground=p.tint, selectforeground=p.ink)
        for tag, color in (("error", p.warn), ("warn", p.warn), ("ok", p.ok)):
            self.log.tag_configure(tag, foreground=color)
        for row in self.rows:
            row.configure(foreground=self.state_color(row.cget("text")))

    @staticmethod
    def state_color(state):
        p = current()
        return {"待开始": p.muted, "进行中": p.accent, "有异常": p.warn, "已完成": p.ok}[state]

    def background(self, work, finish):
        self.controls(True)

        def run():
            try:
                result = work()
            except Exception as exc:
                self.queue.put((self.failed, (str(exc),)))
            else:
                self.queue.put((finish, (result,)))
            finally:
                self.queue.put((self.controls, (False,)))
        Thread(target=run, daemon=True).start()

    def poll(self):
        try:
            for _ in range(100):
                callback, args = self.queue.get_nowait()
                callback(*args)
        except Empty:
            pass
        finally:
            self.root.after(80, self.poll)

    def failed(self, message):
        self.status.set(message)
        self.append_log(message, "error")
        messagebox.showerror("操作失败", message, parent=self.root)

    def login(self, verify):
        phone, code = self.phone.get().strip(), self.code.get().strip()
        if not (phone.isascii() and phone.isdigit() and len(phone) == 11):
            self.status.set("请输入 11 位中国大陆手机号。")
            return
        if verify and not (code.isascii() and code.isdigit()):
            self.status.set("请输入短信中的数字验证码。")
            return
        self.status.set("正在验证登录…" if verify else "正在发送验证码…")

        def request():
            if verify:
                save_login(self.cookie, login_with_captcha(phone, code))
                return "登录成功，可以创建快照。"
            if not send_captcha(phone):
                raise ValueError("验证码发送失败，请检查手机号和网络，稍后再试。")
            return "验证码已发送，请输入后点击「登录」。"

        self.background(request, self.status.set)

    def snapshot(self):
        for index in range(len(self.rows)):
            self.update_task(index, "待开始")
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.status.set("正在创建快照…")

        def work():
            return run_snapshot(self.folder,
                lambda line, level: self.queue.put((self.append_log, (line, level))),
                lambda index, state: self.queue.put((self.update_task, (index, state))))
        self.background(work, self.status.set)

    def update_task(self, index, state):
        self.rows[index].configure(text=state, foreground=self.state_color(state))
        count = sum(row.cget("text") in ("有异常", "已完成") for row in self.rows)
        self.bar.move_to(count / len(self.rows))
        self.percent.set(f"{count / len(self.rows):.0%}")
        if state == "进行中":
            self.detail.set(f"正在处理 · {TASKS[index][0]}")
        elif count == len(self.rows):
            self.detail.set("本轮处理结束")
        elif state == "待开始":
            self.detail.set("准备创建快照")
        self.count.set(f"{count} / {len(self.rows)}")

    def append_log(self, line, level):
        self.log.configure(state="normal")
        self.log.insert("end", f"{datetime.now():%H:%M:%S}   {line}\n", (level,))
        self.log.configure(state="disabled")
        self.log.see("end")

    def filter_logs(self):
        for tag in ("info", "ok"):
            self.log.tag_configure(tag, elide=self.only_problems.get())


def main():
    root = tk.Tk()
    folder = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "NeteaseMusicArchive" / "data"
    ArchiveApp(root, folder)
    root.mainloop()


if __name__ == "__main__":
    main()
