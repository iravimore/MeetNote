"""MeetNote - FastAPI backend."""
import os
import tempfile
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import database, emailer, pdf_report, summarizer, transcriber

app = FastAPI(title="MeetNote")
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")


class StartBody(BaseModel):
    title: str = "Untitled Meeting"


class FinishBody(BaseModel):
    email: str = ""


class NotesBody(BaseModel):
    summary: str = ""
    decisions: str = ""
    actions: str = ""


@app.on_event("startup")
def startup():
    database.init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/meetings")
def start_meeting(body: StartBody):
    return {"id": database.create_meeting(body.title.strip() or "Untitled Meeting")}


@app.post("/api/meetings/{meeting_id}/segment")
def upload_segment(meeting_id: int, start: float = Form(0), audio: UploadFile = File(...)):
    """Receive a short audio clip, transcribe it, save the text."""
    if database.get_meeting(meeting_id) is None:
        raise HTTPException(404, "Meeting not found")
    data = audio.file.read()
    if len(data) < 1000:
        return {"text": "", "start": start}
    suffix = ".webm"
    if audio.filename and "." in audio.filename:
        suffix = "." + audio.filename.rsplit(".", 1)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    try:
        text = transcriber.transcribe_file(tmp_path)
    except Exception as error:
        raise HTTPException(500, "Transcription failed: %s" % error)
    finally:
        os.remove(tmp_path)
    if text:
        database.add_segment(meeting_id, start, text)
    return {"text": text, "start": start}


@app.post("/api/meetings/{meeting_id}/finish")
def finish_meeting(meeting_id: int, body: FinishBody):
    meeting = database.get_meeting(meeting_id)
    if meeting is None:
        raise HTTPException(404, "Meeting not found")
    full_text = " ".join(s["text"] for s in meeting["segments"])
    summary, decisions, actions = summarizer.summarize(full_text)
    database.save_notes(meeting_id, summary, decisions, actions,
                        email=body.email, ended=1)
    meeting = database.get_meeting(meeting_id)
    pdf_path = pdf_report.make_pdf(meeting)
    email_status = "No email address given."
    if body.email.strip():
        email_status = emailer.send_notes(body.email.strip(), meeting, pdf_path)
    return {"meeting": meeting, "email_status": email_status}


@app.get("/api/meetings")
def list_meetings(q: str = ""):
    return database.list_meetings(q.strip())


@app.get("/api/meetings/{meeting_id}")
def get_meeting(meeting_id: int):
    meeting = database.get_meeting(meeting_id)
    if meeting is None:
        raise HTTPException(404, "Meeting not found")
    return meeting


@app.put("/api/meetings/{meeting_id}/notes")
def edit_notes(meeting_id: int, body: NotesBody):
    if database.get_meeting(meeting_id) is None:
        raise HTTPException(404, "Meeting not found")
    database.save_notes(meeting_id, body.summary, body.decisions, body.actions)
    return {"saved": True}


@app.get("/api/meetings/{meeting_id}/pdf")
def download_pdf(meeting_id: int):
    meeting = database.get_meeting(meeting_id)
    if meeting is None:
        raise HTTPException(404, "Meeting not found")
    path = pdf_report.make_pdf(meeting)  # rebuild so edits are included
    return FileResponse(path, media_type="application/pdf",
                        filename="meeting_%s.pdf" % meeting_id)


@app.get("/")
def home():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
