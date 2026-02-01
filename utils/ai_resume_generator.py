import json
import re
from typing import Dict, Any, List
from jinja2 import Template

class AIResumeGenerator:
    def __init__(self, skills_db_path: str = "skills_db.json"):
        """Initialize the AI resume generator."""
        self.skills_db_path = skills_db_path
        self.skills_db = self._load_skills_db()
        # Template map for selection
        self.template_map = {
            'default': 'templates/resume_template.html',
            'modern': 'templates/resume_template_modern.html',
            'classic': 'templates/resume_template_classic.html',
            'elegant': 'templates/resume_template_elegant.html',
            'minimal': 'templates/resume_template_minimal.html'
        }
    
    def _load_skills_db(self) -> Dict[str, Any]:
        """Load skills database from JSON file."""
        try:
            with open(self.skills_db_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: Skills database not found at {self.skills_db_path}")
            return {"roles": {}, "common_skills": [], "ats_replacements": {}}
    
    def generate_resume_html(self, user_data: Dict[str, Any], template_path: str = None) -> str:
        """Generate HTML resume from user data."""
        # Allow selection by template key if no explicit path
        if not template_path:
            template_key = (user_data.get('template') or 'default').lower()
            template_path = self.template_map.get(template_key, self.template_map['default'])
        
        if template_path:
            try:
                with open(template_path, 'r', encoding='utf-8') as f:
                    template_content = f.read()
            except FileNotFoundError:
                template_content = self._get_default_template()
        else:
            template_content = self._get_default_template()
        
        template = Template(template_content)
        
        # Process user data
        processed_data = self._process_user_data(user_data)
        
        return template.render(**processed_data)
    
    def _process_user_data(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process and enhance user data for resume generation."""
        processed = user_data.copy()
        
        # Ensure required fields exist
        processed.setdefault('name', 'Your Name')
        processed.setdefault('email', 'your.email@example.com')
        processed.setdefault('phone', 'Your Phone Number')
        processed.setdefault('location', 'Your Location')
        processed.setdefault('skills', [])
        processed.setdefault('experience', [])
        processed.setdefault('education', [])
        processed.setdefault('summary', '')
        processed.setdefault('projects', [])
        processed.setdefault('links', {})
        processed.setdefault('footer_notes', '')
        
        # Process skills
        if isinstance(processed['skills'], str):
            processed['skills'] = [skill.strip() for skill in processed['skills'].split(',') if skill.strip()]
        
        # Process experience
        if isinstance(processed['experience'], str):
            processed['experience'] = self._parse_experience_text(processed['experience'])
        
        # Process education
        if isinstance(processed['education'], str):
            processed['education'] = self._parse_education_text(processed['education'])
        
        # Process projects
        if isinstance(processed['projects'], str):
            processed['projects'] = self._parse_projects_text(processed['projects'])
        
        # Process links (flatten typical fields)
        links = processed.get('links') or {}
        for key in ['github', 'linkedin', 'portfolio', 'website']:
            if not links.get(key) and user_data.get(key):
                links[key] = user_data.get(key)
        processed['links'] = links
        
        # Enhance skills and suggest projects based on role
        if processed.get('target_role'):
            processed['skills'] = self._enhance_skills_for_role(processed['skills'], processed['target_role'])
            if not processed['projects']:
                processed['projects'] = self._suggest_projects_for_role(processed['target_role'])
            # Footer suggestion note
            suggested = []
            if any('(suggested)' in s for s in processed['skills']):
                suggested.append('skills')
            if processed.get('projects'):
                suggested.append('projects')
            if suggested:
                processed['footer_notes'] = (
                    'Note: We suggested some ' + ', '.join(suggested) +
                    ' based on your target role. Please review and learn these areas.'
                )
        
        # Generate professional summary if not provided
        if not processed['summary']:
            processed['summary'] = self._generate_summary(processed)
        
        return processed
    
    def _parse_projects_text(self, projects_text: str) -> List[Dict[str, str]]:
        """Parse projects text into structured format."""
        projects: List[Dict[str, str]] = []
        entries = re.split(r'\n\s*\n|\n-{3,}\n', projects_text)
        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue
            lines = entry.split('\n')
            title = lines[0].strip() if lines else 'Project Title'
            description = '\n'.join(lines[1:]).strip() if len(lines) > 1 else ''
            link_match = re.search(r'(https?://\S+)', entry)
            link = link_match.group(1) if link_match else ''
            projects.append({
                'title': title,
                'description': description,
                'link': link
            })
        return projects
    
    def _parse_experience_text(self, experience_text: str) -> List[Dict[str, str]]:
        """Parse experience text into structured format."""
        experiences = []
        
        # Split by common separators
        entries = re.split(r'\n\s*\n|\n(?=[A-Z][a-z]+.*\d{4})', experience_text)
        
        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue
            
            lines = entry.split('\n')
            if len(lines) >= 2:
                # First line usually contains title and company
                title_company = lines[0]
                description = '\n'.join(lines[1:])
                
                # Try to extract title and company
                title, company = self._extract_title_company(title_company)
                
                experiences.append({
                    'title': title,
                    'company': company,
                    'description': description,
                    'duration': self._extract_duration(entry)
                })
        
        return experiences
    
    def _parse_education_text(self, education_text: str) -> List[Dict[str, str]]:
        """Parse education text into structured format."""
        education = []
        
        entries = re.split(r'\n\s*\n|\n(?=[A-Z][a-z]+.*\d{4})', education_text)
        
        for entry in entries:
            entry = entry.strip()
            if not entry:
                continue
            
            lines = entry.split('\n')
            if len(lines) >= 1:
                degree_school = lines[0]
                details = '\n'.join(lines[1:]) if len(lines) > 1 else ''
                
                degree, school = self._extract_degree_school(degree_school)
                
                education.append({
                    'degree': degree,
                    'school': school,
                    'details': details,
                    'year': self._extract_year(entry)
                })
        
        return education
    
    def _extract_title_company(self, title_company: str) -> tuple:
        """Extract job title and company from a string."""
        # Common patterns
        patterns = [
            r'(.+?)\s+at\s+(.+)',
            r'(.+?)\s+-\s+(.+)',
            r'(.+?)\s+\|\s+(.+)',
            r'(.+?)\s+@\s+(.+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, title_company, re.IGNORECASE)
            if match:
                return match.group(1).strip(), match.group(2).strip()
        
        # If no pattern matches, assume first part is title
        return title_company.strip(), 'Company Name'
    
    def _extract_degree_school(self, degree_school: str) -> tuple:
        """Extract degree and school from a string."""
        patterns = [
            r'(.+?)\s+at\s+(.+)',
            r'(.+?)\s+-\s+(.+)',
            r'(.+?)\s+\|\s+(.+)',
            r'(.+?)\s+from\s+(.+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, degree_school, re.IGNORECASE)
            if match:
                return match.group(1).strip(), match.group(2).strip()
        
        return degree_school.strip(), 'University Name'
    
    def _extract_duration(self, text: str) -> str:
        """Extract duration/date information from text."""
        # Look for date patterns
        date_patterns = [
            r'\d{4}\s*-\s*\d{4}',
            r'\d{4}\s*-\s*present',
            r'\d{4}\s*-\s*now',
            r'\d{1,2}/\d{4}\s*-\s*\d{1,2}/\d{4}',
            r'\d{1,2}/\d{4}\s*-\s*present'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group()
        
        return 'Duration not specified'
    
    def _extract_year(self, text: str) -> str:
        """Extract year from text."""
        year_match = re.search(r'\d{4}', text)
        return year_match.group() if year_match else 'Year not specified'
    
    def _enhance_skills_for_role(self, current_skills: List[str], target_role: str) -> List[str]:
        """Enhance skills list based on target role."""
        if target_role not in self.skills_db.get('roles', {}):
            return current_skills
        
        role_data = self.skills_db['roles'][target_role]
        required_skills = role_data.get('required_skills', [])
        optional_skills = role_data.get('optional_skills', [])
        
        # Add missing required skills as suggestions
        enhanced_skills = current_skills.copy()
        
        for skill in required_skills:
            if skill not in enhanced_skills:
                enhanced_skills.append(f"{skill} (suggested)")
        
        return enhanced_skills
    
    def _generate_summary(self, user_data: Dict[str, Any]) -> str:
        """Generate a professional summary based on user data."""
        name = user_data.get('name', 'Professional')
        skills = user_data.get('skills', [])
        target_role = user_data.get('target_role', 'professional')
        
        if skills:
            skill_list = ', '.join(skills[:5])  # Use first 5 skills
            summary = f"Experienced {target_role} with expertise in {skill_list}. "
        else:
            summary = f"Experienced {target_role} with strong analytical and problem-solving skills. "
        
        summary += "Passionate about delivering high-quality solutions and driving innovation. "
        summary += "Seeking opportunities to contribute to dynamic teams and make a meaningful impact."
        
        return summary
    
    def _get_default_template(self) -> str:
        """Get the default HTML resume template."""
        return """
<!DOCTYPE html>
<html lang=\"en\">
<head>
    <meta charset=\"UTF-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
    <title>{{ name }} - Resume</title>
    <style>
        @page { size: A4; margin: 12mm; }
        html, body { height: 100%; }
        body {
            font-family: 'Arial', sans-serif;
            line-height: 1.6;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .resume-container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            padding: 40px;
            box-shadow: 0 0 20px rgba(0,0,0,0.1);
            border-radius: 8px;
        }
        .header {
            text-align: center;
            border-bottom: 2px solid #333;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }
        .name {
            font-size: 2.0em;
            font-weight: bold;
            color: #333;
            margin-bottom: 10px;
        }
        .contact-info {
            font-size: 1.0em;
            color: #444;
        }
        .links { margin-top: 6px; font-size: 0.95em; }
        .links a { color: #0b5ed7; text-decoration: none; margin: 0 6px; }
        .links a:hover { text-decoration: underline; }
        .section {
            margin-bottom: 22px;
        }
        .section-title {
            font-size: 1.2em;
            font-weight: bold;
            color: #333;
            border-bottom: 1px solid #ddd;
            padding-bottom: 5px;
            margin-bottom: 12px;
        }
        .summary {
            font-style: italic;
            color: #555;
            text-align: justify;
        }
        .skills-list {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }
        .skill-tag {
            background-color: #e9ecef;
            padding: 4px 10px;
            border-radius: 15px;
            font-size: 0.9em;
            color: #333;
        }
        .experience-item, .education-item, .project-item {
            margin-bottom: 16px;
            padding-bottom: 12px;
            border-bottom: 1px solid #eee;
        }
        .experience-item:last-child, .education-item:last-child, .project-item:last-child {
            border-bottom: none;
        }
        .item-title {
            font-weight: bold;
            color: #333;
            font-size: 1.05em;
        }
        .item-company, .item-school {
            color: #666;
            font-size: 1em;
        }
        .item-duration, .item-year {
            color: #888;
            font-size: 0.9em;
            font-style: italic;
        }
        .item-description {
            margin-top: 8px;
            color: #555;
        }
        .footer-notes { margin-top: 12px; font-size: 0.85em; color: #666; border-top: 1px dashed #ccc; padding-top: 8px; }
        @media print {
            body { background-color: white; }
            .resume-container { box-shadow: none; }
        }
    </style>
</head>
<body>
    <div class=\"resume-container\">
        <div class=\"header\">
            <div class=\"name\">{{ name }}</div>
            <div class=\"contact-info\">
                {{ email }} | {{ phone }} | {{ location }}
            </div>
            {% if links %}
            <div class=\"links\">
                {% if links.github %}<a href=\"{{ links.github }}\">GitHub</a>{% endif %}
                {% if links.linkedin %}<a href=\"{{ links.linkedin }}\">LinkedIn</a>{% endif %}
                {% if links.portfolio %}<a href=\"{{ links.portfolio }}\">Portfolio</a>{% endif %}
                {% if links.website %}<a href=\"{{ links.website }}\">Website</a>{% endif %}
            </div>
            {% endif %}
        </div>
        
        {% if summary %}
        <div class=\"section\">
            <div class=\"section-title\">Professional Summary</div>
            <div class=\"summary\">{{ summary }}</div>
        </div>
        {% endif %}
        
        {% if skills %}
        <div class=\"section\">
            <div class=\"section-title\">Skills</div>
            <div class=\"skills-list\">
                {% for skill in skills %}
                <span class=\"skill-tag\">{{ skill }}</span>
                {% endfor %}
            </div>
        </div>
        {% endif %}
        
        {% if projects %}
        <div class=\"section\">
            <div class=\"section-title\">Projects</div>
            {% for p in projects %}
            <div class=\"project-item\">
                <div class=\"item-title\">{{ p.title }}</div>
                {% if p.link %}<div class=\"item-year\"><a href=\"{{ p.link }}\">{{ p.link }}</a></div>{% endif %}
                {% if p.description %}<div class=\"item-description\">{{ p.description }}</div>{% endif %}
            </div>
            {% endfor %}
        </div>
        {% endif %}
        
        {% if experience %}
        <div class=\"section\">
            <div class=\"section-title\">Professional Experience</div>
            {% for exp in experience %}
            <div class=\"experience-item\">
                <div class=\"item-title\">{{ exp.title }}</div>
                <div class=\"item-company\">{{ exp.company }}</div>
                <div class=\"item-duration\">{{ exp.duration }}</div>
                {% if exp.description %}
                <div class=\"item-description\">{{ exp.description }}</div>
                {% endif %}
            </div>
            {% endfor %}
        </div>
        {% endif %}
        
        {% if education %}
        <div class=\"section\">
            <div class=\"section-title\">Education</div>
            {% for edu in education %}
            <div class=\"education-item\">
                <div class=\"item-title\">{{ edu.degree }}</div>
                <div class=\"item-school\">{{ edu.school }}</div>
                <div class=\"item-year\">{{ edu.year }}</div>
                {% if edu.details %}
                <div class=\"item-description\">{{ edu.details }}</div>
                {% endif %}
            </div>
            {% endfor %}
        </div>
        {% endif %}

        {% if footer_notes %}
        <div class=\"footer-notes\">{{ footer_notes }}</div>
        {% endif %}
    </div>
</body>
</html>
        """
    
    def generate_resume_data(self, user_input: Dict[str, Any]) -> Dict[str, Any]:
        """Generate structured resume data from user input."""
        return {
            'name': user_input.get('name', ''),
            'email': user_input.get('email', ''),
            'phone': user_input.get('phone', ''),
            'location': user_input.get('location', ''),
            'summary': user_input.get('summary', ''),
            'skills': user_input.get('skills', []),
            'experience': user_input.get('experience', []),
            'education': user_input.get('education', []),
            'projects': user_input.get('projects', []),
            'links': user_input.get('links', {}),
            'target_role': user_input.get('target_role', ''),
            'template': user_input.get('template', 'default')
        }
