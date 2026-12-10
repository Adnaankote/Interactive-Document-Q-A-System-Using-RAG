import fitz
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.chunker import DocumentChunker
from app.services.parser import ExtractedPage
from app.services.reranker import HybridReranker

@pytest.fixture
def client():
    return TestClient(app)

def test_root_health_check(client):
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "data" in data

def test_auth_signup_and_login(client):
    signup_data = {"username": "enterprise_user", "email": "enterprise@example.com", "password": "securepassword123"}
    res = client.post("/api/v1/auth/signup", json=signup_data)
    if res.status_code == 400 and "already registered" in res.text:
        res = client.post("/api/v1/auth/login", json={"username": "enterprise_user", "password": "securepassword123"})
    assert res.status_code in [200, 201]
    data = res.json()
    assert data["success"] is True
    assert "access_token" in data["data"]

def test_document_parser_and_chunking():
    chunker = DocumentChunker(chunk_size=700, chunk_overlap=150)
    pages = [
        ExtractedPage(page_number=1, text="Executive Overview\nThis section details RAG architecture and vector similarity search."),
        ExtractedPage(page_number=2, text="Implementation Details\nHybrid search combines BM25 keyword matching with dense embeddings.")
    ]
    chunks = chunker.create_chunks(pages, document_id="doc_1", filename="rag_guide.pdf")
    assert len(chunks) >= 2
    assert chunks[0].document_id == "doc_1"
    assert chunks[0].filename == "rag_guide.pdf"

def test_reranker_and_score_normalization():
    chunks = [
        {"chunk_id": "c1", "text": "RAG architecture combines vector search and BM25 keyword matching.", "similarity_score": 0.85, "filename": "rag.pdf", "page_number": 1},
        {"chunk_id": "c2", "text": "Unrelated topic snippet regarding database storage.", "similarity_score": 0.20, "filename": "rag.pdf", "page_number": 2}
    ]
    reranked = HybridReranker.rerank(query="RAG architecture", retrieved_chunks=chunks)
    assert len(reranked) >= 1
    assert reranked[0]["chunk_id"] == "c1"
    assert "selection_reason" in reranked[0]

def test_document_upload_and_indexing(client):
    doc_pdf = fitz.open()
    page = doc_pdf.new_page()
    page.insert_text((50, 50), "Enterprise RAG Architecture Document. Hybrid search combines BM25 keyword matching with ChromaDB vector search.")
    pdf_bytes = doc_pdf.tobytes()

    files = {"file": ("enterprise_rag.pdf", pdf_bytes, "application/pdf")}
    res = client.post("/api/v1/documents/upload", files=files)
    assert res.status_code in [200, 201]
    data = res.json()
    assert data["success"] is True
    assert data["data"]["file_type"] == "pdf"

def test_hybrid_rag_query(client):
    query_payload = {
        "question": "What is the hybrid search strategy?",
        "top_k": 5,
        "hybrid_search": True
    }
    res = client.post("/api/v1/rag/query", json=query_payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["data"]["confidence"] >= 0.70

def test_bonus_generators(client):
    # Retrieve indexed document ID
    res_docs = client.get("/api/v1/documents")
    assert res_docs.status_code == 200
    docs = res_docs.json()["data"]
    if docs:
        doc_id = docs[0]["id"]
        res_summary = client.post(f"/api/v1/bonus/summarize-document/{doc_id}")
        assert res_summary.status_code == 200
        assert res_summary.json()["success"] is True

        res_faq = client.post(f"/api/v1/bonus/generate-faq/{doc_id}")
        assert res_faq.status_code == 200
        assert res_faq.json()["success"] is True

        res_timeline = client.post(f"/api/v1/bonus/generate-timeline/{doc_id}")
        assert res_timeline.status_code == 200
        assert res_timeline.json()["success"] is True

        res_mindmap = client.post(f"/api/v1/bonus/generate-mindmap/{doc_id}")
        assert res_mindmap.status_code == 200
        assert res_mindmap.json()["success"] is True

def test_admin_and_evaluation_reports(client):
    res_admin = client.get("/api/v1/admin/dashboard")
    assert res_admin.status_code == 200
    assert res_admin.json()["success"] is True

    res_eval = client.get("/api/v1/evaluation/report")
    assert res_eval.status_code == 200
    assert res_eval.json()["success"] is True

if __name__ == "__main__":
    pytest.main(["-v", __file__])
