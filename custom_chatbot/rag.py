import os
import requests

from dotenv import load_dotenv
from bs4 import BeautifulSoup
from pypdf import PdfReader
from docx import Document

from google import genai
import chromadb


# Load .env
load_dotenv()

API_KEY = os.getenv("GOOGLE_API_KEY")

if not API_KEY:
    raise ValueError("GOOGLE_API_KEY is missing from .env")


# Gemini client
client = genai.Client(
    api_key=API_KEY
)


# ChromaDB
chroma_client = chromadb.PersistentClient(
    path="chroma_db"
)

collection = chroma_client.get_or_create_collection(
    name="custom_chatbot"
)


# --------------------------------------------------
# GEMINI EMBEDDING
# --------------------------------------------------

def create_embedding(text):

    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
        config={
            "task_type": "RETRIEVAL_DOCUMENT"
        }
    )

    return result.embeddings[0].values


def create_query_embedding(text):

    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
        config={
            "task_type": "RETRIEVAL_QUERY"
        }
    )

    return result.embeddings[0].values


# --------------------------------------------------
# DOCUMENT READING
# --------------------------------------------------

def read_pdf(path):

    reader = PdfReader(path)

    text = ""

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text += page_text + "\n"

    return text


def read_docx(path):

    document = Document(path)

    text = ""

    for paragraph in document.paragraphs:

        if paragraph.text.strip():

            text += paragraph.text + "\n"

    return text


def read_txt(path):

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:

        return file.read()


def read_document(path):

    extension = path.lower().split(".")[-1]

    if extension == "pdf":

        return read_pdf(path)

    elif extension == "docx":

        return read_docx(path)

    elif extension == "txt":

        return read_txt(path)

    else:

        raise ValueError(
            "Only PDF, DOCX and TXT files are supported."
        )


# --------------------------------------------------
# WEBSITE READING
# --------------------------------------------------

def read_website(url):

    response = requests.get(
        url,
        timeout=15,
        headers={
            "User-Agent": "Mozilla/5.0"
        }
    )

    response.raise_for_status()

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    for tag in soup([
        "script",
        "style",
        "nav",
        "footer",
        "header"
    ]):

        tag.decompose()

    return soup.get_text(
        separator=" ",
        strip=True
    )


# --------------------------------------------------
# TEXT CHUNKING
# --------------------------------------------------

def split_text(
    text,
    chunk_size=1000
):

    chunks = []

    start = 0

    while start < len(text):

        chunk = text[
            start:start + chunk_size
        ]

        if chunk.strip():

            chunks.append(chunk)

        start += chunk_size

    return chunks


# --------------------------------------------------
# ADD DOCUMENT / WEBSITE TO CHROMADB
# --------------------------------------------------

def add_text(
    text,
    source
):

    chunks = split_text(text)

    if not chunks:

        return 0

    for i, chunk in enumerate(chunks):

        embedding = create_embedding(chunk)

        collection.add(

            ids=[
                f"{source}_{i}"
            ],

            documents=[
                chunk
            ],

            embeddings=[
                embedding
            ],

            metadatas=[
                {
                    "source": source
                }
            ]
        )

    return len(chunks)


# --------------------------------------------------
# ANSWER QUESTION
# --------------------------------------------------

def answer_question(question):

    if collection.count() == 0:

        return (
            "Please upload a document or "
            "add a website before asking a question."
        )


    # Create question embedding
    query_embedding = create_query_embedding(
        question
    )


    # Search ChromaDB
    results = collection.query(

        query_embeddings=[
            query_embedding
        ],

        n_results=4
    )


    documents = results["documents"][0]

    metadatas = results["metadatas"][0]


    if not documents:

        return (
            "I couldn't find this information "
            "in the uploaded documents or website."
        )


    # Combine retrieved documents
    context = "\n\n".join(
        documents
    )


    # RAG prompt
    prompt = f"""
You are a customized RAG chatbot.

Answer the question ONLY using the
provided context.

Do not use outside knowledge.

Do not make up information.

If the answer is not available in
the context, say:

I couldn't find this information in the
uploaded documents or website.


CONTEXT:

{context}


QUESTION:

{question}


ANSWER:
"""


    # Generate answer
    response = client.models.generate_content(
    model="gemini-3.6-flash",
    contents=prompt
    )  


    answer = response.text


    # Add sources
    sources = []

    for metadata in metadatas:

        source = metadata.get(
            "source",
            "Unknown"
        )

        if source not in sources:

            sources.append(source)


    answer += "\n\nSources:\n"

    for source in sources:

        answer += f"- {source}\n"


    return answer