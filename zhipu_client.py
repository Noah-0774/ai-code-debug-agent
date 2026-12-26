"""智谱 BigModel 标准 API 客户端（v0）。

特点：
- 免费模型优先 glm-4.7-flash，过载时自动降级到 glm-4-flash-250414；
- 对 1305（平台过载）/ 1302（账户限流）做一次短暂重试；
- 兼容模型把 JSON 包在 ```json 代码块里的情况。
"""

import json
import os
import re
import time
from typing import Optional

import requests

BASE_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
FREE_MODELS = ["glm-4.7-flash", "glm-4-flash-250414", "glm-4-flash"]


class LLMError(Exception):
    pass


def extract_json(text: str) -> dict:
    """从模型回复中提取 JSON；失败时把代码块当作 fixed_code 兜底。"""
    cleaned = (text or "").strip()
    cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.S).strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        obj = json.loads(cleaned)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass

    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(cleaned[start : end + 1])
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass

    match = re.search(r"```(?:python)?\s*(.*?)```", text or "", flags=re.S | re.I)
    fallback_code = match.group(1).strip() if match else cleaned
    return {"diagnosis": "", "fixed_code": fallback_code, "explanation": ""}


def _error_code(resp: requests.Response) -> str:
    try:
        return str(resp.json().get("error", {}).get("code", ""))
    except ValueError:
        return ""


class ZhipuClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        models: Optional[list] = None,
        timeout: int = 90,
    ):
        self.api_key = (api_key or os.environ.get("ZHIPU_API_KEY", "")).strip()
        if not self.api_key:
            raise LLMError("没有提供智谱 API Key。")
        self.models = models or list(FREE_MODELS)
        self.timeout = timeout
        self.last_model: Optional[str] = None

    def chat(self, messages: list, model: Optional[str] = None) -> str:
        candidates = [model] if model else []
        candidates += [m for m in self.models if m not in candidates]
        errors = []

        for name in candidates:
            for attempt in range(2):
                try:
                    resp = requests.post(
                        BASE_URL,
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": name,
                            "messages": messages,
                            "temperature": 0.2,
                        },
                        timeout=self.timeout,
                    )
                except requests.RequestException as exc:
                    errors.append(f"{name}: 网络错误 {exc}")
                    break

                if resp.status_code == 200:
                    try:
                        data = resp.json()
                        message = data["choices"][0]["message"]
                        content = message.get("content") or message.get("reasoning_content") or ""
                    except (ValueError, KeyError, IndexError) as exc:
                        raise LLMError(f"{name} 返回结构异常：{exc}；{resp.text[:300]}")
                    if not content.strip():
                        raise LLMError(f"{name} 返回了空内容。")
                    self.last_model = name
                    return content

                code = _error_code(resp)
                body = resp.text[:400]
                errors.append(f"{name}: HTTP {resp.status_code} code={code} {body}")

                if resp.status_code in (401, 403):
                    raise LLMError(f"Key 无效或无权限：HTTP {resp.status_code} {body}")
                if resp.status_code == 400:
                    raise LLMError(f"请求参数/余额问题：HTTP 400 {body}")
                if resp.status_code == 404:
                    break  # 换下一个模型
                if resp.status_code == 429 or code in ("1302", "1305"):
                    if attempt == 0:
                        time.sleep(1.5)
                        continue
                    break  # 重试后仍失败，换下一个模型
                raise LLMError(f"{name} 调用失败：HTTP {resp.status_code} {body}")

        raise LLMError("所有候选模型均调用失败：\n" + "\n".join(errors))

    def fix_code(
        self,
        task: dict,
        current_code: str,
        last_error: str,
        round_no: int,
        model: Optional[str] = None,
    ) -> dict:
        lang = task.get("language", "python")
        lang_label = "C++" if lang == "cpp" else "Python"
        extra_rule = (
            "注意：测试程序会另外提供 main 函数，fixed_code 中不要写 main 函数，"
            "只保留必要的 #include 和函数定义。"
            if lang == "cpp"
            else "fixed_code 中不要包含测试代码，但必须保留原有的函数定义和调用。"
        )
        if lang == "cpp" and task.get("check_mode") == "compile":
            extra_rule += "该任务只做编译检查，不需要运行程序，只要保证代码能通过编译即可。"
        system_prompt = (
            f"你是一个严谨的 {lang_label} 代码调试助手。"
            "你必须根据题目要求和实际运行结果定位 bug，并给出最小修复。"
            "只输出一个 JSON 对象，不要 Markdown 代码块，不要额外文字。"
            'JSON 字段固定为：{"diagnosis": "一句话根因", '
            f'"fixed_code": "修复后的完整可运行 {lang_label} 代码", '
            '"explanation": "一句话说明改了什么"}。'
            + extra_rule
        )
        user_parts = [
            f"编程语言：{lang_label}",
            f"题目：{task['description']}",
            "下面是当前代码：",
            f"```{lang}\n{current_code}\n```",
        ]
        if last_error.strip():
            user_parts.append(
                "上一次修复后运行测试仍未通过，测试输出/报错如下（请据此修正，不要重复同样的错误）：\n"
                f"{last_error.strip()[:2000]}"
            )
        else:
            user_parts.append("这是第 1 轮，请先分析 bug 并给出修复后的完整代码。")

        content = self.chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "\n\n".join(user_parts)},
            ],
            model=model,
        )
        obj = extract_json(content)
        fixed_code = str(obj.get("fixed_code", "")).strip()
        if not fixed_code:
            raise LLMError("模型没有返回 fixed_code。原始回复：" + content[:500])
        return {
            "diagnosis": str(obj.get("diagnosis", "")).strip(),
            "fixed_code": fixed_code,
            "explanation": str(obj.get("explanation", "")).strip(),
            "raw": content,
            "model": self.last_model or model or "",
        }

    def debug_custom(
        self,
        code: str,
        language: str,
        description: str,
        error_text: str,
        user_tests: str,
        last_code: str,
        last_error: str,
        round_no: int,
        model: Optional[str] = None,
    ) -> dict:
        """自定义代码调试：返回诊断、修复代码、说明和（Python）测试代码。"""
        lang_label = "C++" if language == "cpp" else "Python"
        if language == "cpp":
            rules = (
                "C++ 任务只做编译检查，不需要运行程序。fixed_code 必须是完整源文件（可以包含 main），"
                "test_code 固定返回空字符串。只修复导致编译失败的问题，不要改动无关逻辑。"
            )
        else:
            rules = (
                "Python 任务会真实运行测试。若用户提供了测试代码，test_code 必须原样返回用户测试代码；"
                "若用户没有提供测试代码，请根据功能描述生成 3—5 条 assert 测试，覆盖正常情况和至少一个边界情况，"
                "并在末尾打印 print('ALL_TESTS_PASSED')。fixed_code 不要包含测试代码。"
            )
        system_prompt = (
            f"你是一个严谨的 {lang_label} 代码调试助手。用户会粘贴或上传一段代码，请定位其中的语法错误、"
            "运行报错或逻辑问题，并给出完整、可运行的修复代码。只输出一个 JSON 对象，不要 Markdown 代码块，"
            "不要额外文字。JSON 字段固定为："
            '{"diagnosis": "一句话根因", "fixed_code": "修复后的完整代码", '
            '"explanation": "一句话说明改了什么", "test_code": "测试代码或空字符串"}。'
            + rules
        )
        user_parts = [
            f"编程语言：{lang_label}",
            "原始代码：",
            f"```{language}\n{code}\n```",
        ]
        if description.strip():
            user_parts.append("期望行为 / 功能描述：\n" + description.strip()[:3000])
        if error_text.strip():
            user_parts.append("用户提供的报错信息：\n" + error_text.strip()[:2000])
        if user_tests.strip() and language == "python":
            user_parts.append("用户提供的测试代码（必须原样返回）：\n" + user_tests.strip()[:3000])
        if round_no > 1 and last_code.strip():
            user_parts.append("上一轮修改后的代码：\n" + f"```{language}\n{last_code}\n```")
            user_parts.append(
                "上一轮验证仍未通过，输出如下（请据此修正，不要重复同样的错误）：\n"
                + (last_error.strip()[:2000] or "（无输出）")
            )
        else:
            user_parts.append("这是第 1 轮，请先分析问题并给出修复结果。")

        content = self.chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "\n\n".join(user_parts)},
            ],
            model=model,
        )
        obj = extract_json(content)
        fixed_code = str(obj.get("fixed_code", "")).strip()
        if not fixed_code:
            raise LLMError("模型没有返回 fixed_code。原始回复：" + content[:500])
        tests = user_tests.strip() if (language == "python" and user_tests.strip()) else str(obj.get("test_code", "")).strip()
        if language == "cpp":
            tests = ""
        return {
            "diagnosis": str(obj.get("diagnosis", "")).strip(),
            "fixed_code": fixed_code,
            "explanation": str(obj.get("explanation", "")).strip(),
            "test_code": tests,
            "raw": content,
            "model": self.last_model or model or "",
        }

    def generate_code(
        self,
        requirement: str,
        language: str,
        last_code: str = "",
        last_error: str = "",
        last_tests: str = "",
        round_no: int = 1,
        model: Optional[str] = None,
    ) -> dict:
        """自然语言生成代码：返回思路、步骤、完整代码、解释、复杂度和测试代码。"""
        lang_label = "C++" if language == "cpp" else "Python"
        if language == "cpp":
            rules = (
                "C++ 任务只做编译检查，不运行程序。code 必须是完整源文件（可以包含 main），"
                "test_code 固定返回空字符串；请确保代码能通过 g++ -std=c++17 编译。"
            )
        else:
            rules = (
                "Python 任务会真实运行测试。必须严格遵守："
                "① code 只包含实现代码和必要的示例/主程序，不要包含 assert 测试；"
                "② test_code 只包含 assert 断言和 print('ALL_TESTS_PASSED')；"
                "③ 绝对不要在 assert 中手写你心算的复杂期望数字或大字典（例如手算平均分、手数各等级人数很容易出错）；"
                "期望值必须在 test_code 里用 Python 表达式动态计算出来，例如："
                "expected_avg = round(sum(students.values()) / len(students), 2)；"
                "expected_passed = [n for n, s in students.items() if s >= 60]；"
                "然后再写 assert result['average'] == expected_avg、assert result['passed'] == expected_passed；"
                "④ 测试数据优先用 1—3 个学生、整十或整五的分数，先逐项 assert 每个返回值，不要用一条 assert 比较整个大字典；"
                "⑤ 写完后逐条检查每个 assert 是否符合题目规则；如果测试失败，先判断是代码错还是测试期望值写错，"
                "不要为了迁就错误测试而修改正确代码；⑥ 测试覆盖正常情况和边界情况（如空输入）。"
            )
        system_prompt = (
            f"你是一个严谨的 {lang_label} 编程助手。请根据用户的自然语言需求完成："
            "① 给出实现思路；② 给出算法步骤；③ 给出完整可运行的代码；④ 解释关键部分；"
            "⑤ 如果合适，给出时间/空间复杂度；⑥ 给出测试代码。"
            "只输出一个 JSON 对象，不要 Markdown 代码块，不要额外文字。JSON 字段固定为："
            '{"idea": "实现思路", "steps": ["步骤1", "步骤2"], "code": "完整代码", '
            '"explanation": "关键部分解释", "complexity": "复杂度说明", "test_code": "测试代码或空字符串"}。'
            + rules
        )
        user_parts = [f"编程语言：{lang_label}", f"功能需求：\n{requirement.strip()[:4000]}"]
        if round_no > 1 and last_code.strip():
            user_parts.append("上一版代码：\n" + f"```{language}\n{last_code}\n```")
            if last_tests.strip():
                user_parts.append("上一版测试代码：\n" + f"```python\n{last_tests.strip()}\n```")
            user_parts.append(
                "上一版运行测试/编译未通过，错误信息如下。请先逐条核对上一版测试断言中的期望值是否符合题目要求："
                "如果测试写错，请修正 test_code；如果实现代码错，请修正 code；不要为了迁就错误测试而修改正确代码。"
                "修正后重新输出全部字段：\n"
                + (last_error.strip()[:2000] or "（无输出）")
            )
        else:
            user_parts.append("这是第 1 轮，请完成需求并给出可运行代码。")

        content = self.chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "\n\n".join(user_parts)},
            ],
            model=model,
        )
        obj = extract_json(content)
        code = str(obj.get("code", "")).strip()
        if not code:
            raise LLMError("模型没有返回 code。原始回复：" + content[:500])
        steps = obj.get("steps", "")
        if isinstance(steps, list):
            steps = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(steps))
        tests = "" if language == "cpp" else str(obj.get("test_code", "")).strip()
        return {
            "idea": str(obj.get("idea", "")).strip(),
            "steps": str(steps).strip(),
            "code": code,
            "explanation": str(obj.get("explanation", "")).strip(),
            "complexity": str(obj.get("complexity", "")).strip(),
            "test_code": tests,
            "raw": content,
            "model": self.last_model or model or "",
        }
