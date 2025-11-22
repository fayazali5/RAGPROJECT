"""
PDF processing module for extracting and chunking text from PDF files.
"""
import os
from typing import List, Dict
from pathlib import Path
import pypdf
from langchain_text_splitters import RecursiveCharacterTextSplitter
from dotenv import load_dotenv

load_dotenv()


class PDFProcessor:
    """Processes PDF files and chunks text for embedding."""
    
    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None
    ):
        self.chunk_size = chunk_size or int(os.getenv("CHUNK_SIZE", 512))
        self.chunk_overlap = chunk_overlap or int(os.getenv("CHUNK_OVERLAP", 50))
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract all text from a PDF file."""
        text = ""
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                for page_num, page in enumerate(pdf_reader.pages):
                    page_text = page.extract_text()
                    if page_text:
                        text += f"\n--- Page {page_num + 1} ---\n{page_text}"
        except Exception as e:
            raise Exception(f"Error reading PDF {pdf_path}: {str(e)}")
        
        return text
    
    def chunk_text(self, text: str, metadata: Dict = None) -> List[Dict]:
        """Split text into chunks with metadata."""
        chunks = self.text_splitter.split_text(text)
        
        chunked_documents = []
        for idx, chunk in enumerate(chunks):
            doc_metadata = metadata.copy() if metadata else {}
            doc_metadata["chunk_id"] = idx
            doc_metadata["chunk_size"] = len(chunk)
            
            chunked_documents.append({
                "text": chunk,
                "metadata": doc_metadata
            })
        
        return chunked_documents
    
    def process_pdf(self, pdf_path: str) -> List[Dict]:
        """Process a single PDF file into chunks."""
        pdf_path = Path(pdf_path)
        
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        # Extract text
        text = self.extract_text_from_pdf(str(pdf_path))
        
        # Metadata
        metadata = {
            "source": pdf_path.name,
            "file_path": str(pdf_path.absolute()),
            "file_size": pdf_path.stat().st_size
        }
        
        # Chunk text
        chunks = self.chunk_text(text, metadata)
        
        return chunks
    
    def process_directory(self, directory_path: str) -> List[Dict]:
        """Process all PDF files in a directory."""
        directory = Path(directory_path)
        
        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")
        
        all_chunks = []
        pdf_files = list(directory.glob("*.pdf"))
        
        if not pdf_files:
            raise ValueError(f"No PDF files found in {directory}")
        
        for pdf_file in pdf_files:
            print(f"Processing: {pdf_file.name}")
            chunks = self.process_pdf(str(pdf_file))
            all_chunks.extend(chunks)
        
        return all_chunks


if __name__ == "__main__":
    # Test the processor
    processor = PDFProcessor()
    print(f"Chunk size: {processor.chunk_size}")
    print(f"Chunk overlap: {processor.chunk_overlap}")
