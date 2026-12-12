from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
import shutil
import glob
import os
import re

# Load environment variables from .env file
load_dotenv()
strProject = os.getenv("GOOGLE_CLOUD_PROJECT")    # GCP project id
strLocation = os.getenv("GOOGLE_CLOUD_LOCATION")  # global

# Gemini Embedding model (Vertex AI)
embedding = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-2",
    vertexai=True,
    project=strProject,
    location=strLocation,
)

# Load crawling documents (data/docs/guide, data/docs/notice)
documents = []
for file_path in glob.glob("data/docs/**/*.md", recursive=True):
    with open(file_path, encoding="utf-8") as f:
        text = f.read()
    title = text.splitlines()[0].replace("# ", "")
    source = re.search(r"- 출처: (.+)", text)
    write_date = re.search(r"- 작성일: (.+)", text)
    documents.append(Document(
        page_content=text,
        metadata={
            "title": title,
            "source": source.group(1) if source else "",
            "date": write_date.group(1) if write_date else "",
        },
    ))
print(f"Loaded documents : {len(documents)}")

# Split documents into chunks
text_splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)
chunks = text_splitter.split_documents(documents)

# 잘린 조각도 어떤 문서인지 알 수 있게 앞에 문서 제목을 붙인다
for chunk in chunks:
    if not chunk.page_content.startswith("# "):
        chunk.page_content = f"[{chunk.metadata['title']}]\n{chunk.page_content}"
print(f"Split chunks : {len(chunks)}")

# Create Chroma DB
persist_directory = "data/chroma"
if os.path.exists(persist_directory):
    shutil.rmtree(persist_directory)

vector_DB = Chroma.from_documents(
    documents=chunks,
    embedding=embedding,
    collection_name="inhatc",
    persist_directory=persist_directory,
)
print(f"Chroma DB saved : {persist_directory}")

# Test retriever
retriever = vector_DB.as_retriever(search_kwargs={"k": 3})
for doc in retriever.invoke("졸업하려면 몇 학점이 필요해?"):
    print(" -", doc.metadata["title"])
