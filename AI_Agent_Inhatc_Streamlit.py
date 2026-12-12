import streamlit as st
from langchain_core.messages import HumanMessage
from AI_Agent_Inhatc_LangGraph import graph, get_text
import uuid

st.title("💬 인하공전 학교생활 도우미")                          # Streamlit UI
st.caption("🚀 A Streamlit chatbot powered by Gemini & LangGraph")

if "messages" not in st.session_state:
    st.session_state["messages"] = [                               # Initial message of st.session_state
        {"role": "assistant", "content": "학교생활에 대해 궁금한 점을 물어보세요."}
    ]
    st.session_state["thread_id"] = str(uuid.uuid4())             # LangGraph memory id

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg.get("tool_calls"):                                  # Tool call history
            with st.expander("Tool Calls"):
                for tool_call in msg["tool_calls"]:
                    st.code(tool_call, language="python")
        st.write(msg["content"])

if user_input := st.chat_input("Message를 입력하세요."):          # Chat User input
    # Append user message to conversation history
    st.session_state.messages.append({"role": "user", "content": user_input})
    st.chat_message("user").write(user_input)

    config = {"configurable": {"thread_id": st.session_state["thread_id"]}}
    tool_calls = []

    # Show loading spinner
    with st.spinner("AI is thinking..."):
        for event in graph.stream({"messages": [HumanMessage(user_input)]}, config, stream_mode="values"):
            last_message = event["messages"][-1]
            for tool_call in getattr(last_message, "tool_calls", None) or []:
                tool_calls.append(f"{tool_call['name']}({tool_call['args']})")
        AI_message = get_text(event["messages"][-1])

    # Append AI_message to session state
    st.session_state.messages.append({"role": "assistant", "content": AI_message, "tool_calls": tool_calls})

    # Display AI response to browser
    with st.chat_message("assistant"):
        if tool_calls:
            with st.expander("Tool Calls"):
                for tool_call in tool_calls:
                    st.code(tool_call, language="python")
        st.write(AI_message)
