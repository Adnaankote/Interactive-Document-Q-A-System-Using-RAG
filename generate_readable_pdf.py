import fitz

def generate_pdf(output_path: str):
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4 standard

    # Colors
    HEADER_BG = fitz.utils.getColor("navy")
    ACCENT_COLOR = fitz.utils.getColor("indigo")
    TEXT_COLOR = fitz.utils.getColor("black")
    MUTED_COLOR = fitz.utils.getColor("darkgray")
    LIGHT_BG = fitz.utils.getColor("whitesmoke")
    BORDER_COLOR = fitz.utils.getColor("lightslategrey")

    # Header Banner Box
    rect_header = fitz.Rect(30, 30, 565, 95)
    page.draw_rect(rect_header, color=HEADER_BG, fill=HEADER_BG)

    # Title inside Banner Box
    page.insert_text(
        fitz.Point(45, 58),
        "AI Research Notes: Retrieval-Augmented Generation (RAG)",
        fontsize=14,
        color=fitz.utils.getColor("white"),
        fontname="hebo"
    )

    page.insert_text(
        fitz.Point(45, 78),
        "Enterprise Technical Documentation & Security Guidelines",
        fontsize=10,
        color=fitz.utils.getColor("lightcyan"),
        fontname="helv"
    )

    y = 115

    sections = [
        ("1. Core System Components", 
         "A typical RAG system consists of a document loader, text splitter, embedding model, vector database, retriever, prompt template, and a large language model."),
        
        ("2. Vector Databases & Indexing", 
         "Vector databases such as ChromaDB, FAISS, and Pinecone store high-dimensional embeddings and enable fast similarity search using cosine similarity or related distance metrics."),
        
        ("3. Document Chunking Strategy", 
         "Large documents are split into smaller chunks (typically 500-1000 characters) with overlap to preserve context across boundaries. Overlap between 100 and 200 characters is standard."),
        
        ("4. Text Embeddings", 
         "Embeddings convert text into dense numerical vectors (e.g. 768 dimensions). Similar semantic meanings produce nearby vectors within embedding space."),
        
        ("5. Key System Advantages", 
         "RAG drastically reduces LLM hallucinations, provides verifiable source-grounded answers, supports private enterprise documents, and avoids expensive model retraining."),
        
        ("6. System Limitations", 
         "Poor chunking strategies, weak embedding models, or inaccurate vector retrieval can degrade overall answer quality and precision."),
        
        ("7. Enterprise Best Practices", 
         "Implement structured metadata filtering, inline citations, cross-encoder reranking, hybrid search (BM25 + Vector), OCR for scanned PDFs, and conversation memory."),
    ]

    for title, content in sections:
        page.insert_text(fitz.Point(40, y), title, fontsize=11, color=ACCENT_COLOR, fontname="hebo")
        y += 16

        rect_text = fitz.Rect(40, y, 555, y + 40)
        page.insert_textbox(rect_text, content, fontsize=9.5, color=TEXT_COLOR, fontname="helv")
        y += 40

        page.draw_line(fitz.Point(40, y), fitz.Point(555, y), color=BORDER_COLOR, width=0.5)
        y += 10

    # Callout Box: Sample Company Policy
    rect_box = fitz.Rect(40, y, 555, y + 115)
    page.draw_rect(rect_box, color=BORDER_COLOR, fill=LIGHT_BG)

    page.insert_text(fitz.Point(55, y + 20), "8. Sample Company Security & Remote Work Policy", fontsize=11, color=HEADER_BG, fontname="hebo")

    policy_bullets = (
        "• Cybersecurity Training: Employees must complete cybersecurity training within 30 days of joining.\n"
        "• Password Rotation: Passwords must be updated every 90 days following security guidelines.\n"
        "• Remote Work Policy: Remote work is permitted up to 3 days per week with manager approval.\n"
        "• Non-Disclosure & Confidentiality: Confidential documents must not be shared outside the organization."
    )

    rect_policy = fitz.Rect(55, y + 28, 540, y + 105)
    page.insert_textbox(rect_policy, policy_bullets, fontsize=9, color=TEXT_COLOR, fontname="helv")

    # Footer
    page.draw_line(fitz.Point(30, 805), fitz.Point(565, 805), color=BORDER_COLOR, width=0.5)
    page.insert_text(fitz.Point(40, 820), "RAG_Test_Document | Enterprise Knowledge Assistant", fontsize=8, color=MUTED_COLOR, fontname="helv")
    page.insert_text(fitz.Point(500, 820), "Page 1 of 1", fontsize=8, color=MUTED_COLOR, fontname="helv")

    doc.save(output_path)
    doc.close()
    print(f"Successfully generated formatted PDF at {output_path}")

if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "RAG_Test_Document_Formatted.pdf"
    generate_pdf(out)
