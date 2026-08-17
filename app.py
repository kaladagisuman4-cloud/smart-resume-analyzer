from flask import Flask, render_template, request
import pdfplumber
import os
import re
from html import escape

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# ============================================================
# SKILLS DATABASE
# ============================================================

SKILL_CATEGORIES = {

    "Programming": [
        "Python",
        "Java",
        "C++",
        "C#",
        "C"
    ],

    "Web Development": [
        "HTML",
        "CSS",
        "JavaScript",
        "React",
        "Node.js",
        "Flask",
        "Django",
        "REST API"
    ],

    "Database": [
        "SQL",
        "SQLite",
        "MySQL",
        "MongoDB",
        "PostgreSQL"
    ],

    "Tools": [
        "Git",
        "GitHub",
        "Docker",
        "Postman"
    ],

    "AI / ML": [
        "Machine Learning",
        "Deep Learning",
        "Data Analysis",
        "TensorFlow",
        "Pandas",
        "NumPy",
        "Scikit-learn"
    ],

    "Cloud": [
        "AWS",
        "Azure",
        "Google Cloud"
    ]
}


# ============================================================
# JOB REQUIREMENTS
# ============================================================

JOB_REQUIREMENTS = {

    "Python Developer": [
        "Python",
        "Git",
        "SQL"
    ],

    "Backend Developer": [
        "Python",
        "Flask",
        "SQL",
        "REST API"
    ],

    "Web Developer": [
        "HTML",
        "CSS",
        "JavaScript"
    ],

    "Frontend Developer": [
        "HTML",
        "CSS",
        "JavaScript",
        "React"
    ],

    "Data Analyst": [
        "Python",
        "SQL",
        "Data Analysis",
        "Pandas"
    ],

    "Machine Learning Engineer": [
        "Python",
        "Machine Learning",
        "Pandas",
        "NumPy"
    ],

    "Full Stack Developer": [
        "HTML",
        "CSS",
        "JavaScript",
        "Python",
        "SQL"
    ]
}


# ============================================================
# HOME
# ============================================================

@app.route("/")
def home():

    return render_template("index.html")


# ============================================================
# HELPER - DETECT SKILL
# ============================================================

def skill_found(skill, text):

    text_lower = text.lower()
    skill_lower = skill.lower()

    # Special handling for C
    if skill_lower == "c":

        return bool(
            re.search(r"(?<![a-z])c(?![a-z+#])", text_lower)
        )

    # Special handling for C++
    if skill_lower == "c++":

        return "c++" in text_lower

    # Normal skill matching
    return skill_lower in text_lower


# ============================================================
# UPLOAD RESUME
# ============================================================

@app.route("/upload", methods=["POST"])
def upload_resume():

    # --------------------------------------------------------
    # CHECK FILE
    # --------------------------------------------------------

    if "resume" not in request.files:

        return "No resume uploaded."

    file = request.files["resume"]

    if file.filename == "":

        return "No file selected."

    if not file.filename.lower().endswith(".pdf"):

        return "Please upload a PDF file."

    # --------------------------------------------------------
    # FILE SIZE CHECK
    # --------------------------------------------------------

    file.seek(0, os.SEEK_END)

    file_size = file.tell()

    file.seek(0)

    if file_size > 5 * 1024 * 1024:

        return "File is too large. Maximum size is 5MB."

    # --------------------------------------------------------
    # SAFE FILE NAME
    # --------------------------------------------------------

    filename = os.path.basename(file.filename)

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    file.save(file_path)

    # ========================================================
    # READ PDF
    # ========================================================

    resume_text = ""

    try:

        with pdfplumber.open(file_path) as pdf:

            for page in pdf.pages:

                text = page.extract_text()

                if text:

                    resume_text += text + "\n"

    except Exception as error:

        return f"Error reading PDF: {error}"

    # --------------------------------------------------------
    # CHECK TEXT
    # --------------------------------------------------------

    if not resume_text.strip():

        return """
        <h2>Unable to read this PDF.</h2>

        <p>
        Please upload a normal text-based PDF.
        </p>

        <a href="/">
        Go Back
        </a>
        """

    text_lower = resume_text.lower()

    # ========================================================
    # SKILL DETECTION
    # ========================================================

    detected_categories = {}

    all_skills = []

    for category, skills in SKILL_CATEGORIES.items():

        found = []

        for skill in skills:

            if skill_found(skill, resume_text):

                found.append(skill)

                if skill not in all_skills:

                    all_skills.append(skill)

        if found:

            detected_categories[category] = found

    # ========================================================
    # CONTACT INFORMATION
    # ========================================================

    email_found = bool(
        re.search(
            r"[\w\.-]+@[\w\.-]+\.\w+",
            resume_text
        )
    )

    phone_found = bool(
        re.search(
            r"(?:\+91[\s-]?)?[6-9]\d{9}",
            resume_text
        )
    )

    # ========================================================
    # RESUME SECTIONS
    # ========================================================

    sections = {

        "Contact Information": (
            email_found or phone_found
        ),

        "Career Objective / Summary": (
            "objective" in text_lower
            or "summary" in text_lower
            or "profile" in text_lower
        ),

        "Education": (
            "education" in text_lower
            or "bachelor" in text_lower
            or "master" in text_lower
            or "b.tech" in text_lower
            or "b.e" in text_lower
            or "degree" in text_lower
        ),

        "Experience": (
            "experience" in text_lower
            or "employment" in text_lower
            or "internship" in text_lower
            or "intern" in text_lower
        ),

        "Projects": (
            "projects" in text_lower
            or "project" in text_lower
        ),

        "Certifications": (
            "certification" in text_lower
            or "certifications" in text_lower
            or "certificate" in text_lower
        ),

        "Skills": (
            len(all_skills) > 0
        )
    }

    # ========================================================
    # PROFILE LINKS
    # ========================================================

    has_github = "github" in text_lower

    has_linkedin = "linkedin" in text_lower

    # ========================================================
    # ATS SCORE
    # ========================================================

    score = 0

    # Contact
    if email_found:
        score += 10

    if phone_found:
        score += 5

    # Sections
    if sections["Career Objective / Summary"]:
        score += 10

    if sections["Education"]:
        score += 10

    if sections["Experience"]:
        score += 15

    if sections["Projects"]:
        score += 10

    if sections["Certifications"]:
        score += 5

    # Skills
    if len(all_skills) >= 10:

        score += 20

    elif len(all_skills) >= 6:

        score += 15

    elif len(all_skills) >= 3:

        score += 10

    elif len(all_skills) > 0:

        score += 5

    # Profiles
    if has_github:
        score += 5

    if has_linkedin:
        score += 5

    score = min(score, 100)

    # ========================================================
    # SCORE MESSAGE
    # ========================================================

    if score >= 85:

        score_message = "Excellent Resume"

    elif score >= 70:

        score_message = "Strong Resume"

    elif score >= 55:

        score_message = "Good Start"

    else:

        score_message = "Needs Improvement"

    # ========================================================
    # JOB MATCHING
    # ========================================================

    job_matches = []

    for job, requirements in JOB_REQUIREMENTS.items():

        matched = 0

        for requirement in requirements:

            if skill_found(requirement, resume_text):

                matched += 1

        percentage = int(
            matched / len(requirements) * 100
        )

        job_matches.append(
            (job, percentage)
        )

    job_matches.sort(
        key=lambda x: x[1],
        reverse=True
    )

    # ========================================================
    # STRENGTHS
    # ========================================================

    strengths = []

    if len(all_skills) >= 8:

        strengths.append(
            "Strong technical skill set"
        )

    elif len(all_skills) >= 4:

        strengths.append(
            "Good technical skills"
        )

    elif len(all_skills) > 0:

        strengths.append(
            "Technical skills detected"
        )

    if sections["Projects"]:

        strengths.append(
            "Projects section included"
        )

    if sections["Experience"]:

        strengths.append(
            "Internship or work experience included"
        )

    if sections["Education"]:

        strengths.append(
            "Education information included"
        )

    if sections["Certifications"]:

        strengths.append(
            "Certifications included"
        )

    if email_found and phone_found:

        strengths.append(
            "Email and phone number included"
        )

    if has_github:

        strengths.append(
            "GitHub profile included"
        )

    if has_linkedin:

        strengths.append(
            "LinkedIn profile included"
        )

    # ========================================================
    # IMPROVEMENTS
    # ========================================================

    improvements = []

    if not has_linkedin:

        improvements.append(
            "Add your LinkedIn profile"
        )

    if not has_github:

        improvements.append(
            "Add your GitHub profile"
        )

    if not sections["Projects"]:

        improvements.append(
            "Add projects to demonstrate your practical skills"
        )

    if not sections["Certifications"]:

        improvements.append(
            "Add relevant certifications"
        )

    if not sections["Experience"]:

        improvements.append(
            "Add internship, training or work experience"
        )

    if not sections["Career Objective / Summary"]:

        improvements.append(
            "Add a professional summary or career objective"
        )

    if len(all_skills) < 5:

        improvements.append(
            "Add more relevant technical skills"
        )

    if not email_found:

        improvements.append(
            "Add a professional email address"
        )

    if not phone_found:

        improvements.append(
            "Add a valid phone number"
        )

    # ========================================================
    # IMPORTANT KEYWORDS
    # ========================================================

    keywords = []

    keyword_list = [

        "software development",
        "problem solving",
        "communication",
        "teamwork",
        "leadership",
        "api",
        "database",
        "web development",
        "backend",
        "frontend",
        "testing",
        "debugging",
        "cloud",
        "deployment",
        "agile",
        "project management"

    ]

    for keyword in keyword_list:

        if keyword in text_lower:

            keywords.append(keyword.title())

    # ========================================================
    # MISSING COMMON SKILLS
    # ========================================================

    common_skills = [

        "Python",
        "SQL",
        "Git",
        "GitHub",
        "REST API",
        "Docker",
        "AWS",
        "JavaScript",
        "React",
        "Machine Learning"

    ]

    missing_skills = []

    for skill in common_skills:

        if not skill_found(skill, resume_text):

            missing_skills.append(skill)

    # ========================================================
    # SKILLS HTML
    # ========================================================

    skills_html = ""

    for category, skills in detected_categories.items():

        skills_html += f"""

        <div class="skill-category">

            <h3>
                {escape(category)}
            </h3>

            <div class="skill-list">

        """

        for skill in skills:

            skills_html += f"""

                <span class="skill">
                    ✓ {escape(skill)}
                </span>

            """

        skills_html += """

            </div>

        </div>

        """

    if not skills_html:

        skills_html = """
        <p class="muted">
            No technical skills detected.
        </p>
        """

    # ========================================================
    # SECTION HTML
    # ========================================================

    section_html = ""

    for section, exists in sections.items():

        if exists:

            section_html += f"""

            <div class="section-item success">

                <span>✓</span>

                {escape(section)}

            </div>

            """

        else:

            section_html += f"""

            <div class="section-item missing">

                <span>✗</span>

                {escape(section)}

            </div>

            """

    # ========================================================
    # JOB HTML
    # ========================================================

    jobs_html = ""

    for job, percentage in job_matches:

        jobs_html += f"""

        <div class="job">

            <div class="job-top">

                <span>
                    🎯 {escape(job)}
                </span>

                <strong>
                    {percentage}%
                </strong>

            </div>

            <div class="progress">

                <div
                    class="progress-bar"
                    style="width:{percentage}%">
                </div>

            </div>

        </div>

        """

    # ========================================================
    # STRENGTH HTML
    # ========================================================

    strengths_html = ""

    for item in strengths:

        strengths_html += f"""

        <li>
            ✓ {escape(item)}
        </li>

        """

    if not strengths_html:

        strengths_html = """

        <li>
            Build more resume sections and skills.
        </li>

        """

    # ========================================================
    # IMPROVEMENT HTML
    # ========================================================

    improvements_html = ""

    for item in improvements:

        improvements_html += f"""

        <li>
            ⚠️ {escape(item)}
        </li>

        """

    if not improvements_html:

        improvements_html = """

        <li>
            🎉 No major improvements detected!
        </li>

        """

    # ========================================================
    # KEYWORDS HTML
    # ========================================================

    keywords_html = ""

    for keyword in keywords:

        keywords_html += f"""

        <span class="keyword">
            {escape(keyword)}
        </span>

        """

    if not keywords_html:

        keywords_html = """

        <p class="muted">
            No additional keywords detected.
        </p>

        """

    # ========================================================
    # MISSING SKILLS HTML
    # ========================================================

    missing_html = ""

    for skill in missing_skills:

        missing_html += f"""

        <span class="missing-skill">
            + {escape(skill)}
        </span>

        """

    # ========================================================
    # SAFE RESUME TEXT
    # ========================================================

    safe_resume_text = escape(resume_text)

    # ========================================================
    # RESULT PAGE
    # ========================================================

    return f"""

<!DOCTYPE html>

<html lang="en">

<head>

<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<title>Resume Analysis Results | ResumeAI</title>

<style>

* {{
    margin: 0;
    padding: 0;
    box-sizing: border-box;
    font-family: Arial, sans-serif;
}}

body {{

    min-height: 100vh;

    background:
    linear-gradient(
        135deg,
        #050b16,
        #0b1d33,
        #12395a
    );

    color: white;

    padding: 40px 20px;
}}

.container {{

    max-width: 1200px;

    margin: auto;
}}

.header {{

    text-align: center;

    margin-bottom: 40px;
}}

.header h1 {{

    font-size: 44px;

    color: #38bdf8;

    margin-bottom: 10px;
}}

.header p {{

    color: #94a3b8;

    font-size: 17px;
}}

.grid {{

    display: grid;

    grid-template-columns:
    repeat(2, 1fr);

    gap: 25px;
}}

.card {{

    background:
    rgba(255,255,255,0.07);

    border:
    1px solid
    rgba(255,255,255,0.12);

    border-radius: 22px;

    padding: 30px;

    backdrop-filter: blur(15px);

    box-shadow:
    0 20px 50px
    rgba(0,0,0,0.25);
}}

.card h2 {{

    color: #7dd3fc;

    margin-bottom: 25px;
}}

.score-card {{

    text-align: center;
}}

.score-circle {{

    width: 190px;

    height: 190px;

    border-radius: 50%;

    margin: auto;

    display: flex;

    align-items: center;

    justify-content: center;

    background:
    conic-gradient(
        #38bdf8 {score}%,
        #1e293b {score}%
    );

    box-shadow:
    0 0 40px
    rgba(56,189,248,0.18);
}}

.score-inner {{

    width: 150px;

    height: 150px;

    border-radius: 50%;

    background: #102a43;

    display: flex;

    align-items: center;

    justify-content: center;

    flex-direction: column;
}}

.score-number {{

    font-size: 38px;

    font-weight: bold;
}}

.score-label {{

    color: #94a3b8;

    margin-top: 5px;
}}

.score-message {{

    margin-top: 20px;

    color: #7dd3fc;

    font-size: 20px;

    font-weight: bold;
}}


/* SKILLS */

.skill-category {{

    margin-bottom: 20px;
}}

.skill-category h3 {{

    color: #cbd5e1;

    margin-bottom: 10px;

    font-size: 16px;
}}

.skill-list {{

    display: flex;

    flex-wrap: wrap;

    gap: 8px;
}}

.skill {{

    background:
    rgba(56,189,248,0.15);

    border:
    1px solid
    rgba(56,189,248,0.3);

    color: #7dd3fc;

    padding: 8px 13px;

    border-radius: 20px;

    font-size: 14px;
}}


/* SECTIONS */

.section-item {{

    padding: 12px;

    margin-bottom: 10px;

    border-radius: 10px;

    display: flex;

    gap: 10px;

    align-items: center;
}}

.success {{

    background:
    rgba(34,197,94,0.10);

    color: #86efac;
}}

.missing {{

    background:
    rgba(239,68,68,0.10);

    color: #fca5a5;
}}


/* JOBS */

.job {{

    margin-bottom: 20px;
}}

.job-top {{

    display: flex;

    justify-content: space-between;

    margin-bottom: 8px;

    color: #cbd5e1;
}}

.job-top strong {{

    color: #38bdf8;
}}

.progress {{

    height: 9px;

    background: #1e293b;

    border-radius: 10px;

    overflow: hidden;
}}

.progress-bar {{

    height: 100%;

    background:
    linear-gradient(
        90deg,
        #2563eb,
        #38bdf8
    );

    border-radius: 10px;
}}


/* LIST */

ul {{

    list-style: none;
}}

li {{

    padding: 14px 0;

    color: #cbd5e1;

    border-bottom:
    1px solid
    rgba(255,255,255,0.06);
}}


/* KEYWORDS */

.keyword-list,
.missing-list {{

    display: flex;

    flex-wrap: wrap;

    gap: 10px;
}}

.keyword {{

    padding: 9px 14px;

    border-radius: 20px;

    background:
    rgba(34,197,94,0.12);

    border:
    1px solid
    rgba(34,197,94,0.25);

    color: #86efac;

    font-size: 14px;
}}

.missing-skill {{

    padding: 9px 14px;

    border-radius: 20px;

    background:
    rgba(245,158,11,0.12);

    border:
    1px solid
    rgba(245,158,11,0.25);

    color: #fcd34d;

    font-size: 14px;
}}

.muted {{

    color: #94a3b8;
}}


/* RESUME */

.full-width {{

    grid-column: 1 / -1;
}}

.resume-text pre {{

    white-space: pre-wrap;

    color: #94a3b8;

    line-height: 1.7;

    max-height: 450px;

    overflow-y: auto;

    background:
    rgba(0,0,0,0.15);

    padding: 20px;

    border-radius: 12px;
}}


/* BUTTON */

.back-btn {{

    display: block;

    width: 300px;

    margin: 40px auto;

    padding: 16px;

    text-align: center;

    text-decoration: none;

    color: white;

    font-weight: bold;

    border-radius: 12px;

    background:
    linear-gradient(
        90deg,
        #2563eb,
        #38bdf8
    );

    transition: 0.3s;
}}

.back-btn:hover {{

    transform: translateY(-3px);

    box-shadow:
    0 10px 30px
    rgba(56,189,248,0.2);
}}


/* MOBILE */

@media(max-width: 750px) {{

    .grid {{

        grid-template-columns: 1fr;
    }}

    .full-width {{

        grid-column: auto;
    }}

    .header h1 {{

        font-size: 32px;
    }}

}}

</style>

</head>


<body>

<div class="container">


    <div class="header">

        <h1>
            📊 Resume Analysis Results
        </h1>

        <p>
            Your resume has been analyzed by Smart Resume Analyzer
        </p>

    </div>


    <div class="grid">


        <!-- ATS SCORE -->

        <div class="card score-card">

            <h2>
                📊 ATS Score
            </h2>

            <div class="score-circle">

                <div class="score-inner">

                    <div class="score-number">
                        {score}/100
                    </div>

                    <div class="score-label">
                        ATS Score
                    </div>

                </div>

            </div>

            <div class="score-message">
                {score_message}
            </div>

        </div>


        <!-- DETECTED SKILLS -->

        <div class="card">

            <h2>
                🧠 Detected Skills
            </h2>

            {skills_html}

        </div>


        <!-- RESUME SECTIONS -->

        <div class="card">

            <h2>
                📋 Resume Sections
            </h2>

            {section_html}

        </div>


        <!-- JOB MATCH -->

        <div class="card">

            <h2>
                🎯 Recommended Job Roles
            </h2>

            {jobs_html}

        </div>


        <!-- STRENGTHS -->

        <div class="card">

            <h2>
                💪 Resume Strengths
            </h2>

            <ul>

                {strengths_html}

            </ul>

        </div>


        <!-- IMPROVEMENTS -->

        <div class="card">

            <h2>
                🚀 Improvement Suggestions
            </h2>

            <ul>

                {improvements_html}

            </ul>

        </div>


        <!-- KEYWORDS -->

        <div class="card">

            <h2>
                🔑 Detected Keywords
            </h2>

            <div class="keyword-list">

                {keywords_html}

            </div>

        </div>


        <!-- MISSING SKILLS -->

        <div class="card">

            <h2>
                📌 Skills You Could Add
            </h2>

            <p style="color:#94a3b8;margin-bottom:18px;">

                These are common skills that may improve
                your opportunities depending on your target role.

            </p>

            <div class="missing-list">

                {missing_html}

            </div>

        </div>


        <!-- RESUME TEXT -->

        <div class="card full-width resume-text">

            <h2>
                📄 Extracted Resume Text
            </h2>

            <pre>{safe_resume_text}</pre>

        </div>


    </div>


    <a
        href="/"
        class="back-btn">

        ← Analyze Another Resume

    </a>


</div>

</body>

</html>

"""


# ============================================================
# RUN SERVER
# ============================================================

if __name__ == "__main__":

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )