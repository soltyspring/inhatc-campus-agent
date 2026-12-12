# inhatc-campus-agent

인하공업전문대학 학교생활 도우미 챗봇 (2026 생성형 AI 프로그래밍 프로젝트)

학교 홈페이지의 학사 안내, 공지사항, 학사일정을 수집해서 질문에 답하는 LangGraph 에이전트입니다.

## 파일

| 파일 | 내용 |
|---|---|
| AI_Agent_Inhatc_Crawling.py | 학교 홈페이지 안내 페이지, 공지, 학사일정 수집 |
| AI_Agent_Inhatc_RAG.py | 수집한 문서로 Chroma 벡터DB 생성 |
| AI_Agent_Inhatc_Tools.py | 도구 5개 (문서 검색, 공지 조회, 학사일정, 졸업학점 계산, 웹 검색) |
| AI_Agent_Inhatc_LangGraph.py | LangGraph 그래프 + MemorySaver, 터미널 대화 |
| AI_Agent_Inhatc_Streamlit.py | Streamlit 채팅 화면 |
| data/ | 수집한 문서 (2026.12.12 기준) |

## 실행

```
pip install -r requirements.txt
gcloud auth application-default login
copy .env.example .env      # GOOGLE_CLOUD_PROJECT 수정
python AI_Agent_Inhatc_RAG.py
streamlit run AI_Agent_Inhatc_Streamlit.py
```

LLM은 Google Vertex AI의 Gemini 3.8 Flash, 임베딩은 gemini-embedding-2를 사용합니다.

## 테스트 결과

질문마다 어떤 도구를 사용했는지 답변 위의 Tool Calls에 표시됩니다.

### 첫 화면
<img src="docs/screenshots/00_home.png" width="500">

### 1. 학사일정 + D-day (get_academic_schedule)
다음 학기 수강신청 기간을 찾고 오늘 기준으로 며칠 남았는지 계산합니다.

<img src="docs/screenshots/01_schedule.png" width="600">

### 2. 학교 문서 검색 (search_school_info)
휴학 신청 기간과 방법을 학사안내와 학사공지에서 찾아 답합니다.

<img src="docs/screenshots/02_leave.png" width="600">

### 3. 최근 공지 조회 (get_recent_notices)
장학공지 게시판의 최근 공지를 보여줍니다.

<img src="docs/screenshots/03_notice.png" width="600">

### 4. 졸업학점 계산 + 대화 기억 (calculate_graduation_credits, MemorySaver)
3년제 졸업 기준으로 남은 학점과 학기당 필요한 학점을 계산하고, 다음 질문에서 앞에서 말한 학점을 기억합니다.

<img src="docs/screenshots/05_memory.png" width="600">

### 5. 통학버스 안내 (search_school_info)
주안역 무료 셔틀버스 운행 정보를 찾습니다.

<img src="docs/screenshots/06_bus.png" width="600">

### 6. 도구 여러 개 사용 (get_recent_notices + search_school_info)
교명 변경 투표 공지 목록과 본문을 함께 찾아 투표, 개표 일정을 답합니다.

<img src="docs/screenshots/07_multi.png" width="600">

### 7. 웹 검색 (web_search)
학교 문서에 없는 주소, 대표 전화번호는 웹 검색으로 찾습니다.

<img src="docs/screenshots/08_web.png" width="600">

### 8. 학과 교수진 (search_school_info)
학과 홈페이지에서 수집한 교수진 명단으로 답합니다.

<img src="docs/screenshots/09_prof.png" width="600">
