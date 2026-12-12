import requests
from bs4 import BeautifulSoup
from datetime import date
import json
import time
import re
import os

# Inha Technical College homepage
BASE_URL = "https://www.inhatc.ac.kr"
today = date.today().isoformat()

# Folders to save crawling results
os.makedirs("data/docs/guide", exist_ok=True)
os.makedirs("data/docs/notice", exist_ok=True)

# 대학생활 안내 페이지 (메뉴 번호 : 페이지 이름)
guide_pages = {
    123: "학사일정", 132: "주간주요일정", 131: "학사규정", 249: "대학생활안내",
    226: "수강신청", 251: "수업운영_수강신청", 227: "성적_종합평가", 228: "성적이의신청",
    236: "졸업학점", 232: "휴학_복학", 237: "등록_등록금납부", 239: "장학금",
    241: "근로장학생", 253: "개인정보등록", 254: "학생증발급", 3123: "통학버스",
    185: "무료셔틀버스", 255: "도서관", 256: "취업상담_일자리", 263: "학생상담_인권센터",
    536: "생활관", 268: "총학생회", 199: "AI컴퓨터학과",
}

# 컴퓨터정보공학과(AI소프트웨어학과) 홈페이지 페이지
dept_url = "https://cs.inhatc.ac.kr"
dept_pages = {1741: "학과소개", 1742: "학과연혁", 1743: "학과장인사말", 1764: "교수진소개"}

# 공지 게시판 (게시판 번호 : 게시판 이름)
boards = {11: "학사공지", 17: "장학공지", 33: "일반공지", 18: "행사공지", 19: "채용_근로공지"}


def get_html(url):
    """
    url의 HTML을 가져와 BeautifulSoup 객체로 반환합니다.
    학교 서버에 부담을 주지 않도록 요청 사이에 0.7초씩 쉽니다.
    """
    time.sleep(0.7)
    response = requests.get(url, timeout=20)
    return BeautifulSoup(response.text, "lxml")


def html_to_text(element):
    """
    본문 HTML을 텍스트로 바꿉니다.
    표(table)는 '칸 | 칸' 형태의 줄로 바꿔서 검색할 때 내용이 섞이지 않게 합니다.
    """
    for table in element.find_all("table"):
        rows = []
        for tr in table.find_all("tr"):
            cells = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
            rows.append(" | ".join(cells))
        table.replace_with("\n" + "\n".join(rows) + "\n")
    text = element.get_text("\n", strip=True)
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text)


# 1. Crawling guide pages
for menu_id, title in guide_pages.items():
    url = f"{BASE_URL}/kr/{menu_id}/subview.do"
    soup = get_html(url)
    content = soup.select_one("#_contentBuilder")
    if content is None:
        continue
    text = html_to_text(content)
    with open(f"data/docs/guide/{menu_id}_{title}.md", "w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n- 출처: {url}\n- 수집일: {today}\n\n{text}\n")
    print(f"[안내] {title} : {len(text)}자")

# 1-2. Crawling department pages (교수진 이메일은 저장하지 않음)
for menu_id, title in dept_pages.items():
    url = f"{dept_url}/cs/{menu_id}/subview.do"
    soup = get_html(url)
    content = soup.select_one("#_contentBuilder")
    if content is None:
        continue
    text = html_to_text(content)
    text = re.sub(r"이메일\n\S+@\S+\n?", "", text)
    text = text.replace("fnctId=profsrInfo,fnctNo=19\n", "")
    with open(f"data/docs/guide/cs{menu_id}_컴퓨터정보공학과_{title}.md", "w", encoding="utf-8") as f:
        f.write(f"# 컴퓨터정보공학과(AI소프트웨어학과) {title}\n\n- 출처: {url}\n- 수집일: {today}\n\n{text}\n")
    print(f"[학과] {title} : {len(text)}자")

# 2. Crawling notice boards (list + article)
notice_list = []
for board_id, board_name in boards.items():
    for page in [1, 2]:
        soup = get_html(f"{BASE_URL}/bbs/kr/{board_id}/artclList.do?page={page}")
        for tr in soup.select("table.board-table tbody tr"):
            link = tr.select_one("a[href*='artclView']")
            if link is None:
                continue
            article_id = re.search(r"/(\d+)/artclView", link["href"]).group(1)
            date_td = tr.select_one("td.td-date")
            notice = {
                "board": board_name,
                "id": int(article_id),
                "title": " ".join(link.get_text(" ", strip=True).split()),
                "date": date_td.get_text(strip=True).rstrip(".") if date_td else "",
                "url": f"{BASE_URL}/bbs/kr/{board_id}/{article_id}/artclView.do",
            }
            if notice["id"] not in [n["id"] for n in notice_list]:
                notice_list.append(notice)

    # 게시판마다 최근 글 15개는 본문까지 저장
    for notice in [n for n in notice_list if n["board"] == board_name][:15]:
        soup = get_html(notice["url"])
        content = soup.select_one(".view-con")
        if content is None:
            continue
        with open(f"data/docs/notice/{board_id}_{notice['id']}.md", "w", encoding="utf-8") as f:
            f.write(f"# [{board_name}] {notice['title']}\n\n- 작성일: {notice['date']}\n"
                    f"- 출처: {notice['url']}\n- 수집일: {today}\n\n{html_to_text(content)}\n")
    print(f"[공지] {board_name} 수집 완료")

with open("data/notices.json", "w", encoding="utf-8") as f:
    json.dump({"collected_at": today, "notices": notice_list}, f, ensure_ascii=False, indent=1)

# 3. Crawling academic calendar (학사일정 -> calendar.json)
soup = get_html(f"{BASE_URL}/kr/123/subview.do")
events = []
year = None
for node in soup.select_one("#_contentBuilder").find_all(string=True):
    text = node.strip()
    month_title = re.fullmatch(r"(\d{4})\.(\d{1,2})\.", text)  # 예: 2026.2.
    if month_title:
        year = int(month_title.group(1))
        continue
    if node.parent.name == "span" and node.parent.parent.name == "dt" and year:
        dates = re.findall(r"(\d{2})\.(\d{2})\.", text)
        dd = node.parent.parent.find_next_sibling("dd")
        if dates and dd:
            (m1, d1), (m2, d2) = dates[0], dates[-1]
            end_year = year + 1 if int(m2) < int(m1) else year
            events.append({"start": f"{year}-{m1}-{d1}", "end": f"{end_year}-{m2}-{d2}",
                           "title": " ".join(dd.get_text(" ", strip=True).split())})

with open("data/calendar.json", "w", encoding="utf-8") as f:
    json.dump({"collected_at": today, "source": f"{BASE_URL}/kr/123/subview.do", "events": events},
              f, ensure_ascii=False, indent=1)
print(f"[학사일정] {len(events)}건 저장")
