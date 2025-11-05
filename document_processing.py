import pytesseract
from PIL import Image
from PyPDF2 import PdfReader
from docx import Document as DocxDocument
import os

def extract_text_from_file(file_path: str, file_type: str) -> str:
    """Extract text from various file formats"""
    try:
        if file_type == "pdf":
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        
        elif file_type == "docx":
            doc = DocxDocument(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text
        
        elif file_type in ["jpg", "jpeg", "png"]:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text
        
        else:
            return "Unsupported file type"
    
    except Exception as e:
        return f"Error extracting text: {str(e)}"