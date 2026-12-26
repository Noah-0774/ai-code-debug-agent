"""固定轮次的“诊断 → 执行 → 反馈”循环（v0）。"""

from dataclasses import dataclass, field
from typing import List

from runner import run_cpp, run_python
from zhipu_client import LLMError


@dataclass
class RoundRecord:
    round_no: int
    diagnosis: str
    explanation: str
    fixed_code: str
    model: str
    passed: bool
    stdout: str
    stderr: str
    timed_out: bool
    duration: float


@dataclass
class RepairResult:
    success: bool
    rounds: List[RoundRecord] = field(default_factory=list)
    final_code: str = ""
    error: str = ""


def repair(task: dict, client, max_rounds: int = 3) -> RepairResult:
    current_code = task["buggy_code"]
    last_error = ""
    records: List[RoundRecord] = []

    for round_no in range(1, max_rounds + 1):
        try:
            fix = client.fix_code(task, current_code, last_error, round_no)
        except LLMError as exc:
            return RepairResult(
                success=False,
                rounds=records,
                final_code=current_code,
                error=str(exc),
            )

        candidate = fix["fixed_code"]
        test_code = task.get("test_code", "")
        full_code = candidate + ("\n\n" + test_code if test_code else "")
        if task.get("language", "python") == "cpp":
            compile_only = task.get("check_mode") == "compile"
            run = run_cpp(full_code, compile_only=compile_only)
        else:
            run = run_python(full_code)
        records.append(
            RoundRecord(
                round_no=round_no,
                diagnosis=fix["diagnosis"],
                explanation=fix["explanation"],
                fixed_code=candidate,
                model=fix.get("model", ""),
                passed=run.passed,
                stdout=run.stdout,
                stderr=run.stderr,
                timed_out=run.timed_out,
                duration=run.duration,
            )
        )

        if run.passed:
            return RepairResult(success=True, rounds=records, final_code=candidate)

        if getattr(run, "environment_blocked", False):
            return RepairResult(
                success=False,
                rounds=records,
                final_code=candidate,
                error=(
                    "编译成功，但系统“智能应用控制”阻止运行生成的 exe（WinError 4551）。"
                    "C++ 任务已改为“仅编译检查”模式即可继续；"
                    "如果确实要运行 C++ 程序，需要关闭智能应用控制或使用 WSL/在线编译器。"
                ),
            )

        current_code = candidate
        last_error = run.output or "测试未通过，但没有输出。"

    return RepairResult(
        success=False,
        rounds=records,
        final_code=current_code,
        error=f"达到最大轮数 {max_rounds}，测试仍未通过。",
    )


# ------------------- v2：自定义调试 / 自然语言生成 -------------------
@dataclass
class CustomRound:
    round_no: int
    diagnosis: str
    explanation: str
    fixed_code: str
    test_code: str
    model: str
    passed: bool
    stdout: str
    stderr: str
    timed_out: bool
    duration: float


@dataclass
class CustomResult:
    success: bool
    rounds: List[CustomRound] = field(default_factory=list)
    final_code: str = ""
    final_tests: str = ""
    error: str = ""


@dataclass
class GenerationRound:
    round_no: int
    idea: str
    steps: str
    code: str
    explanation: str
    complexity: str
    test_code: str
    model: str
    passed: bool
    stdout: str
    stderr: str
    timed_out: bool
    duration: float


@dataclass
class GenerationResult:
    success: bool
    rounds: List[GenerationRound] = field(default_factory=list)
    final_code: str = ""
    final_tests: str = ""
    error: str = ""


def _run_candidate(candidate: str, language: str, tests: str):
    """运行候选代码；Python 总是追加 ALL_TESTS_PASSED 标记，C++ 只做编译检查。"""
    if language == "cpp":
        return run_cpp(candidate, compile_only=True)
    test_block = tests.strip()
    full = candidate.strip() + "\n\n"
    if test_block:
        full += test_block + "\n\n"
    full += "print('ALL_TESTS_PASSED')\n"
    return run_python(full)


ENV_BLOCK_ERROR = (
    "编译成功，但系统“智能应用控制”阻止运行生成的 exe（WinError 4551）。"
    "C++ 任务采用“仅编译检查”模式；如果确实要运行 C++ 程序，需要关闭智能应用控制或使用 WSL/在线编译器。"
)


def debug_custom(
    code: str,
    language: str,
    description: str,
    error_text: str,
    user_tests: str,
    client,
    max_rounds: int = 3,
) -> CustomResult:
    """自定义代码调试：模型诊断修复 → 本地验证 → 失败反馈，最多 max_rounds 轮。"""
    current_code = code
    current_tests = user_tests.strip() if language == "python" else ""
    last_error = ""
    records: List[CustomRound] = []

    for round_no in range(1, max_rounds + 1):
        try:
            fix = client.debug_custom(
                code=current_code,
                language=language,
                description=description,
                error_text=error_text,
                user_tests=user_tests,
                last_code=current_code,
                last_error=last_error,
                round_no=round_no,
            )
        except LLMError as exc:
            return CustomResult(False, records, current_code, current_tests, str(exc))

        candidate = fix["fixed_code"]
        tests = fix.get("test_code", "") or (user_tests.strip() if language == "python" else "")
        if language == "cpp":
            tests = ""
        run = _run_candidate(candidate, language, tests)
        records.append(
            CustomRound(
                round_no=round_no,
                diagnosis=fix.get("diagnosis", ""),
                explanation=fix.get("explanation", ""),
                fixed_code=candidate,
                test_code=tests,
                model=fix.get("model", ""),
                passed=run.passed,
                stdout=run.stdout,
                stderr=run.stderr,
                timed_out=run.timed_out,
                duration=run.duration,
            )
        )

        if run.passed:
            return CustomResult(True, records, candidate, tests)
        if getattr(run, "environment_blocked", False):
            return CustomResult(False, records, candidate, tests, ENV_BLOCK_ERROR)

        current_code = candidate
        current_tests = tests
        last_error = run.output or "验证未通过，但没有输出。"

    return CustomResult(
        False,
        records,
        current_code,
        current_tests,
        f"达到最大轮数 {max_rounds}，验证仍未通过。",
    )


def generate_code_agent(requirement: str, language: str, client, max_rounds: int = 3) -> GenerationResult:
    """自然语言生成代码：生成 → 测试/编译 → 失败反馈，最多 max_rounds 轮。"""
    last_code = ""
    last_tests = ""
    last_error = ""
    records: List[GenerationRound] = []

    for round_no in range(1, max_rounds + 1):
        try:
            gen = client.generate_code(
                requirement=requirement,
                language=language,
                last_code=last_code,
                last_error=last_error,
                last_tests=last_tests,
                round_no=round_no,
            )
        except LLMError as exc:
            return GenerationResult(False, records, last_code, "", str(exc))

        code = gen["code"]
        tests = gen.get("test_code", "") if language == "python" else ""
        run = _run_candidate(code, language, tests)
        records.append(
            GenerationRound(
                round_no=round_no,
                idea=gen.get("idea", ""),
                steps=gen.get("steps", ""),
                code=code,
                explanation=gen.get("explanation", ""),
                complexity=gen.get("complexity", ""),
                test_code=tests,
                model=gen.get("model", ""),
                passed=run.passed,
                stdout=run.stdout,
                stderr=run.stderr,
                timed_out=run.timed_out,
                duration=run.duration,
            )
        )

        if run.passed:
            return GenerationResult(True, records, code, tests)
        if getattr(run, "environment_blocked", False):
            return GenerationResult(False, records, code, tests, ENV_BLOCK_ERROR)

        last_code = code
        last_tests = tests
        last_error = run.output or "验证未通过，但没有输出。"

    return GenerationResult(
        False,
        records,
        last_code,
        records[-1].test_code if records else "",
        f"达到最大轮数 {max_rounds}，生成代码仍未通过验证。",
    )
