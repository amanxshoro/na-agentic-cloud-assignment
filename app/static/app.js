// Front-end for the Agentic AI web interface
const chat = document.getElementById("chat");
const form = document.getElementById("ask");
const input = document.getElementById("instruction");
const sendBtn = document.getElementById("send");

function addMsg(kind, meta, text) {
  const div = document.createElement("div");
  div.className = "msg " + kind;
  const m = document.createElement("div");
  m.className = "meta";
  m.textContent = meta;
  const b = document.createElement("div");
  b.className = "body";
  b.textContent = text;
  div.appendChild(m);
  div.appendChild(b);
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

function prefill(btn) {
  input.value = btn.textContent.trim();
  input.focus();
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const instruction = input.value.trim();
  if (!instruction) return;

  addMsg("user", "You", instruction);
  input.value = "";
  sendBtn.disabled = true;
  const pending = addMsg("bot", "Agent · running…", "Planning tool steps…");

  try {
    const res = await fetch("/api/agent", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ instruction }),
    });
    const data = await res.json();
    pending.remove();
    const mode = data.llm_used ? "LLM function calling" : "offline rule planner";
    addMsg(
      "bot",
      `Agent · ${data.status} · ${data.steps.length} step(s) · ${mode} · db request #${data.request_id}`,
      data.final_response
    );
    loadHistory();
  } catch (err) {
    pending.remove();
    addMsg("bot error", "Agent · error", String(err));
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
});

async function loadHistory() {
  const box = document.getElementById("history");
  try {
    const res = await fetch("/api/history?limit=10");
    if (!res.ok) throw new Error("HTTP " + res.status);
    const rows = await res.json();
    if (!rows.length) { box.textContent = "no requests stored yet"; return; }
    box.innerHTML = "";
    for (const r of rows) {
      const d = document.createElement("div");
      d.className = "hitem";
      const i = document.createElement("div");
      i.className = "hi-instr";
      i.textContent = `#${r.id} ${r.instruction}`;
      const meta = document.createElement("div");
      meta.className = "hi-meta";
      meta.textContent = `${r.status} · ${r.llm_used ? "llm" : "offline"} · ${r.created_at}`;
      d.appendChild(i);
      d.appendChild(meta);
      box.appendChild(d);
    }
  } catch (err) {
    box.textContent = "history unavailable: " + err.message;
  }
}

loadHistory();
