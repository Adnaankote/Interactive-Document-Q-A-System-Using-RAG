import re
from collections import Counter
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Tuple
import fitz  # PyMuPDF
import docx
from app.core.logging import logger

try:
    import pytesseract
    from PIL import Image
    import io
    HAS_OCR = True
except ImportError:
    HAS_OCR = False


class ExtractedPage:
    def __init__(
        self,
        page_number: int,
        text: str,
        is_ocr: bool = False,
        ocr_confidence: float = 1.0,
        tables_count: int = 0,
        images_count: int = 0,
        keywords: List[str] = None
    ):
        self.page_number = page_number
        self.text = text
        self.is_ocr = is_ocr
        self.ocr_confidence = ocr_confidence
        self.tables_count = tables_count
        self.images_count = images_count
        self.keywords = keywords or []


class BaseParser(ABC):
    @abstractmethod
    def parse(self, file_path: Path) -> Tuple[List[ExtractedPage], bool, float]:
        """Parses document and returns (pages, is_ocr_used, avg_ocr_confidence)."""
        pass

    @staticmethod
    def clean_text(text: str) -> str:
        """Removes standalone page numbers, consecutive duplicate lines, and normalizes whitespace."""
        if not text:
            return ""
        # Remove standalone page numbers like "Page 1 of 5" or plain numbers on their own line
        text = re.sub(r'(?i)^\s*(page\s*\d+(\s*of\s*\d+)?|\d+)\s*$', '', text, flags=re.MULTILINE)
        lines = text.splitlines()
        cleaned_lines = []
        prev_norm = None
        for line in lines:
            line_s = line.strip()
            norm = line_s.lower()
            if line_s:
                if norm == prev_norm and len(line_s) >= 20:
                    continue
                prev_norm = norm
                cleaned_lines.append(line)
            else:
                prev_norm = None
                cleaned_lines.append("")

        text = "\n".join(cleaned_lines)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n\s*\n+', '\n\n', text)
        return text.strip()

    @staticmethod
    def extract_keywords(text: str, top_n: int = 5) -> List[str]:
        """Extracts top keywords based on word frequency."""
        words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        stopwords = {
            'that', 'with', 'from', 'this', 'have', 'were', 'which', 'their',
            'your', 'about', 'will', 'been', 'they', 'when', 'where', 'what', 'also'
        }
        filtered = [w for w in words if w not in stopwords]
        counts = Counter(filtered)
        return [w for w, _ in counts.most_common(top_n)]


class PDFParser(BaseParser):
    @staticmethod
    def _extract_tables_markdown(page) -> Tuple[str, int]:
        """Extracts structured tables from a PDF page into Markdown format."""
        if not hasattr(page, 'find_tables'):
            return "", 0
        try:
            found = page.find_tables()
            table_list = getattr(found, 'tables', []) or []
            md_blocks = []
            for table in table_list:
                rows = table.extract() or []
                clean_rows = [
                    [str(cell or "").replace("\n", " ").strip() for cell in row]
                    for row in rows
                    if any(cell and str(cell).strip() for cell in row)
                ]
                if not clean_rows:
                    continue
                header = " | ".join(clean_rows[0])
                sep = " | ".join(["---"] * len(clean_rows[0]))
                body = "\n".join(" | ".join(r) for r in clean_rows[1:])
                md_blocks.append(f"{header}\n{sep}" + (f"\n{body}" if body else ""))
            return "\n\n".join(md_blocks), len(table_list)
        except Exception as e:
            logger.debug(f"Table extraction skipped on page: {e}")
            return "", 0

    def parse(self, file_path: Path) -> Tuple[List[ExtractedPage], bool, float]:
        pages: List[ExtractedPage] = []
        doc = fitz.open(str(file_path))
        ocr_confidences: List[float] = []
        ocr_used = False

        try:
            for page_idx in range(len(doc)):
                page = doc[page_idx]
                page_text = page.get_text("text") or ""
                table_md, tables_count = self._extract_tables_markdown(page)
                images = page.get_images()

                combined_native = page_text
                if table_md:
                    combined_native = f"{page_text}\n\n{table_md}".strip()

                cleaned = self.clean_text(combined_native)
                keywords = self.extract_keywords(cleaned)

                if len(cleaned.strip()) > 30:
                    pages.append(ExtractedPage(
                        page_number=page_idx + 1,
                        text=cleaned,
                        is_ocr=False,
                        ocr_confidence=1.0,
                        tables_count=tables_count,
                        images_count=len(images),
                        keywords=keywords
                    ))
                else:
                    if HAS_OCR:
                        try:
                            pix = page.get_pixmap(dpi=200)
                            img = Image.open(io.BytesIO(pix.tobytes("png")))
                            ocr_data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)

                            ocr_words = [w for w in ocr_data.get('text', []) if w.strip()]
                            ocr_text = " ".join(ocr_words)
                            cleaned_ocr = self.clean_text(ocr_text)
                            ocr_keywords = self.extract_keywords(cleaned_ocr)

                            confs = []
                            for c in ocr_data.get('conf', []):
                                try:
                                    val = float(c)
                                    if val >= 0:
                                        confs.append(val)
                                except (TypeError, ValueError):
                                    continue
                            avg_conf = round((sum(confs) / len(confs)) / 100.0, 3) if confs else 0.85

                            if len(cleaned_ocr.strip()) > 10:
                                ocr_used = True
                                ocr_confidences.append(avg_conf)
                                pages.append(ExtractedPage(
                                    page_number=page_idx + 1,
                                    text=cleaned_ocr,
                                    is_ocr=True,
                                    ocr_confidence=avg_conf,
                                    tables_count=tables_count,
                                    images_count=len(images),
                                    keywords=ocr_keywords
                                ))
                                continue
                        except Exception as e:
                            logger.warning(f"OCR failed for PDF page {page_idx + 1}: {e}")

                    pages.append(ExtractedPage(
                        page_number=page_idx + 1,
                        text=cleaned,
                        is_ocr=False,
                        tables_count=tables_count,
                        images_count=len(images),
                        keywords=keywords
                    ))
        finally:
            doc.close()

        avg_ocr_conf = round(sum(ocr_confidences) / len(ocr_confidences), 3) if ocr_confidences else 1.0
        return pages, ocr_used, avg_ocr_conf


class DocxParser(BaseParser):
    def parse(self, file_path: Path) -> Tuple[List[ExtractedPage], bool, float]:
        doc = docx.Document(str(file_path))
        full_text = []
        tables_count = len(doc.tables)

        for p in doc.paragraphs:
            if p.text and p.text.strip():
                style_name = (p.style.name or "").lower() if p.style else ""
                if "heading" in style_name:
                    full_text.append(f"# {p.text.strip()}")
                else:
                    full_text.append(p.text.strip())

        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                if row_text:
                    full_text.append(row_text)

        combined = "\n\n".join(full_text)
        cleaned = self.clean_text(combined)
        keywords = self.extract_keywords(cleaned)
        return [ExtractedPage(page_number=1, text=cleaned, is_ocr=False, tables_count=tables_count, keywords=keywords)], False, 1.0


class ImageParser(BaseParser):
    """OCR Image Parser supporting PNG, JPG, JPEG, BMP, WEBP, and TIFF."""
    def parse(self, file_path: Path) -> Tuple[List[ExtractedPage], bool, float]:
        if not HAS_OCR:
            raise ValueError("PyTesseract & PIL packages are required for Image OCR processing.")
        try:
            img = Image.open(str(file_path))
            ocr_data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            ocr_text = " ".join([word for word in ocr_data.get('text', []) if word.strip()])
            cleaned = self.clean_text(ocr_text)

            confs = []
            for c in ocr_data.get('conf', []):
                try:
                    val = float(c)
                    if val >= 0:
                        confs.append(val)
                except (TypeError, ValueError):
                    continue
            avg_conf = round((sum(confs) / len(confs)) / 100.0, 3) if confs else 0.85
            keywords = self.extract_keywords(cleaned)

            return [ExtractedPage(page_number=1, text=cleaned, is_ocr=True, ocr_confidence=avg_conf, images_count=1, keywords=keywords)], True, avg_conf
        except Exception as e:
            logger.error(f"Image OCR failed for {file_path}: {e}")
            raise ValueError(f"OCR engine failed to extract text from image: {e}")


class TxtParser(BaseParser):
    def parse(self, file_path: Path) -> Tuple[List[ExtractedPage], bool, float]:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        cleaned = self.clean_text(content)
        keywords = self.extract_keywords(cleaned)
        return [ExtractedPage(page_number=1, text=cleaned, is_ocr=False, keywords=keywords)], False, 1.0


class DocumentParserFactory:
    @staticmethod
    def get_parser(file_extension: str) -> BaseParser:
        ext = file_extension.lower().lstrip('.')
        if ext == 'pdf':
            return PDFParser()
        elif ext in ['docx', 'doc']:
            return DocxParser()
        elif ext in ['png', 'jpg', 'jpeg', 'bmp', 'webp', 'tiff']:
            return ImageParser()
        elif ext == 'txt':
            return TxtParser()
        else:
            raise ValueError(f"Unsupported document format: .{ext}")
