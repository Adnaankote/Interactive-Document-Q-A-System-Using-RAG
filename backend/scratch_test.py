import httpx
import fitz

BASE_URL = "http://127.0.0.1:8000/api/v1"

def test_full_system():
    print("=== STARTING FULL SYSTEM AUDIT & TEST ===")
    client = httpx.Client(base_url=BASE_URL, timeout=30.0)

    # 1. Health check
    res = client.get("http://127.0.0.1:8000/")
    assert res.status_code == 200, f"Health check failed: {res.text}"
    print("1. Root Health Check: PASSED")

    # 2. Auth signup
    signup_data = {"username": "testuser", "email": "testuser@example.com", "password": "password123"}
    res = client.post("/auth/signup", json=signup_data)
    if res.status_code == 400 and "already registered" in res.text:
        res = client.post("/auth/login", json={"username": "testuser", "password": "password123"})
    assert res.status_code == 200, f"Auth failed: {res.text}"
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("2. Auth Signup / Login: PASSED")

    # 3. Document Upload - TXT
    files_txt = {"file": ("ai_notes.txt", b"Retrieval Augmented Generation (RAG) is a technique that combines an LLM with external document retrieval to answer questions accurately without hallucination.", "text/plain")}
    res = client.post("/documents/upload", files=files_txt, headers=headers)
    assert res.status_code == 200, f"TXT upload failed: {res.text}"
    doc1 = res.json()["document"]
    print(f"3. TXT Upload: PASSED (Doc ID: {doc1['id']})")

    # 4. Document Upload - PDF
    doc_pdf = fitz.open()
    page = doc_pdf.new_page()
    page.insert_text((50, 50), "Company Policy Document. Employees must follow security protocols. Remote work is permitted on Fridays.")
    pdf_bytes = doc_pdf.tobytes()
    files_pdf = {"file": ("company_policy.pdf", pdf_bytes, "application/pdf")}
    res = client.post("/documents/upload", files=files_pdf, headers=headers)
    assert res.status_code == 200, f"PDF upload failed: {res.text}"
    doc2 = res.json()["document"]
    print(f"4. PDF Upload: PASSED (Doc ID: {doc2['id']})")

    # 5. List Documents
    res = client.get("/documents", headers=headers)
    assert res.status_code == 200, f"List docs failed: {res.text}"
    docs = res.json()
    assert len(docs) >= 2
    print(f"5. Document List: PASSED ({len(docs)} documents)")

    # 6. RAG Query
    query_payload = {
        "question": "What are the advantages of Retrieval Augmented Generation?",
        "top_k": 5
    }
    res = client.post("/rag/query", json=query_payload, headers=headers)
    assert res.status_code == 200, f"RAG query failed: {res.text}"
    rag_res = res.json()
    assert "answer" in rag_res
    assert rag_res["confidence"] > 0
    print(f"6. RAG Query: PASSED (Confidence: {rag_res['confidence']*100}%, Session: {rag_res['session_id'][:8]})")

    # 7. Document Summarization
    res = client.post(f"/bonus/summarize-document/{doc1['id']}", headers=headers)
    assert res.status_code == 200, f"Summarize failed: {res.text}"
    print("7. Document Summarize: PASSED")

    # 8. Document Comparison
    res = client.post("/bonus/compare-documents", json={"doc_id_1": doc1["id"], "doc_id_2": doc2["id"]}, headers=headers)
    assert res.status_code == 200, f"Compare failed: {res.text}"
    print("8. Document Comparison: PASSED")

    # 9. Evaluation Report
    res = client.get("/evaluation/report", headers=headers)
    assert res.status_code == 200, f"Evaluation report failed: {res.text}"
    print("9. Evaluation Report: PASSED")

    # 10. Admin Dashboard
    res = client.get("/admin/dashboard", headers=headers)
    assert res.status_code == 200, f"Admin dashboard failed: {res.text}"
    print("10. Admin Dashboard: PASSED")

    print("\n=== ALL BACKEND ENDPOINTS & RAG PIPELINES AUDITED AND WORKING 100% ===")

if __name__ == "__main__":
    test_full_system()
