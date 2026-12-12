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
