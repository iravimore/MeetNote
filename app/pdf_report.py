"""Create the meeting notes PDF with ReportLab."""
import os
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from app.config import PDF_DIR


def fmt_time(seconds):
    seconds = int(seconds)
    return "%02d:%02d" % (seconds // 60, seconds % 60)


def make_pdf(meeting):
    path = os.path.join(PDF_DIR, "meeting_%s.pdf" % meeting["id"])
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm)
    story = []

    story.append(Paragraph("MeetNote - " + escape(meeting["title"]), styles["Title"]))
    story.append(Paragraph("Date: " + escape(meeting["created_at"]), styles["Normal"]))
    story.append(Spacer(1, 12))

    def add_section(heading, text):
        story.append(Paragraph(heading, styles["Heading2"]))
        if not text.strip():
            story.append(Paragraph("None recorded.", styles["Normal"]))
        for line in text.split("\n"):
            if line.strip():
                story.append(Paragraph(escape(line), styles["Normal"]))
                story.append(Spacer(1, 4))

    add_section("Summary", meeting["summary"])
    add_section("Decisions", meeting["decisions"])
    add_section("Action Items", meeting["actions"])

    story.append(Paragraph("Transcript", styles["Heading2"]))
    for seg in meeting["segments"]:
        line = "[%s] %s" % (fmt_time(seg["start_sec"]), seg["text"])
        story.append(Paragraph(escape(line), styles["Normal"]))
        story.append(Spacer(1, 4))

    doc.build(story)
    return path
