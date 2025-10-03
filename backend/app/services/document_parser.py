import os
from typing import Optional
import PyPDF2
from docx import Document as DocxDocument
import aiofiles

class DocumentParser:
    
    @staticmethod
    async def extract_text_from_file(file_path: str) -> Optional[str]:
        """从文件中提取文本内容"""
        try:
            file_extension = os.path.splitext(file_path)[1].lower()
            
            if file_extension == '.pdf':
                return await DocumentParser._extract_from_pdf(file_path)
            elif file_extension in ['.docx', '.doc']:
                return await DocumentParser._extract_from_docx(file_path)
            elif file_extension == '.txt':
                return await DocumentParser._extract_from_txt(file_path)
            else:
                raise ValueError(f"Unsupported file format: {file_extension}")
                
        except Exception as e:
            print(f"Error extracting text from {file_path}: {str(e)}")
            return None
    
    @staticmethod
    async def _extract_from_pdf(file_path: str) -> str:
        """从PDF文件中提取文本"""
        text = ""
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
        return text.strip()
    
    @staticmethod
    async def _extract_from_docx(file_path: str) -> str:
        """从DOCX文件中提取文本"""
        doc = DocxDocument(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text.strip()
    
    @staticmethod
    async def _extract_from_txt(file_path: str) -> str:
        """从TXT文件中提取文本"""
        async with aiofiles.open(file_path, mode='r', encoding='utf-8') as file:
            content = await file.read()
        return content.strip()

