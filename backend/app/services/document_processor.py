import PyPDF2
from typing import List

class DocumentProcessor:
    def __init__(self):
        pass

    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extracts text from a PDF file."""
        text = ""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                print(f"PDF has {len(reader.pages)} pages")
                for page_num in range(len(reader.pages)):
                    page = reader.pages[page_num]
                    page_text = page.extract_text() or ""
                    if page_text.strip():
                        text += page_text + "\n"
                print(f"Extracted {len(text)} characters from PDF")
            return text.strip()
        except Exception as e:
            print(f"Error extracting text from {pdf_path}: {e}")
            return "" 

    def chunk_text(self, text: str, chunk_size: int = 1000, chunk_overlap: int = 100) -> List[str]:
        """Splits text into overlapping chunks."""
        if not text or not text.strip():
            return []
            
        
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end].strip()
            if chunk:  
                chunks.append(chunk)
            start += chunk_size - chunk_overlap
            if start >= len(text):
                break
        return chunks

