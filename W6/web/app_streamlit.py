#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W6 演示界面（框架版）：Streamlit
==============================================================
和标准库版（server.py）功能等价，但代码量从 ~180 行降到 ~50 行。
这正是 W2 那次"A simple framework saves time"的延续——
你理解了 HTTP 原理（标准库版），再看框架帮你省了什么。

运行（需先 pip install streamlit）：
    streamlit run app_streamlit.py
"""
import sys
from pathlib import Path

try:
    import streamlit as st
except ImportError:
    raise SystemExit("需要安装 streamlit：pip install streamlit")

AGENT_DIR = Path(__file__).parent.parent / "agent"
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))
from sop_agent import SOPAgent

st.set_page_config(page_title="电商 SOP 智能体", page_icon="🛒", layout="wide")
st.title("🛒 电商 SOP 智能体")
st.caption("FDE 作品集 · W1-W5 集成 Demo · ReAct Agent + Function Calling")

# 单例缓存：避免每次交互都重新加载知识库/训练模型
@st.cache_resource
def get_agent():
    return SOPAgent()

agent = get_agent()

# 侧边栏：能力说明 + 示例问题
with st.sidebar:
    st.subheader("能力清单")
    cap = agent.capabilities()
    for f in cap["features"]:
        st.markdown(f"✓ {f}")
    st.divider()
    st.subheader("试试这些")
    examples = [t["example"] for t in cap["tools"]] + ["今天天气怎么样（越界测试）"]
    for ex in examples:
        if st.button(ex, use_container_width=True):
            # 点击即问：存入待处理队列，下方主逻辑直接当本轮提问处理。
            # 不用 chat_input(value=...) 预填——该参数 Streamlit 从未支持，
            # 且预填后仍需用户再按一次回车，多一步。
            st.session_state["pending_question"] = ex.replace("（越界测试）", "")

# 对话历史
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and msg.get("trace"):
            with st.expander(f"🔍 决策链路（{msg.get('iterations')} 轮）"):
                for step in msg["trace"]:
                    tag = {"think": "💭 思考", "action": "🔧 行动", "observe": "👁 观察"}[step["type"]]
                    st.markdown(f"**{tag}**：{step['text']}")
                if msg.get("sources"):
                    st.caption("📚 来源：" + "、".join(msg["sources"]))

# 优先处理示例按钮点击（pending_question），否则读聊天输入框。
# chat_input 不支持 value 预填，所以走"点击即问"而非"预填再回车"。
pending = st.session_state.pop("pending_question", None)
q = pending or st.chat_input("输入问题，如：C001 的订单到哪了")
if q:
    st.session_state.messages.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.markdown(q)
    with st.chat_message("assistant"):
        with st.spinner("思考中…"):
            result = agent.ask(q)
        st.markdown(result["answer"])
        with st.expander(f"🔍 决策链路（{result['iterations']} 轮）"):
            for step in result["trace"]:
                tag = {"think": "💭 思考", "action": "🔧 行动", "observe": "👁 观察"}[step["type"]]
                st.markdown(f"**{tag}**：{step['text']}")
            if result["sources"]:
                st.caption("📚 来源：" + "、".join(result["sources"]))
    st.session_state.messages.append({
        "role": "assistant", "content": result["answer"],
        "trace": result["trace"], "sources": result["sources"],
        "iterations": result["iterations"],
    })
