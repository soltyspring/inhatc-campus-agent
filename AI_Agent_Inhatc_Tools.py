from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from google import genai
from google.genai import types
from datetime import date, datetime
from typing import Literal
import json
import os

load_dotenv()
strProject = os.getenv("GOOGLE_CLOUD_PROJECT")
strLocation = os.getenv("GOOGLE_CLOUD_LOCATION")

# RAG Retriever with Chroma and Gemini Embeddings
embedding = GoogleGenerativeAIEmbeddings(model="gemini-embedding-2", vertexai=True,
                                         project=strProject, location=strLocation)
vector_DB = Chroma(collection_name="inhatc", embedding_function=embedding,
                   persist_directory="data/chroma")
retriever = vector_DB.as_retriever(search_kwargs={"k": 5})

# Gemini client for web search (Google Search grounding)
client = genai.Client(vertexai=True, project=strProject, location=strLocation)


# Tool 1 : 학교 문서 검색 (RAG)
@tool
def search_school_info(query: str) -> str:
    """인하공업전문대학 학사 안내, 규정, 공지 본문을 검색한다.
    졸업, 휴학/복학, 수강신청, 성적, 등록금, 장학금, 통학버스, 기숙사, 도서관 등
    학교 제도와 절차에 대한 질문에 먼저 사용한다."""
    docs = retriever.invoke(query)
    result = ""
    for i, doc in enumerate(docs, 1):
        result += f"[문서 {i}] {doc.metadata['title']} {doc.metadata['date']}\n"
        result += f"출처: {doc.metadata['source']}\n{doc.page_content}\n\n"
    return result


# Tool 2 : 최근 공지 목록
@tool
def get_recent_notices(keyword: str = "", board: Literal["전체", "학사공지", "장학공지", "일반공지",
                                                         "행사공지", "채용_근로공지"] = "전체",
                       limit: int = 5) -> str:
    """학교 홈페이지 게시판의 최근 공지 목록(제목, 작성일, 링크)을 보여준다.
    keyword가 있으면 제목에 그 단어가 들어간 공지만 찾는다."""
    with open("data/notices.json", encoding="utf-8") as f:
        data = json.load(f)
    notices = data["notices"]
    if board != "전체":
        notices = [n for n in notices if n["board"] == board]
    for word in keyword.split():
        notices = [n for n in notices if word in n["title"]]
    notices = sorted(notices, key=lambda n: n["date"], reverse=True)[:limit]

    result = f"(공지 수집일 {data['collected_at']} 기준)\n"
    for n in notices:
        result += f"- [{n['board']}] {n['title']} ({n['date']}) {n['url']}\n"
    return result if notices else result + "해당 공지가 없습니다."


# Tool 3 : 학사일정 + D-day
@tool
def get_academic_schedule(keyword: str = "", month: str = "") -> str:
    """2026학년도 학사일정(2026년 2월 ~ 2027년 2월)을 찾고 오늘 기준 D-day를 계산한다.
    keyword : 일정 이름에 들어간 단어 (예: 수강신청, 등록, 종강, 학위수여식)
    month : '2027-02' 형식. 둘 다 비우면 다가오는 일정 10개를 보여준다."""
    with open("data/calendar.json", encoding="utf-8") as f:
        data = json.load(f)
    today = date.today()
    events = data["events"]
    for word in keyword.split():
        events = [e for e in events if word in e["title"]]
    if month:
        events = [e for e in events if e["start"].startswith(month) or e["end"].startswith(month)]
    if not keyword and not month:
        events = [e for e in events if e["end"] >= today.isoformat()][:10]

    result = f"오늘 : {today}\n"
    for e in events:
        start = datetime.strptime(e["start"], "%Y-%m-%d").date()
        end = datetime.strptime(e["end"], "%Y-%m-%d").date()
        if end < today:
            status = "종료"
        elif start <= today:
            status = "진행 중"
        else:
            status = f"D-{(start - today).days}"
        result += f"- {e['start']} ~ {e['end']} {e['title']} [{status}]\n"
    result += f"(출처: {data['source']})"
    return result


# Tool 4 : 졸업학점 계산 (학교 홈페이지 졸업학점 기준, 2025년 2월 졸업자부터)
@tool
def calculate_graduation_credits(program: Literal["2년제", "3년제"], total_credits: int,
                                 liberal_credits: int = 0, major_credits: int = 0,
                                 semesters_left: int = 0) -> str:
    """지금까지 딴 학점으로 졸업까지 남은 학점을 계산한다.
    program : 2년제 또는 3년제 (모르면 먼저 사용자에게 물어본다)
    total_credits : 총 취득 학점, liberal_credits : 교양 학점, major_credits : 전공 학점
    semesters_left : 남은 학기 수 (알면 학기당 필요한 학점도 계산)"""
    rule = {"2년제": (72, 6, 60), "3년제": (108, 9, 94)}
    need_total, need_liberal, need_major = rule[program]

    left_total = max(0, need_total - total_credits)
    left_liberal = max(0, need_liberal - liberal_credits)
    left_major = max(0, need_major - major_credits)

    result = f"{program} 졸업 기준 : 총 {need_total}학점 (교양 {need_liberal}, 전공 {need_major} 이상)\n"
    result += f"- 총 학점 {total_credits}/{need_total} -> {left_total}학점 남음\n"
    result += f"- 교양 {liberal_credits}/{need_liberal} -> {left_liberal}학점 남음\n"
    result += f"- 전공 {major_credits}/{need_major} -> {left_major}학점 남음\n"
    if semesters_left > 0 and left_total > 0:
        result += f"- 남은 {semesters_left}학기 동안 학기당 평균 {left_total / semesters_left:.1f}학점 필요\n"
    result += "(졸업예정 학기에 1과목 이상 수강 필수, 출처: https://www.inhatc.ac.kr/kr/236/subview.do)"
    return result


# Tool 5 : 웹 검색 (Google Search)
@tool
def web_search(query: str) -> str:
    """학교 문서와 공지에 없는 내용이나 최신 정보를 인터넷에서 검색한다.
    학교 관련이면 query에 '인하공업전문대학'을 넣는다."""
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents=f"{query}\n검색 결과를 근거로 핵심만 정리하고 출처 사이트를 함께 적어줘.",
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
            thinking_config=types.ThinkingConfig(thinking_level="low"),
        ),
    )
    return response.text


tools = [search_school_info, get_recent_notices, get_academic_schedule,
         calculate_graduation_credits, web_search]
