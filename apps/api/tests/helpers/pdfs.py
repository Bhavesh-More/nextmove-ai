from io import BytesIO

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def make_pdf(lines: list[str]) -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 16
        if y < 50:
            c.showPage()
            y = 750
    c.save()
    return buf.getvalue()


def blank_pdf() -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.showPage()
    c.save()
    return buf.getvalue()


SAMPLE_RESUME_LINES = [
    "Asha Verma",
    "asha@example.com",
    "",
    "SKILLS",
    "Python, SQL, FastAPI, Docker, React",
    "",
    "EXPERIENCE",
    "Backend Intern - Acme Labs (Jun 2024 - Aug 2024)",
    "- Built REST endpoints with FastAPI and PostgreSQL",
    "- Wrote pytest suites for the billing service",
    "",
    "EDUCATION",
    "B.Tech Computer Science - Pune University (2021 - 2025)",
    "",
    "PROJECTS",
    "Job Tracker - Web app to track applications using React and Node",
    "",
    "CERTIFICATIONS",
    "AWS Cloud Practitioner",
]
