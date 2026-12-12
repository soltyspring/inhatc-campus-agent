from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage
# Import Annotated and TypedDict : Annotated used to add metadata to types
from typing import Annotated
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver
from datetime import date
import os

from AI_Agent_Inhatc_Tools import tools

# Load environment variables from .env file
load_dotenv()
strProject = os.getenv("GOOGLE_CLOUD_PROJECT")
strLocation = os.getenv("GOOGLE_CLOUD_LOCATION")

# Initialize the Gemini model (Vertex AI)
LLM = ChatGoogleGenerativeAI(
    model="gemini-3.8-flash",
    vertexai=True,
    project=strProject,
    location=strLocation,
    thinking_level="low",     # 추론 강도 low : 응답 속도, 비용
)

# Bind tools to LLM (Function Calling)
LLM_with_tools = LLM.bind_tools(tools)

system_prompt = f"""너는 인하공업전문대학 학생들의 학교생활 질문에 답하는 도우미야. 오늘은 {date.today()}이야.
- 학교 제도, 절차 질문은 search_school_info로 학교 문서를 먼저 찾아보고 답해.
- 날짜, D-day는 get_academic_schedule, 공지는 get_recent_notices를 사용해.
- 학점 계산은 calculate_graduation_credits를 사용해. 학제나 학점을 모르면 먼저 물어봐.
- 학교 자료에 없거나 최신 정보가 필요할 때만 web_search를 사용해.
- 학교 문서와 웹 검색 결과가 다르면 학교 문서를 따르고, 웹 검색으로만 찾은 내용은 확인이 필요하다고 밝혀.
- 도구 결과에 없는 내용은 지어내지 말고, 모르면 학교 홈페이지나 담당 부서 확인을 안내해.
- 답변 끝에 근거로 쓴 출처 링크를 적어.
- 이모지는 쓰지 말고, 짧고 자연스러운 존댓말로 답해.
- 학교생활과 관계없는 질문은 답할 수 있는 범위를 짧게 안내해."""


# Define state structure using TypedDict
class State(TypedDict):
    """
    State Class는 TypedDict를 상속받습니다.

    속성:
        messages (Annotated[list, add_messages]): 메시지들은 "list" 타입을 가집니다.
        'add_messages' 함수는 메시지를 덮어쓰는 대신 리스트에 추가합니다.
    """
    messages: Annotated[list, add_messages]


# Create a state graph using the State type
graph_builder = StateGraph(State)


# Create a function to generate chatbot responses
def chatbot(state: State):
    """
    대화 기록을 보고 답변하거나, 필요한 도구(tool) 호출을 결정합니다.

    반환값:
        dict: {"messages": [LLM 응답 메시지]}
    """
    messages = [SystemMessage(system_prompt)] + state["messages"]
    return {"messages": [LLM_with_tools.invoke(messages)]}


# Add nodes : chatbot, tools
graph_builder.add_node("chatbot", chatbot)
graph_builder.add_node("tools", ToolNode(tools))

# Define the edges of the graph
graph_builder.add_edge(START, "chatbot")
graph_builder.add_conditional_edges("chatbot", tools_condition)  # tool 호출이 있으면 tools, 없으면 END
graph_builder.add_edge("tools", "chatbot")

# Compile graph with memory (MemorySaver : 대화 기억)
memory = MemorySaver()
graph = graph_builder.compile(checkpointer=memory)


def get_text(message):
    """Gemini 응답(content)이 리스트로 올 때 텍스트만 꺼냅니다."""
    if isinstance(message.content, str):
        return message.content
    return "".join(block.get("text", "") for block in message.content if isinstance(block, dict))


if __name__ == "__main__":
    config = {"configurable": {"thread_id": "1"}}

    # Store conversation history and interact with the chatbot
    while True:
        user_input = input("User\t: ")
        if user_input in ["exit", "quit", "q"]:
            break

        # Stream the chatbot's response
        for event in graph.stream({"messages": [HumanMessage(user_input)]}, config, stream_mode="values"):
            last_message = event["messages"][-1]
            if getattr(last_message, "tool_calls", None):
                for tool_call in last_message.tool_calls:
                    print(f"[Tool] {tool_call['name']} {tool_call['args']}")

        print(f"Assistant\t: {get_text(event['messages'][-1])}")
        print(f"\n Current Messages Count >  {len(event['messages'])}\n------------------------\n")
