# 🤖 AI Resume Assistant

A modern, full-stack web application built with Flask and vanilla JavaScript that provides AI-powered resume analysis, optimization, and generation for both job seekers and recruiters.

![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-2.0+-green.svg)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6+-yellow.svg)
![License](https://img.shields.io/badge/License-MIT-red.svg)

## ✨ Features

### 👤 For Job Seekers
- **📄 Resume Analysis**: Upload PDF/DOCX resumes and get instant AI-powered analysis
- **🎯 Skill Extraction**: Automatically extract and identify skills from resume text
- **🔍 Role Matching**: Compare your skills against specific job roles with scoring
- **❌ Missing Skills Detection**: Discover required and optional skills you're missing
- **🤖 ATS Optimization**: Get suggestions for ATS-friendly keywords
- **📝 Resume Generation**: Create professional resumes with multiple templates
- **📥 PDF Export**: Download generated resumes as high-quality PDF files

### 🏢 For Recruiters
- **📤 Bulk Resume Upload**: Upload and process multiple resumes simultaneously
- **📊 Resume Ranking**: Rank resumes against job requirements with AI scoring
- **🔎 Keyword Matching**: Find resumes that match specific job keywords
- **📈 Export Results**: Download comprehensive ranking results as CSV files
- **⚖️ Candidate Comparison**: Compare multiple candidates side-by-side with detailed metrics

### 🌟 General Features
- **🌙 Light/Dark Theme**: Toggle between light and dark themes
- **📱 Responsive Design**: Works seamlessly on desktop, tablet, and mobile devices
- **💾 Secure Authentication**: User authentication with role-based access
- **⚡ Real-time Analysis**: Instant feedback and suggestions
- **🎨 Modern UI**: Clean, intuitive interface with smooth animations

## 🛠️ Technology Stack

- **Backend**: Python Flask, SQLite
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **AI/NLP**: spaCy (en_core_web_sm)
- **File Processing**: pdfminer.six, python-docx
- **Text Matching**: rapidfuzz
- **PDF Generation**: html2pdf.js
- **Templating**: Jinja2

## 🚀 Quick Start

### Prerequisites
- Python 3.7 or higher
- pip (Python package installer)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/ai-resume-assistant.git
   cd ai-resume-assistant
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install spaCy language model**
   ```bash
   python -m spacy download en_core_web_sm
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Open your browser**
   - Navigate to `http://localhost:5000`
   - Create an account and start analyzing resumes!

## 📁 Project Structure

```
rs1/
├── 📄 app.py                      # Main Flask application
├── 📄 requirements.txt             # Python dependencies
├── 📄 skills_db.json              # Skills database and job roles
├── 📄 .gitignore                   # Git ignore file
├── 📁 data/                        # Database files
├── 📁 templates/                   # HTML templates
│   ├── base.html                  # Base template
│   ├── index.html                 # Home page
│   ├── login.html                 # Authentication
│   ├── user_dashboard.html        # Job seeker dashboard
│   └── company_dashboard.html     # Recruiter dashboard
├── 📁 static/                      # Static assets
│   ├── css/style.css              # Main stylesheet
│   ├── js/main.js                 # JavaScript functionality
│   └── libs/html2pdf.bundle.min.js
└── 📁 utils/                       # Python utilities
    ├── resume_parser.py           # Resume text extraction
    ├── skill_analyzer.py          # Skill analysis
    └── ai_resume_generator.py     # Resume generation
```

## 🎯 Usage Guide

### For Job Seekers

1. **🔐 Register/Login**: Create an account as a job seeker
2. **📤 Upload Resume**: Upload your PDF or DOCX resume file
3. **🎯 Select Target Role**: Choose from available job roles
4. **🔍 Analyze**: Get detailed analysis with scoring
5. **📊 Review Results**: See skill matches, gaps, and ATS suggestions
6. **📝 Generate Resume**: Create optimized resumes with AI assistance
7. **📥 Download**: Export as professional PDF

### For Recruiters

1. **🔐 Register/Login**: Create an account as a recruiter
2. **📤 Upload Resumes**: Bulk upload candidate resumes
3. **⚙️ Define Requirements**: Set job keywords and requirements
4. **📊 Rank Candidates**: Get AI-powered candidate ranking
5. **📈 Review Results**: Analyze detailed scoring metrics
6. **📥 Export**: Download results as CSV for further analysis

## 🔧 Configuration

### Supported File Types
- PDF files (.pdf)
- Microsoft Word documents (.docx, .doc)
- Maximum file size: 16MB per file

### Available Job Roles
- 💻 Software Engineer
- 📊 Data Scientist
- 📋 Product Manager
- 📢 Marketing Manager
- 💼 Sales Manager
- ⚡ EC Engineer (Electronics & Communication)

## 🐛 Troubleshooting

### Common Issues

**spaCy model not found**
```bash
python -m spacy download en_core_web_sm
```

**Port already in use**
```bash
# Change port in app.py
app.run(port=5001)
```

**File upload errors**
- Ensure file is PDF or DOCX format
- Check file size is under 16MB
- Verify file is not corrupted

## 🌐 Browser Support
- ✅ Chrome (recommended)
- ✅ Firefox
- ✅ Safari
- ✅ Edge

## 🚀 Future Enhancements

- [ ] Advanced AI models (GPT integration)
- [ ] Integration with job boards (LinkedIn, Indeed)
- [ ] Email notifications and alerts
- [ ] Advanced analytics and reporting
- [ ] Multi-language support
- [ ] Resume templates marketplace
- [ ] Video resume analysis
- [ ] Interview preparation tools

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 👨‍💻 Author

**Your Name**
- GitHub: [@yourusername](https://github.com/yourusername)
- LinkedIn: [Your LinkedIn](https://linkedin.com/in/yourprofile)
- Email: your.email@example.com

## 🙏 Acknowledgments

- spaCy team for the excellent NLP library
- Flask community for the robust web framework
- Contributors and testers who helped improve this project

---

⭐ **Star this repository if you found it helpful!**
