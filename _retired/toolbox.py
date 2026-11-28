"""toolbox.py —— 工具注册表 + 通用运行器（不含任何 GUI 代码）。

设计约定：每个 Rust exe = 一个"函数"。

    argv 进  →  stdout 出（结果行）  →  stderr 出（错误）  →  退出码出（成败）

GUI 只依赖这个约定，所以加一个新工具 = 加一个 exe + 在 TOOLS 里加一行，
不用改 GUI 任何代码。

线程规则：Runner 在后台线程里跑进程，只往 Queue 里塞数据；
GUI 主线程用 root.after() 轮询这个 Queue 去更新控件。
（tkinter 控件只能在主线程碰。）
"""

from __future__ import annotations

import subprocess
import threading
from dataclasses import dataclass, field
from pathlib import Path
from queue import Empty, Queue

# 存放所有 exe 的目录（cargo build --release 的产物位置）
BIN_DIR = Path(__file__).parent / "target" / "release"

# Windows: 不弹黑框（GUI 调子进程时窗口会一闪）
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@dataclass(frozen=True)
class Tool:
    """一个可执行工具 = 一个 exe + 它的参数说明。"""

    name: str  # 显示名
    exe: str  # exe 文件名（相对 BIN_DIR）
    args: tuple[tuple[str, str], ...] = ()  # ((标签, 默认值), ...)
    desc: str = ""

    @property
    def path(self) -> Path:
        return BIN_DIR / self.exe

    def exists(self) -> bool:
        return self.path.exists()


# ── 工具清单 ────────────────────────────────────────────────────────────────
# 加新工具：在这里加一行，然后在 src/bin/<名字>.rs 里写实现。
TOOLS: list[Tool] = [
    Tool(
        name="文件查找",
        exe="file_finder.exe",
        args=(("目录", "D:\\"), ("关键词", "exe")),
        desc="递归遍历目录，列出名字含关键词的文件 / 文件夹",
    ),
]

# 命中行的标记前缀，和 Rust 端 println! 的格式对应
HIT_MARK = "命中:"


def parse_hit(line: str) -> tuple[str, str] | None:
    """把 Rust 打的命中行解析成 (类型, 路径)。不是命中行则返回 None。

    Rust 端格式： "🎯 命中: 文件  : D:\\a\\b.exe"
    """
    i = line.find(HIT_MARK)
    if i < 0:
        return None
    rest = line[i + len(HIT_MARK) :].strip()
    kind, sep, path = rest.partition(":")
    if not sep:
        return None
    return kind.strip(), path.strip()


@dataclass
class Runner:
    """后台跑一个子进程，把 stdout / stderr 逐行推进队列。

    用法：
        r = Runner([exe, arg1, arg2])
        r.start()
        while True:
            tag, data = r.q.get()      # tag: "out" | "err" | "done"
            ...
    """

    cmd: list[str]
    cwd: str | None = None
    q: Queue = field(default_factory=Queue)
    _proc: subprocess.Popen | None = None
    _thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        try:
            self._proc = subprocess.Popen(
                self.cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,  # 行缓冲：管道里逐行吐，不用等进程结束
                cwd=self.cwd,
                creationflags=CREATE_NO_WINDOW,
            )
        except OSError as e:
            self.q.put(("err", f"无法启动 {self.cmd[0]}: {e}"))
            self.q.put(("done", 1))
            return

        # stdout / stderr 必须分两个线程读：
        # 只读一个的话，另一个的管道写满会死锁。
        t_out = threading.Thread(target=self._pump, args=(self._proc.stdout, "out"), daemon=True)
        t_err = threading.Thread(target=self._pump, args=(self._proc.stderr, "err"), daemon=True)
        t_out.start()
        t_err.start()

        code = self._proc.wait()
        t_out.join()
        t_err.join()
        self.q.put(("done", code))

    def _pump(self, stream, tag: str) -> None:
        if stream is None:
            return
        for line in stream:
            self.q.put((tag, line.rstrip("\r\n")))
        stream.close()

    def cancel(self) -> None:
        """终止子进程（Windows 上 terminate 就是 TerminateProcess）。"""
        if self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()


def tool_by_name(name: str) -> Tool | None:
    for t in TOOLS:
        if t.name == name:
            return t
    return None
