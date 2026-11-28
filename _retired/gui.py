"""gui.py —— Python GUI 前端，调度 Rust exe。

    gui.py  ──subprocess──>  target/release/<tool>.exe <args...>
      ▲                              │
      └──── stdout 逐行 ─────────────┘

三个要点：
1. 控件只能在主线程碰 → 子进程放后台线程，输出进 Queue，主线程 after() 轮询。
2. exe 崩了 / 参数错 → 退出码非 0，stderr 显示在日志区。
3. 加新工具 = toolbox.py 里加一行 + 写个新 exe，GUI 不用改。
"""

from __future__ import annotations

import os
import subprocess
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from toolbox import BIN_DIR, TOOLS, Runner, parse_hit

POLL_MS = 40  # 主线程轮询队列的间隔


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Rust Toolbox")
        self.geometry("960x600")

        self.runner: Runner | None = None
        self.t0 = 0.0

        self._build()
        self._select_tool(TOOLS[0].name if TOOLS else None)
        self.after(POLL_MS, self._poll)

    # ── 界面 ───────────────────────────────────────────────────────────────
    def _build(self) -> None:
        top = ttk.Frame(self, padding=(8, 8, 8, 4))
        top.pack(fill="x")

        ttk.Label(top, text="工具").pack(side="left")
        self.tool_var = tk.StringVar()
        self.tool_box = ttk.Combobox(
            top, textvariable=self.tool_var, state="readonly", width=22,
            values=[t.name for t in TOOLS],
        )
        self.tool_box.pack(side="left", padx=(4, 12))
        self.tool_box.bind("<<ComboboxSelected>>", lambda _e: self._select_tool(self.tool_var.get()))

        self.desc_var = tk.StringVar()
        ttk.Label(top, textvariable=self.desc_var).pack(side="left")

        # 参数区：按工具的 args 动态生成输入框
        self.args_frame = ttk.LabelFrame(self, text="参数", padding=6)
        self.args_frame.pack(fill="x", padx=8, pady=4)
        self.arg_entries: dict[str, tk.Entry] = {}

        # 按钮
        bar = ttk.Frame(self, padding=(8, 0, 8, 4))
        bar.pack(fill="x")
        self.run_btn = ttk.Button(bar, text="运行", command=self.on_run)
        self.run_btn.pack(side="left")
        self.stop_btn = ttk.Button(bar, text="停止", command=self.on_stop, state="disabled")
        self.stop_btn.pack(side="left", padx=6)

        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(bar, textvariable=self.status_var).pack(side="left", padx=12)

        # 结果区：Treeview（左）+ 原始日志（右）
        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, padx=8, pady=4)

        left = ttk.Frame(body)
        body.add(left, weight=3)

        cols = ("kind", "path")
        self.tree = ttk.Treeview(left, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("kind", text="类型")
        self.tree.heading("path", text="路径")
        self.tree.column("kind", width=90, anchor="center", stretch=False)
        self.tree.column("path", width=520)
        vs = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vs.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vs.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", self._open_selected)

        right = ttk.Frame(body)
        body.add(right, weight=2)
        ttk.Label(right, text="原始输出 / 错误").pack(anchor="w")
        self.log = tk.Text(right, height=10, wrap="none", bg="#1e1e1e", fg="#d4d4d4")
        self.log.pack(fill="both", expand=True)

    # ── 工具切换：重建参数输入框 ───────────────────────────────────────────
    def _select_tool(self, name: str | None) -> None:
        for w in self.args_frame.winfo_children():
            w.destroy()
        self.arg_entries.clear()

        tool = next((t for t in TOOLS if t.name == name), None)
        if tool is None:
            return
        self.tool_var.set(tool.name)
        self.desc_var.set(tool.desc)

        for i, (label, default) in enumerate(tool.args):
            ttk.Label(self.args_frame, text=label).grid(row=i, column=0, sticky="w", padx=(0, 8))
            e = ttk.Entry(self.args_frame, width=60)
            e.insert(0, default)
            e.grid(row=i, column=1, sticky="ew", pady=2)
            self.arg_entries[label] = e
        self.args_frame.columnconfigure(1, weight=1)

    # ── 运行 ───────────────────────────────────────────────────────────────
    def on_run(self) -> None:
        if self.runner is not None:
            return
        tool = next((t for t in TOOLS if t.name == self.tool_var.get()), None)
        if tool is None:
            return

        exe = BIN_DIR / tool.exe
        if not exe.exists():
            self._log(f"✗ 找不到 {exe}\n  先在项目目录跑：cargo build --release")
            self.status_var.set("缺少可执行文件")
            return

        args = [e.get().strip() for e in self.arg_entries.values()]
        cmd = [str(exe), *args]

        self.tree.delete(*self.tree.get_children())
        self.log.delete("1.0", "end")
        self._log("$ " + " ".join(cmd))
        self._log("")

        self.runner = Runner(cmd, cwd=str(Path(__file__).parent))
        self.runner.start()
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.status_var.set("运行中…")
        self.t0 = self._now()

    def on_stop(self) -> None:
        if self.runner is not None:
            self.runner.cancel()
            self.status_var.set("已请求停止")

    # ── 主线程轮询：把后台线程的输出搬到控件上 ─────────────────────────────
    def _poll(self) -> None:
        r = self.runner
        if r is not None:
            done_code = None
            while True:
                try:
                    tag, data = r.q.get_nowait()
                except Exception:
                    break
                if tag == "out":
                    hit = parse_hit(data)
                    if hit:
                        self.tree.insert("", "end", values=hit)
                    else:
                        self._log(data)
                elif tag == "err":
                    self._log(data)
                elif tag == "done":
                    done_code = data

            if done_code is not None:
                n = len(self.tree.get_children())
                if done_code == 0:
                    self.status_var.set(f"完成 · 命中 {n} 项 · {self._elapsed():.2f}s")
                else:
                    self.status_var.set(f"退出码 {done_code} · 命中 {n} 项 · {self._elapsed():.2f}s")
                self.runner = None
                self.run_btn.config(state="normal")
                self.stop_btn.config(state="disabled")

        self.after(POLL_MS, self._poll)

    def _log(self, text: str) -> None:
        self.log.insert("end", text + "\n")
        self.log.see("end")

    def _now(self) -> float:
        import time

        return time.perf_counter()

    def _elapsed(self) -> float:
        return self._now() - self.t0

    # ── 双击结果：在资源管理器里定位 ───────────────────────────────────────
    def _open_selected(self, _event=None) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        path = self.tree.item(sel[0], "values")[1]
        try:
            if os.path.isdir(path):
                os.startfile(path)
            else:
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        except OSError as e:
            self._log(f"打开失败: {e}")


if __name__ == "__main__":
    App().mainloop()
