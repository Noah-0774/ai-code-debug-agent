"""本地运行 Python / C++ 代码，带超时和输出捕获。"""

from dataclasses import dataclass
import os
import shutil
import subprocess
import sys
import tempfile
import time

PASS_MARKER = "ALL_TESTS_PASSED"
GPP_CANDIDATES = [
    r"D:\coding\msys2\ucrt64\bin\g++.exe",
    r"D:\msys64\ucrt64\bin\g++.exe",
    "g++",
]


@dataclass
class RunResult:
    passed: bool
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool
    duration: float
    environment_blocked: bool = False

    @property
    def output(self) -> str:
        parts = []
        if self.stdout.strip():
            parts.append("stdout:\n" + self.stdout.strip())
        if self.stderr.strip():
            parts.append("stderr:\n" + self.stderr.strip())
        if self.timed_out:
            parts.append("运行超时，进程已被终止。")
        return "\n\n".join(parts)


def _decode(data) -> str:
    if isinstance(data, str):
        return data
    if not data:
        return ""
    for enc in ("utf-8", "gbk"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _run_child(args, cwd, timeout, env=None):
    """运行子进程；返回 (returncode, stdout, stderr, timed_out)。"""
    proc = subprocess.Popen(
        args,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        timed_out = True
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
            )
        else:
            proc.kill()
        stdout, stderr = proc.communicate()
    returncode = proc.returncode if proc.returncode is not None else -1
    return returncode, _decode(stdout), _decode(stderr), timed_out


def run_python(code: str, timeout: float = 5.0, require_marker: bool = True) -> RunResult:
    """在临时目录中用隔离模式运行一段 Python 代码。"""
    started = time.time()
    with tempfile.TemporaryDirectory(prefix="ai_final_run_") as tmp:
        script = os.path.join(tmp, "main.py")
        with open(script, "w", encoding="utf-8") as f:
            f.write(code)

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        rc, stdout, stderr, timed_out = _run_child(
            [sys.executable, "-I", script], tmp, timeout, env
        )
        duration = time.time() - started
        passed = (not timed_out) and rc == 0 and (not require_marker or PASS_MARKER in stdout)
        return RunResult(
            passed=passed,
            returncode=rc,
            stdout=stdout,
            stderr=stderr,
            timed_out=timed_out,
            duration=duration,
        )


def _find_gpp() -> str:
    for candidate in GPP_CANDIDATES:
        if os.path.isabs(candidate):
            if os.path.exists(candidate):
                return candidate
        else:
            found = shutil.which(candidate)
            if found:
                return found
    raise FileNotFoundError("找不到 g++，请检查 MSYS2 是否安装以及路径是否正确。")


def run_cpp(
    code: str,
    timeout: float = 5.0,
    compile_timeout: float = 30.0,
    compile_only: bool = False,
) -> RunResult:
    """编译（可选运行）C++ 代码（g++ -std=c++17）。

    compile_only=True 时只检查是否能通过编译，不运行生成的 exe。
    """
    started = time.time()
    try:
        gpp = _find_gpp()
    except FileNotFoundError as exc:
        return RunResult(
            passed=False,
            returncode=-1,
            stdout="",
            stderr=str(exc),
            timed_out=False,
            duration=0.0,
        )

    with tempfile.TemporaryDirectory(prefix="ai_final_cpp_") as tmp:
        src = os.path.join(tmp, "main.cpp")
        exe = os.path.join(tmp, "main.exe")
        with open(src, "w", encoding="utf-8") as f:
            f.write(code)

        env = os.environ.copy()
        gpp_dir = os.path.dirname(gpp)
        env["PATH"] = gpp_dir + os.pathsep + env.get("PATH", "")
        if compile_only:
            compile_cmd = [
                gpp,
                "-std=c++17",
                "-O2",
                "-finput-charset=UTF-8",
                "-fexec-charset=UTF-8",
                "-c",
                src,
                "-o",
                os.path.join(tmp, "main.o"),
            ]
        else:
            compile_cmd = [
                gpp,
                "-std=c++17",
                "-O2",
                "-finput-charset=UTF-8",
                "-fexec-charset=UTF-8",
                src,
                "-o",
                exe,
            ]
        try:
            rc, out, err, timed_out = _run_child(
                compile_cmd, tmp, compile_timeout, env
            )
        except OSError as exc:
            return RunResult(
                passed=False,
                returncode=-1,
                stdout="",
                stderr=f"启动 g++ 失败：{exc}",
                timed_out=False,
                duration=time.time() - started,
            )

        if timed_out:
            return RunResult(
                passed=False,
                returncode=rc,
                stdout=out,
                stderr="编译超时。\n" + err,
                timed_out=True,
                duration=time.time() - started,
            )
        if rc != 0:
            return RunResult(
                passed=False,
                returncode=rc,
                stdout=out,
                stderr="编译失败：\n" + (err or "（编译器没有输出错误信息）"),
                timed_out=False,
                duration=time.time() - started,
            )

        if compile_only:
            return RunResult(
                passed=True,
                returncode=0,
                stdout="编译通过（仅编译检查，未运行程序）。",
                stderr="",
                timed_out=False,
                duration=time.time() - started,
            )

        try:
            rc, stdout, stderr, timed_out = _run_child([exe], tmp, timeout, env)
        except OSError as exc:
            return RunResult(
                passed=False,
                returncode=-1,
                stdout="",
                stderr=f"编译成功，但无法运行生成的程序：{exc}",
                timed_out=False,
                duration=time.time() - started,
                environment_blocked=True,
            )
        duration = time.time() - started
        passed = (not timed_out) and rc == 0 and PASS_MARKER in stdout
        return RunResult(
            passed=passed,
            returncode=rc,
            stdout=stdout,
            stderr=stderr,
            timed_out=timed_out,
            duration=duration,
        )
