---
sdk: streamlit
app_file: app.py
---

# AI 代码调试 Agent（ModelScope 创空间部署版）

人工智能导论课程设计：基于大语言模型的 Python/C++ 代码调试 Agent。

三种模式：
- 20 题题库评测
- 自定义代码调试（粘贴/上传 Python/C++ 代码）
- 自然语言生成代码并自测

部署需要在创空间「环境变量 / Secrets」中配置 `ZHIPU_API_KEY`（智谱标准 API Key），应用会从进程环境变量读取。
