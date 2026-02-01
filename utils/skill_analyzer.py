import json
import re
from typing import List, Dict, Any, Tuple
from rapidfuzz import fuzz, process

class SkillAnalyzer:
    def __init__(self, skills_db_path: str = "skills_db.json"):
        """Initialize the skill analyzer with skills database."""
        self.skills_db_path = skills_db_path
        self.skills_db = self._load_skills_db()
    
    def _load_skills_db(self) -> Dict[str, Any]:
        """Load skills database from JSON file."""
        try:
            with open(self.skills_db_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: Skills database not found at {self.skills_db_path}")
            return {"roles": {}, "common_skills": [], "ats_replacements": {}}
    
    def analyze_resume_for_role(self, resume_text: str, target_role: str) -> Dict[str, Any]:
        """Analyze resume text against a specific role requirements."""
        if target_role not in self.skills_db.get('roles', {}):
            return {
                'success': False,
                'error': f'Role "{target_role}" not found in skills database'
            }
        
        role_data = self.skills_db['roles'][target_role]
        required_skills = role_data.get('required_skills', [])
        optional_skills = role_data.get('optional_skills', [])
        ats_keywords = role_data.get('ats_keywords', [])
        
        # Extract skills from resume text
        found_skills = self._extract_skills_from_text(resume_text)
        
        # Match skills against role requirements
        matched_required = self._match_skills(found_skills, required_skills)
        matched_optional = self._match_skills(found_skills, optional_skills)
        
        # Find missing skills
        missing_required = [skill for skill in required_skills if skill not in matched_required]
        missing_optional = [skill for skill in optional_skills if skill not in matched_optional]
        
        # Calculate scores
        required_score = len(matched_required) / len(required_skills) * 100 if required_skills else 0
        optional_score = len(matched_optional) / len(optional_skills) * 100 if optional_skills else 0
        overall_score = (required_score * 0.7) + (optional_score * 0.3)
        
        # Generate ATS suggestions
        ats_suggestions = self._generate_ats_suggestions(resume_text, ats_keywords)
        
        return {
            'success': True,
            'role': target_role,
            'found_skills': found_skills,
            'matched_required': matched_required,
            'matched_optional': matched_optional,
            'missing_required': missing_required,
            'missing_optional': missing_optional,
            'required_score': round(required_score, 2),
            'optional_score': round(optional_score, 2),
            'overall_score': round(overall_score, 2),
            'ats_suggestions': ats_suggestions,
            'recommendations': self._generate_recommendations(matched_required, missing_required, missing_optional)
        }
    
    def _extract_skills_from_text(self, text: str) -> List[str]:
        """Extract potential skills from resume text."""
        skills = set()
        
        # Get all skills from database
        all_skills = []
        for role_data in self.skills_db.get('roles', {}).values():
            all_skills.extend(role_data.get('required_skills', []))
            all_skills.extend(role_data.get('optional_skills', []))
        all_skills.extend(self.skills_db.get('common_skills', []))
        
        # Remove duplicates
        all_skills = list(set(all_skills))
        
        # Use fuzzy matching to find skills in text
        for skill in all_skills:
            if self._is_skill_in_text(text, skill):
                skills.add(skill)
        
        # Extract capitalized words that might be technologies
        capitalized_words = re.findall(r'\b[A-Z][a-z]*(?:\s+[A-Z][a-z]*)*\b', text)
        for word in capitalized_words:
            if len(word) > 2 and word not in ['Resume', 'CV', 'Curriculum', 'Vitae', 'Experience', 'Education']:
                skills.add(word.strip())
        
        return list(skills)
    
    def _is_skill_in_text(self, text: str, skill: str) -> bool:
        """Check if a skill appears in the text using fuzzy matching."""
        # Direct match
        if skill.lower() in text.lower():
            return True
        
        # Fuzzy match
        words = text.split()
        for word in words:
            if fuzz.ratio(skill.lower(), word.lower()) >= 80:
                return True
        
        return False
    
    def _match_skills(self, found_skills: List[str], target_skills: List[str]) -> List[str]:
        """Match found skills against target skills using fuzzy matching."""
        matched = []
        
        for target_skill in target_skills:
            best_match = process.extractOne(target_skill, found_skills, scorer=fuzz.ratio)
            if best_match and best_match[1] >= 70:  # 70% similarity threshold
                matched.append(target_skill)
        
        return matched
    
    def _generate_ats_suggestions(self, resume_text: str, ats_keywords: List[str]) -> List[str]:
        """Generate ATS keyword suggestions based on missing keywords."""
        suggestions = []
        text_lower = resume_text.lower()
        
        for keyword in ats_keywords:
            if keyword.lower() not in text_lower:
                suggestions.append(keyword)
        
        return suggestions
    
    def _generate_recommendations(self, matched_required: List[str], missing_required: List[str], missing_optional: List[str]) -> List[str]:
        """Generate improvement recommendations."""
        recommendations = []
        
        if missing_required:
            recommendations.append(f"Add these required skills: {', '.join(missing_required[:3])}")
        
        if missing_optional:
            recommendations.append(f"Consider adding these optional skills: {', '.join(missing_optional[:3])}")
        
        if len(matched_required) > 0:
            recommendations.append(f"Great! You have {len(matched_required)} required skills")
        
        return recommendations
    
    def rank_resumes(self, resumes_data: List[Dict[str, Any]], job_keywords: List[str]) -> List[Dict[str, Any]]:
        """Rank multiple resumes based on job keywords."""
        ranked_resumes = []
        
        for idx, resume_data in enumerate(resumes_data):
            resume_text = resume_data.get('text', '')
            contact_info = resume_data.get('contact_info', {})
            
            # Calculate keyword match score
            keyword_score = self._calculate_keyword_score(resume_text, job_keywords)
            
            # Extract skills and calculate skill diversity
            skills = self._extract_skills_from_text(resume_text)
            skill_diversity_score = min(len(skills) / 20 * 100, 100)  # Max 20 skills = 100%
            
            # Calculate overall score
            overall_score = (keyword_score * 0.6) + (skill_diversity_score * 0.4)
            
            ranked_resumes.append({
                'contact_info': contact_info,
                'skills': skills,
                'keyword_score': round(keyword_score, 2),
                'skill_diversity_score': round(skill_diversity_score, 2),
                'overall_score': round(overall_score, 2),
                'matched_keywords': self._find_matched_keywords(resume_text, job_keywords),
                'source_index': idx,
                'text': resume_text
            })
        
        # Sort by overall score (descending)
        ranked_resumes.sort(key=lambda x: x['overall_score'], reverse=True)
        
        return ranked_resumes
    
    def _calculate_keyword_score(self, text: str, keywords: List[str]) -> float:
        """Calculate how well the text matches the given keywords."""
        if not keywords:
            return 0
        
        text_lower = text.lower()
        matched_count = 0
        
        for keyword in keywords:
            if keyword.lower() in text_lower:
                matched_count += 1
        
        return (matched_count / len(keywords)) * 100
    
    def _find_matched_keywords(self, text: str, keywords: List[str]) -> List[str]:
        """Find which keywords are present in the text."""
        text_lower = text.lower()
        matched = []
        
        for keyword in keywords:
            if keyword.lower() in text_lower:
                matched.append(keyword)
        
        return matched
    
    def get_available_roles(self) -> List[str]:
        """Get list of available roles from skills database."""
        return list(self.skills_db.get('roles', {}).keys())
    
    def get_role_requirements(self, role: str) -> Dict[str, Any]:
        """Get requirements for a specific role."""
        if role not in self.skills_db.get('roles', {}):
            return {}
        
        return self.skills_db['roles'][role]
