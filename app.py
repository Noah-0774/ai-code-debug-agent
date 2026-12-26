"""AI 代码调试 Agent v2（Streamlit 界面）。

三种模式：
1. 题库评测（20 题）
2. 自定义代码调试（粘贴/上传代码，模型诊断修复并本地验证）
3. 自然语言生成代码（描述功能，模型给思路、步骤、代码、测试并本地验证）

启动：双击 D:\\coding\\ai_final\\启动v0.bat
"""

import os

import streamlit as st

from agent import debug_custom, generate_code_agent, repair
from tasks import TASKS
from zhipu_client import FREE_MODELS, LLMError, ZhipuClient

st.set_page_config(page_title="AI 代码调试 Agent v2", page_icon="🛠️", layout="wide")
st.title("🛠️ AI 代码调试 Agent v2")
st.caption(
    "支持三种用法：① 20 题题库评测；② 粘贴/上传任意代码进行诊断修复；③ 用自然语言描述功能，生成思路、步骤、代码和测试。"
)
st.caption(
    "说明：Python 代码会真实运行测试；C++ 因 Windows 智能应用控制会阻止运行未签名 exe，当前采用 g++ 编译检查模式。"
)

def read_configured_key() -> str:
    key = os.environ.get("ZHIPU_API_KEY", "").strip()
    try:
        secret = st.secrets.get("ZHIPU_API_KEY", "")
        if secret:
            key = str(secret).strip()
    except Exception:
        pass
    return key


configured_key = read_configured_key()
MAX_ACTIONS_PER_SESSION = 80

with st.sidebar:
    st.header("设置")
    if configured_key:
        api_key = configured_key
        st.success("已配置演示用 API Key")
    else:
        api_key = st.text_input(
            "智谱 API Key",
            type="password",
            value="",
            help="只用标准 API Key；不会保存到磁盘。",
        )
    default_model_index = FREE_MODELS.index("glm-4-flash-250414") if "glm-4-flash-250414" in FREE_MODELS else 0
    preferred_model = st.selectbox("首选模型", FREE_MODELS, index=default_model_index)
    max_rounds = st.slider("最多修复轮数", min_value=1, max_value=5, value=3)
    st.caption(
        "默认选稳定的 glm-4-flash-250414；若返回 1305/1302 会自动重试并切换候选模型。"
    )


def allow_action() -> bool:
    used = int(st.session_state.get("agent_actions", 0))
    if used >= MAX_ACTIONS_PER_SESSION:
        st.error(
            f"本次会话的调用次数已达上限（{MAX_ACTIONS_PER_SESSION} 次）。"
            "刷新浏览器页面后可以重新开始。"
        )
        return False
    st.session_state["agent_actions"] = used + 1
    return True


def make_client() -> ZhipuClient:
    models = [preferred_model] + [m for m in FREE_MODELS if m != preferred_model]
    return ZhipuClient(api_key=api_key.strip(), models=models)


def decode_upload(uploaded) -> str:
    data = uploaded.getvalue()
    for enc in ("utf-8", "gbk"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def show_run_output(rec, compile_only: bool):
    if rec.passed:
        st.code(rec.stdout.strip() or ("编译通过" if compile_only else "通过"), language="text")
    else:
        output = rec.stderr.strip() or rec.stdout.strip() or "（无输出）"
        if rec.timed_out:
            output = "运行超时，进程已被终止。\n" + output
        st.code(output[-2000:], language="text")


tab_tasks, tab_debug, tab_generate = st.tabs(
    ["📚 题库评测（20 题）", "🔧 自定义代码调试", "✨ 自然语言生成代码"]
)

# ================= 模式一：题库评测 =================
with tab_tasks:
    task_by_title = {t["title"]: t for t in TASKS}
    title = st.selectbox("选择测试任务", list(task_by_title.keys()), key="task_select")
    task = task_by_title[title]
    lang = task.get("language", "python")
    lang_show = "cpp" if lang == "cpp" else "python"

    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("原始代码（有 bug）")
        st.code(task["buggy_code"], language=lang_show)
    with col2:
        st.subheader("题目要求")
        st.info(task["description"])

    if st.button("开始修复", type="primary", key="task_run_btn"):
        if not api_key.strip():
            st.error("请先在左侧填入智谱 API Key。")
        elif not allow_action():
            pass
        else:
            try:
                with st.spinner("Agent 正在诊断并运行测试，请稍候……"):
                    result = repair(task, make_client(), max_rounds=max_rounds)
                st.session_state["repair_result"] = result
                st.session_state["repair_task_id"] = task["id"]
            except LLMError as exc:
                st.session_state.pop("repair_result", None)
                st.error(f"调用失败：{exc}")

    result = st.session_state.get("repair_result")
    if result is not None and st.session_state.get("repair_task_id") == task["id"]:
        st.divider()
        if result.success:
            st.success(f"✅ 修复成功，共用 {len(result.rounds)} 轮。")
        else:
            st.error(f"❌ 未能修复：{result.error}")

        for rec in result.rounds:
            if task.get("check_mode") == "compile":
                status = "✅ 编译通过" if rec.passed else "❌ 编译失败"
            else:
                status = "✅ 测试通过" if rec.passed else "❌ 测试未通过"
            with st.expander(
                f"第 {rec.round_no} 轮 · {status} · 模型 {rec.model} · 运行 {rec.duration:.2f}s",
                expanded=rec.passed or rec.round_no == len(result.rounds),
            ):
                st.markdown("**模型诊断：**")
                st.write(rec.diagnosis or "（模型没有给出诊断）")
                st.markdown("**模型给出的修复代码：**")
                st.code(rec.fixed_code, language=lang_show)
                if rec.explanation:
                    st.markdown("**修改说明：**")
                    st.write(rec.explanation)
                st.markdown("**本地测试结果：**")
                show_run_output(rec, compile_only=(task.get("check_mode") == "compile"))

        if result.success:
            st.subheader("最终通过测试的代码")
            st.code(result.final_code, language=lang_show)

# ================= 模式二：自定义代码调试 =================
with tab_debug:
    st.subheader("粘贴或上传你的代码，让 Agent 指出并修改错误")
    st.caption(
        "Python：会真实运行测试；可以填写期望行为，让模型生成测试用例，也可以自己提供测试代码。"
        "C++：当前只做编译检查。"
    )
    debug_lang_choice = st.radio(
        "编程语言", ["Python", "C++（编译检查）"], horizontal=True, key="debug_lang"
    )
    debug_language = "cpp" if debug_lang_choice.startswith("C++") else "python"
    debug_lang_show = "cpp" if debug_language == "cpp" else "python"

    uploaded = st.file_uploader(
        "上传代码文件（可选，支持 .py / .cpp / .cc / .cxx / .txt）",
        type=["py", "cpp", "cc", "cxx", "txt"],
        key="debug_uploader",
    )
    uploaded_text = decode_upload(uploaded) if uploaded is not None else ""

    if uploaded_text:
        st.success(f"已读取文件：{uploaded.name}（{len(uploaded_text)} 字符），内容已填入下方编辑框。")
        debug_code = st.text_area(
            "代码（可直接编辑）",
            value=uploaded_text,
            height=260,
            key=f"debug_code_upload_{uploaded.name}_{uploaded.size}",
        )
    else:
        debug_code = st.text_area(
            "代码（直接粘贴到这里）",
            height=260,
            placeholder="把 Python 或 C++ 代码粘贴到这里，也可以从上方上传文件。",
            key="debug_code_text",
        )

    debug_desc = st.text_area(
        "期望行为 / 功能描述（可选，但建议填写）",
        height=90,
        placeholder="例如：这个函数应该返回列表中所有偶数的平方；输入空列表时应返回空列表。",
        key="debug_desc",
    )
    debug_error = st.text_area(
        "报错信息（可选）",
        height=80,
        placeholder="把终端里的报错信息粘贴到这里，例如 SyntaxError / IndexError / 编译错误。",
        key="debug_error",
    )
    if debug_language == "python":
        with st.expander("自定义测试代码（可选，Python）"):
            debug_tests = st.text_area(
                "测试代码（assert 断言；系统会自动在末尾添加 ALL_TESTS_PASSED 标记）",
                height=120,
                placeholder="assert add(2, 3) == 5\nassert add(-1, 1) == 0",
                key="debug_tests",
            )
    else:
        debug_tests = ""
        st.info("C++ 模式只检查能否通过 g++ 编译，不运行程序，因此不需要测试代码。")

    if st.button("分析并修复", type="primary", key="debug_run_btn"):
        if not api_key.strip():
            st.error("请先在左侧填入智谱 API Key。")
        elif not debug_code.strip():
            st.error("请先粘贴代码或上传代码文件。")
        elif not allow_action():
            pass
        else:
            try:
                with st.spinner("Agent 正在分析并修复，请稍候……"):
                    debug_result = debug_custom(
                        code=debug_code,
                        language=debug_language,
                        description=debug_desc,
                        error_text=debug_error,
                        user_tests=debug_tests,
                        client=make_client(),
                        max_rounds=max_rounds,
                    )
                st.session_state["debug_result"] = debug_result
                st.session_state["debug_result_lang"] = debug_language
            except LLMError as exc:
                st.session_state.pop("debug_result", None)
                st.error(f"调用失败：{exc}")

    debug_result = st.session_state.get("debug_result")
    if debug_result is not None:
        res_lang = st.session_state.get("debug_result_lang", debug_language)
        res_lang_show = "cpp" if res_lang == "cpp" else "python"
        st.divider()
        if debug_result.success:
            st.success(f"✅ 修复成功，共用 {len(debug_result.rounds)} 轮。")
        else:
            st.error(f"❌ 未能修复：{debug_result.error}")

        for rec in debug_result.rounds:
            if res_lang == "cpp":
                status = "✅ 编译通过" if rec.passed else "❌ 编译失败"
            else:
                status = "✅ 测试通过" if rec.passed else "❌ 测试未通过"
            with st.expander(
                f"第 {rec.round_no} 轮 · {status} · 模型 {rec.model} · 运行 {rec.duration:.2f}s",
                expanded=rec.passed or rec.round_no == len(debug_result.rounds),
            ):
                st.markdown("**模型诊断：**")
                st.write(rec.diagnosis or "（模型没有给出诊断）")
                st.markdown("**修复后的完整代码：**")
                st.code(rec.fixed_code, language=res_lang_show)
                if rec.test_code:
                    st.markdown("**本轮使用的测试代码：**")
                    st.code(rec.test_code, language="python")
                if rec.explanation:
                    st.markdown("**修改说明：**")
                    st.write(rec.explanation)
                st.markdown("**本地验证结果：**")
                show_run_output(rec, compile_only=(res_lang == "cpp"))

        if debug_result.success:
            st.subheader("最终代码")
            st.code(debug_result.final_code, language=res_lang_show)
            ext = "cpp" if res_lang == "cpp" else "py"
            st.download_button(
                "下载修复后的代码",
                data=debug_result.final_code,
                file_name=f"fixed_code.{ext}",
                key="debug_download",
            )

# ================= 模式三：自然语言生成代码 =================
with tab_generate:
    st.subheader("用自然语言描述你想实现的功能，Agent 生成代码并自测")
    st.caption(
        "Agent 会给出实现思路、算法步骤、完整代码、关键解释、复杂度和测试样例；Python 会真实运行测试，C++ 做编译检查。"
    )
    gen_lang_choice = st.radio(
        "编程语言", ["Python", "C++（编译检查）"], horizontal=True, key="gen_lang"
    )
    gen_language = "cpp" if gen_lang_choice.startswith("C++") else "python"
    gen_lang_show = "cpp" if gen_language == "cpp" else "python"

    gen_requirement = st.text_area(
        "功能需求",
        height=150,
        placeholder=(
            "例如：写一个函数 is_palindrome(s)，判断字符串是否为回文，忽略大小写、空格和标点符号，并给出测试样例。\n"
            "或者：读取一个 CSV 文件，统计指定列的均值、最大值和缺失值数量。"
        ),
        key="gen_requirement",
    )
    if st.button("生成代码", type="primary", key="gen_run_btn"):
        if not api_key.strip():
            st.error("请先在左侧填入智谱 API Key。")
        elif not gen_requirement.strip():
            st.error("请先描述你想实现的功能。")
        elif not allow_action():
            pass
        else:
            try:
                with st.spinner("Agent 正在生成代码、测试并验证，请稍候……"):
                    gen_result = generate_code_agent(
                        requirement=gen_requirement,
                        language=gen_language,
                        client=make_client(),
                        max_rounds=max_rounds,
                    )
                st.session_state["gen_result"] = gen_result
                st.session_state["gen_result_lang"] = gen_language
            except LLMError as exc:
                st.session_state.pop("gen_result", None)
                st.error(f"调用失败：{exc}")

    gen_result = st.session_state.get("gen_result")
    if gen_result is not None:
        res_lang = st.session_state.get("gen_result_lang", gen_language)
        res_lang_show = "cpp" if res_lang == "cpp" else "python"
        st.divider()
        if gen_result.success:
            st.success(f"✅ 生成并通过验证，共用 {len(gen_result.rounds)} 轮。")
        else:
            st.error(f"❌ 未通过验证：{gen_result.error}")

        last = gen_result.rounds[-1] if gen_result.rounds else None
        if last is not None:
            st.markdown("### 实现思路")
            st.write(last.idea or "（模型没有给出思路）")
            if last.steps:
                st.markdown("### 算法步骤")
                st.write(last.steps)
            st.markdown("### 生成的代码")
            st.code(last.code, language=res_lang_show)
            if last.test_code:
                st.markdown("### 测试代码")
                st.code(last.test_code, language="python")
            if last.explanation:
                st.markdown("### 关键部分解释")
                st.write(last.explanation)
            if last.complexity:
                st.markdown("### 复杂度")
                st.write(last.complexity)
            st.markdown("### 本地验证结果")
            if res_lang == "cpp":
                st.code(last.stdout.strip() or "编译通过（仅编译检查）", language="text")
            elif last.passed:
                st.code(last.stdout.strip() or "ALL_TESTS_PASSED", language="text")
            else:
                show_run_output(last, compile_only=False)

        if len(gen_result.rounds) > 1:
            with st.expander(f"查看全部 {len(gen_result.rounds)} 轮过程"):
                for rec in gen_result.rounds:
                    status = "✅ 通过" if rec.passed else "❌ 未通过"
                    st.markdown(f"**第 {rec.round_no} 轮 · {status} · 模型 {rec.model}**")
                    st.code(rec.code, language=res_lang_show)

        if gen_result.success:
            ext = "cpp" if res_lang == "cpp" else "py"
            st.download_button(
                "下载生成的代码",
                data=gen_result.final_code,
                file_name=f"generated_code.{ext}",
                key="gen_download",
            )
