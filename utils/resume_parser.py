import os
import json
import re
from typing import List, Dict, Any, Optional
from pdfminer.high_level import extract_text
from pdfminer.layout import LAParams
from docx import Document
import spacy
from rapidfuzz import fuzz, process

# Try importing PyMuPDF (fitz) for better PDF extraction
try:
    import fitz  # PyMuPDF
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

# Try importing OCR libraries
try:
    import pytesseract
    from PIL import Image
    HAS_OCR = True
except ImportError:
    HAS_OCR = False

class ResumeParser:
    def __init__(self, skills_db_path: str = "skills_db.json"):
        """Initialize the resume parser with skills database."""
        self.skills_db_path = skills_db_path
        self.skills_db = self._load_skills_db()
        
        # Load spaCy model
        try:
            self.nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("Warning: spaCy model 'en_core_web_sm' not found. Please install it with: python -m spacy download en_core_web_sm")
            self.nlp = None
    
    def _load_skills_db(self) -> Dict[str, Any]:
        """Load skills database from JSON file."""
        try:
            with open(self.skills_db_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: Skills database not found at {self.skills_db_path}")
            return {"roles": {}, "common_skills": [], "ats_replacements": {}}
    
    def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file using multiple methods."""
        text = ""
        
        # Method 1: Try PyMuPDF first (better for complex layouts)
        if HAS_PYMUPDF:
            try:
                doc = fitz.open(file_path)
                text_parts = []
                for page_num in range(len(doc)):
                    page = doc[page_num]
                    # Extract text with layout preservation
                    text_parts.append(page.get_text("text"))
                doc.close()
                text = "\n".join(text_parts)
                if text.strip():
                    return self._clean_text(text)
            except Exception as e:
                print(f"PyMuPDF extraction failed: {e}")
        
        # Method 2: Fallback to pdfminer.six
        try:
            text = extract_text(file_path, laparams=LAParams(
                line_margin=0.5,
                word_margin=0.1,
                char_margin=2.0,
                boxes_flow=0.5
            ))
            if text.strip():
                return self._clean_text(text)
        except Exception as e:
            print(f"pdfminer extraction failed: {e}")
        
        # Method 3: OCR fallback if PDF contains only images
        if HAS_OCR and not text.strip():
            try:
                if HAS_PYMUPDF:
                    doc = fitz.open(file_path)
                    text_parts = []
                    for page_num in range(len(doc)):
                        page = doc[page_num]
                        # Convert page to image
                        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                        img_data = pix.tobytes("png")
                        # Use OCR
                        from io import BytesIO
                        img = Image.open(BytesIO(img_data))
                        ocr_text = pytesseract.image_to_string(img)
                        text_parts.append(ocr_text)
                    doc.close()
                    text = "\n".join(text_parts)
                    if text.strip():
                        return self._clean_text(text)
            except Exception as e:
                print(f"OCR extraction failed: {e}")
        
        return self._clean_text(text) if text else ""
    
    def extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file."""
        try:
            doc = Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return self._clean_text(text)
        except Exception as e:
            print(f"Error extracting text from DOCX: {e}")
            return ""
    
    def extract_text_from_file(self, file_path: str) -> str:
        """Extract text from file based on extension."""
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == '.pdf':
            return self.extract_text_from_pdf(file_path)
        elif file_ext in ['.docx', '.doc']:
            return self.extract_text_from_docx(file_path)
        else:
            print(f"Unsupported file format: {file_ext}")
            return ""
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text."""
        # Remove extra whitespace and normalize
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\n+', '\n', text)
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\.\,\;\:\!\?\-\(\)]', '', text)
        
        return text.strip()
    
    def extract_contact_info(self, text: str) -> Dict[str, str]:
        """Extract contact information from resume text."""
        contact_info = {
            'email': '',
            'phone': '',
            'name': '',
            'location': ''
        }
        
        # Extract email
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, text)
        if email_match:
            contact_info['email'] = email_match.group()
        
        # Extract phone number
        phone_pattern = r'(\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})'
        phone_match = re.search(phone_pattern, text)
        if phone_match:
            contact_info['phone'] = phone_match.group()
        
        # Extract name (first line that looks like a name)
        lines = text.split('\n')
        for line in lines[:5]:  # Check first 5 lines
            line = line.strip()
            if len(line.split()) >= 2 and len(line.split()) <= 4:
                # Check if it doesn't contain common resume keywords
                if not any(keyword in line.lower() for keyword in ['resume', 'cv', 'curriculum', 'vitae', 'experience', 'education']):
                    contact_info['name'] = line
                    break
        
        return contact_info
    
    def extract_skills(self, text: str, target_role: str = None) -> Dict[str, Any]:
        """Extract skills from resume text."""
        if not self.nlp:
            return self._fallback_skill_extraction(text, target_role)
        
        # Process text with spaCy
        doc = self.nlp(text)
        
        # Extract potential skills using various methods
        skills = set()
        
        # Method 1: Named Entity Recognition for ORG entities (companies, technologies)
        for ent in doc.ents:
            if ent.label_ in ['ORG', 'PRODUCT'] and len(ent.text) > 2:
                skills.add(ent.text.strip())
        
        # Method 2: Extract capitalized words (common for technologies)
        capitalized_words = re.findall(r'\b[A-Z][a-z]*(?:\s+[A-Z][a-z]*)*\b', text)
        for word in capitalized_words:
            if len(word) > 2 and word not in ['Resume', 'CV', 'Curriculum', 'Vitae']:
                skills.add(word.strip())
        
        # Method 3: Look for common skill patterns
        skill_patterns = [
            r'\b(?:Python|JavaScript|Java|C\+\+|C#|PHP|Ruby|Go|Swift|Kotlin)\b',
            r'\b(?:React|Angular|Vue|Node\.js|Express|Django|Flask|Spring|Laravel)\b',
            r'\b(?:SQL|MySQL|PostgreSQL|MongoDB|Redis|Elasticsearch)\b',
            r'\b(?:AWS|Azure|GCP|Docker|Kubernetes|Jenkins|Git)\b',
            r'\b(?:Machine Learning|AI|Data Science|Analytics|Statistics)\b'
        ]
        
        for pattern in skill_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            skills.update(matches)
        
        # Convert to list and clean
        skills_list = list(skills)
        skills_list = [skill.strip() for skill in skills_list if len(skill.strip()) > 1]
        
        # Analyze against target role if provided
        analysis_result = self._analyze_skills_for_role(skills_list, target_role)
        
        return analysis_result
    
    def _fallback_skill_extraction(self, text: str, target_role: str = None) -> Dict[str, Any]:
        """Fallback skill extraction without spaCy."""
        skills = set()
        
        # Extract capitalized words
        capitalized_words = re.findall(r'\b[A-Z][a-z]*(?:\s+[A-Z][a-z]*)*\b', text)
        for word in capitalized_words:
            if len(word) > 2 and word not in ['Resume', 'CV', 'Curriculum', 'Vitae']:
                skills.add(word.strip())
        
        # Look for common technologies
        tech_keywords = [
            'Python', 'JavaScript', 'Java', 'C++', 'C#', 'PHP', 'Ruby', 'Go',
            'React', 'Angular', 'Vue', 'Node.js', 'Express', 'Django', 'Flask',
            'SQL', 'MySQL', 'PostgreSQL', 'MongoDB', 'AWS', 'Docker', 'Git'
        ]
        
        for tech in tech_keywords:
            if tech.lower() in text.lower():
                skills.add(tech)
        
        skills_list = list(skills)
        analysis_result = self._analyze_skills_for_role(skills_list, target_role)
        
        return analysis_result
    
    def _analyze_skills_for_role(self, found_skills: List[str], target_role: str = None) -> Dict[str, Any]:
        """Analyze found skills against target role requirements."""
        if not target_role or target_role not in self.skills_db.get('roles', {}):
            return {
                'found_skills': found_skills,
                'missing_required': [],
                'missing_optional': [],
                'ats_suggestions': [],
                'match_score': 0
            }
        
        role_data = self.skills_db['roles'][target_role]
        required_skills = role_data.get('required_skills', [])
        optional_skills = role_data.get('optional_skills', [])
        ats_keywords = role_data.get('ats_keywords', [])
        
        # Use fuzzy matching to find skills
        found_matched = []
        missing_required = []
        missing_optional = []
        
        # Check required skills
        for req_skill in required_skills:
            best_match = process.extractOne(req_skill, found_skills, scorer=fuzz.ratio)
            if best_match and best_match[1] >= 70:  # 70% similarity threshold
                found_matched.append(best_match[0])
            else:
                missing_required.append(req_skill)
        
        # Check optional skills
        for opt_skill in optional_skills:
            best_match = process.extractOne(opt_skill, found_skills, scorer=fuzz.ratio)
            if best_match and best_match[1] >= 70:
                found_matched.append(best_match[0])
            else:
                missing_optional.append(opt_skill)
        
        # Calculate match score
        total_skills = len(required_skills) + len(optional_skills)
        matched_skills = len(found_matched)
        match_score = (matched_skills / total_skills * 100) if total_skills > 0 else 0
        
        return {
            'found_skills': found_skills,
            'matched_skills': found_matched,
            'missing_required': missing_required,
            'missing_optional': missing_optional,
            'ats_suggestions': ats_keywords,
            'match_score': round(match_score, 2)
        }
    
    def parse_resume(self, file_path: str, target_role: str = None) -> Dict[str, Any]:
        """Main method to parse resume and extract all information."""
        text = self.extract_text_from_file(file_path)
        
        if not text:
            return {
                'success': False,
                'error': 'Could not extract text from file'
            }
        
        contact_info = self.extract_contact_info(text)
        skills_analysis = self.extract_skills(text, target_role)
        
        return {
            'success': True,
            'text': text,
            'contact_info': contact_info,
            'skills_analysis': skills_analysis,
            'word_count': len(text.split())
        }
