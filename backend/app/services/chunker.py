import re
from typing import List, Dict, Any
from app.services.parser import ExtractedPage


class ChunkObject:
    def __init__(
        self,
        chunk_id: str,
        document_id: str,
        filename: str,
        page_number: int,
        chunk_number: int,
        section: str,
        heading: str,
        text: str,
        metadata: Dict[str, Any]
    ):
        self.chunk_id = chunk_id
        self.document_id = document_id
        self.filename = filename
        self.page_number = page_number
        self.chunk_number = chunk_number
        self.section = section
        self.heading = heading
        self.text = text
        self.metadata = metadata

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "filename": self.filename,
            "page_number": self.page_number,
            "chunk_number": self.chunk_number,
            "section": self.section,
            "heading": self.heading,
            "text": self.text,
            "metadata": self.metadata
        }


class DocumentChunker:
    """Production Paragraph & Heading Aware Document Chunker (Target Chunk Size: 700, Overlap: 150)."""

    def __init__(self, chunk_size: int = 700, chunk_overlap: int = 150):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    @staticmethod
    def _is_heading(line: str) -> bool:
        """Detects section headings (Markdown #, numbered headers like '1. Introduction', or Title lines)."""
        line_s = line.strip()
        if not line_s or len(line_s) > 100:
            return False
        if line_s.startswith('#'):
            return True
        if re.match(r'^(Section|Chapter|\d+(\.\d+)*)\s+', line_s, re.IGNORECASE):
            return True
        if len(line_s) < 60 and not line_s.endswith('.') and line_s.isupper():
            return True
        return False

    def _split_long_paragraph(self, paragraph: str) -> List[str]:
        """Splits an oversized paragraph along sentence boundaries (or words as fallback)."""
        if len(paragraph) <= self.chunk_size:
            return [paragraph]

        sentences = re.split(r'(?<=[.!?])\s+', paragraph)
        segments: List[str] = []
        current = ""

        for sent in sentences:
            sent_s = sent.strip()
            if not sent_s:
                continue
            if len(sent_s) > self.chunk_size:
                if current:
                    segments.append(current.strip())
                    current = ""
                words = sent_s.split()
                word_buf = ""
                for w in words:
                    if len(word_buf) + len(w) + 1 > self.chunk_size and word_buf:
                        segments.append(word_buf.strip())
                        word_buf = w
                    else:
                        word_buf = f"{word_buf} {w}".strip()
                if word_buf:
                    segments.append(word_buf.strip())
            elif len(current) + len(sent_s) + 1 > self.chunk_size and current:
                segments.append(current.strip())
                current = sent_s
            else:
                current = f"{current} {sent_s}".strip()

        if current:
            segments.append(current.strip())
        return segments

    def _word_boundary_overlap(self, text: str) -> str:
        """Returns up to chunk_overlap trailing characters aligned to a whole word boundary."""
        if len(text) <= self.chunk_overlap:
            return text
        tail = text[-self.chunk_overlap:]
        first_space = tail.find(' ')
        if 0 <= first_space < len(tail) - 1:
            return tail[first_space + 1:].strip()
        return tail.strip()

    def create_chunks(self, pages: List[ExtractedPage], document_id: str, filename: str) -> List[ChunkObject]:
        chunks: List[ChunkObject] = []
        global_chunk_count = 0
        current_heading = "General Overview"
        current_section = "Section 1"
        section_counter = 1

        def flush_chunk(text: str, page: ExtractedPage, heading: str, section: str):
            nonlocal global_chunk_count
            clean_txt = text.strip()
            if not clean_txt:
                return
            global_chunk_count += 1
            cid = f"{document_id}_p{page.page_number}_c{global_chunk_count}"
            meta = {
                "document_id": document_id,
                "filename": filename,
                "page_number": page.page_number,
                "chunk_number": global_chunk_count,
                "section": section,
                "heading": heading,
                "chunk_id": cid,
                "is_ocr": bool(page.is_ocr),
                "ocr_confidence": float(page.ocr_confidence),
                "tables_count": int(getattr(page, "tables_count", 0)),
                "images_count": int(getattr(page, "images_count", 0)),
                "keywords": ", ".join(getattr(page, "keywords", [])[:5]),
            }
            chunks.append(ChunkObject(
                chunk_id=cid,
                document_id=document_id,
                filename=filename,
                page_number=page.page_number,
                chunk_number=global_chunk_count,
                section=section,
                heading=heading,
                text=clean_txt,
                metadata=meta
            ))

        for page in pages:
            if not page.text or not page.text.strip():
                continue

            raw_paragraphs = re.split(r'\n\s*\n', page.text)
            paragraphs: List[str] = []
            for p in raw_paragraphs:
                p_s = p.strip()
                if p_s:
                    paragraphs.extend(self._split_long_paragraph(p_s))

            current_chunk_text = ""

            for para_s in paragraphs:
                first_line = para_s.split('\n')[0].strip()
                is_new_heading = self._is_heading(first_line)

                # If a new heading appears and we already buffered content, flush under OLD heading first
                if is_new_heading and current_chunk_text.strip():
                    flush_chunk(current_chunk_text, page, current_heading, current_section)
                    current_chunk_text = ""

                if is_new_heading:
                    current_heading = re.sub(r'^[#\d\.\s]+', '', first_line).strip() or first_line
                    current_section = f"Section {section_counter}: {current_heading}"
                    section_counter += 1

                if len(current_chunk_text) + len(para_s) + 2 > self.chunk_size and current_chunk_text.strip():
                    flush_chunk(current_chunk_text, page, current_heading, current_section)
                    overlap_text = self._word_boundary_overlap(current_chunk_text)
                    current_chunk_text = f"{overlap_text}\n\n{para_s}".strip() if overlap_text else para_s
                else:
                    current_chunk_text = f"{current_chunk_text}\n\n{para_s}".strip() if current_chunk_text else para_s

            if current_chunk_text.strip():
                flush_chunk(current_chunk_text, page, current_heading, current_section)

        return chunks
