// MeetNote frontend: records 5-second clips and sends each one for transcription.
const SEGMENT_MS = 5000;

let stream = null;
let meetingId = null;
let recording = false;
let segmentStart = 0;      // seconds since meeting start (for the next clip)
let meetingStartTime = 0;
let timerHandle = null;
let pendingUploads = [];   // uploads still running

const $ = (id) => document.getElementById(id);

function fmt(sec) {
  sec = Math.floor(sec);
  const m = String(Math.floor(sec / 60)).padStart(2, "0");
  const s = String(sec % 60).padStart(2, "0");
  return m + ":" + s;
}

// ---------- Tabs ----------
document.querySelectorAll(".tab").forEach((btn) => {
  btn.onclick = () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    $("tab-meeting").classList.toggle("hidden", btn.dataset.tab !== "meeting");
    $("tab-history").classList.toggle("hidden", btn.dataset.tab !== "history");
    if (btn.dataset.tab === "history") loadHistory();
  };
});

// ---------- Start meeting ----------
$("startBtn").onclick = async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch (err) {
    alert("Microphone not available. Use http://localhost or HTTPS and allow mic access.");
    return;
  }
  const res = await fetch("/api/meetings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title: $("title").value }),
  });
  meetingId = (await res.json()).id;

  $("setup").classList.add("hidden");
  $("live").classList.remove("hidden");
  $("transcript").innerHTML = '<p class="muted">Listening... first text appears in a few seconds.</p>';

  recording = true;
  segmentStart = 0;
  meetingStartTime = Date.now();
  timerHandle = setInterval(() => {
    $("timer").textContent = fmt((Date.now() - meetingStartTime) / 1000);
  }, 500);
  recordLoop();
};

// ---------- Record one clip, upload, repeat ----------
// A new MediaRecorder per clip makes every clip a complete, playable file.
async function recordLoop() {
  while (recording) {
    await recordOneClip();
  }
}

function recordOneClip() {
  return new Promise((resolve) => {
    const recorder = new MediaRecorder(stream);
    const chunks = [];
    const clipStart = segmentStart;
    const startedAt = Date.now();

    recorder.ondataavailable = (e) => { if (e.data.size > 0) chunks.push(e.data); };
    recorder.onstop = () => {
      const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
      segmentStart = clipStart + (Date.now() - startedAt) / 1000;
      pendingUploads.push(uploadClip(blob, clipStart));
      resolve();
    };
    recorder.start();
    // stop after 5 seconds, or sooner if Finish is pressed
    const check = setInterval(() => {
      if (!recording || Date.now() - startedAt >= SEGMENT_MS) {
        clearInterval(check);
        if (recorder.state !== "inactive") recorder.stop();
      }
    }, 200);
  });
}

async function uploadClip(blob, start) {
  const form = new FormData();
  form.append("start", start);
  form.append("audio", blob, "clip.webm");
  try {
    const res = await fetch("/api/meetings/" + meetingId + "/segment", { method: "POST", body: form });
    if (!res.ok) return;
    const data = await res.json();
    if (data.text) addTranscriptLine(start, data.text);
  } catch (err) {
    console.error("Upload failed", err);
  }
}

function addTranscriptLine(start, text) {
  const box = $("transcript");
  if (box.querySelector(".muted")) box.innerHTML = "";
  const p = document.createElement("p");
  p.innerHTML = '<span class="ts">' + fmt(start) + "</span>";
  p.appendChild(document.createTextNode(text));
  box.appendChild(p);
  box.scrollTop = box.scrollHeight;
}

// ---------- Finish meeting ----------
$("stopBtn").onclick = async () => {
  $("stopBtn").disabled = true;
  $("status").textContent = "Finishing... creating notes";
  recording = false;
  clearInterval(timerHandle);
  await new Promise((r) => setTimeout(r, 400));   // let last clip stop
  await Promise.all(pendingUploads);               // wait for all transcriptions
  pendingUploads = [];
  stream.getTracks().forEach((t) => t.stop());

  const res = await fetch("/api/meetings/" + meetingId + "/finish", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: $("email").value }),
  });
  const data = await res.json();
  showResult(data.meeting, data.email_status);
  $("stopBtn").disabled = false;
};

function showResult(meeting, emailStatus) {
  $("live").classList.add("hidden");
  $("result").classList.remove("hidden");
  $("resTitle").textContent = meeting.title;
  $("emailStatus").textContent = emailStatus || "";
  $("resSummary").value = meeting.summary;
  $("resDecisions").value = meeting.decisions;
  $("resActions").value = meeting.actions;
  $("pdfBtn").href = "/api/meetings/" + meeting.id + "/pdf";
  meetingId = meeting.id;
}

$("saveBtn").onclick = async () => {
  await fetch("/api/meetings/" + meetingId + "/notes", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      summary: $("resSummary").value,
      decisions: $("resDecisions").value,
      actions: $("resActions").value,
    }),
  });
  $("emailStatus").textContent = "Edits saved. PDF download includes them.";
};

$("newBtn").onclick = () => {
  $("result").classList.add("hidden");
  $("setup").classList.remove("hidden");
  $("title").value = "";
  $("timer").textContent = "00:00";
  $("status").textContent = "Recording...";
  $("stopBtn").disabled = false;
};

// ---------- History ----------
async function loadHistory() {
  const q = encodeURIComponent($("search").value);
  const res = await fetch("/api/meetings?q=" + q);
  const list = await res.json();
  const box = $("historyList");
  box.innerHTML = "";
  if (list.length === 0) {
    box.innerHTML = '<p class="muted">No meetings found.</p>';
    return;
  }
  list.forEach((m) => {
    const div = document.createElement("div");
    div.className = "meeting-item";
    div.innerHTML = "<b></b><span class='muted'></span>";
    div.querySelector("b").textContent = m.title;
    div.querySelector("span").textContent = m.created_at + (m.ended ? "" : " (not finished)");
    div.onclick = async () => {
      const r = await fetch("/api/meetings/" + m.id);
      document.querySelector('[data-tab="meeting"]').click();
      $("setup").classList.add("hidden");
      showResult(await r.json(), "");
    };
    box.appendChild(div);
  });
}
$("search").oninput = loadHistory;
