const $ = (id) => document.getElementById(id);
const setStatus = (message) => $("upload-status").textContent = message;

async function request(url, options) {
  const response = await fetch(url, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed.");
  return body;
}

async function refreshJobs() {
  const jobs = await request("/api/jobs");
  $("jobs").innerHTML = jobs.length ? jobs.map((job) => `<div class="job"><strong>${escapeHtml(job.status)} · ${escapeHtml(job.sourceKey)}</strong><small>${job.details || new Date(job.updatedAt * 1000).toLocaleString()}</small></div>`).join("") : "No documents yet.";
}

$("upload").addEventListener("click", async () => {
  const file = $("file").files[0];
  if (!file) return setStatus("Choose a PDF or text file first.");
  try {
    setStatus("Uploading. Ollama will create document embeddings next…");
    await request(`/api/upload?filename=${encodeURIComponent(file.name)}`, {method: "POST", body: file});
    setStatus("Upload accepted. Refresh in a moment to see indexing progress.");
    setTimeout(() => refreshJobs().catch((error) => setStatus(error.message)), 1500);
  } catch (error) { setStatus(error.message); }
});

$("refresh").addEventListener("click", () => refreshJobs().catch((error) => setStatus(error.message)));
$("ask-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = $("question").value.trim();
  if (!question) return;
  const answer = $("answer"); answer.hidden = false; answer.textContent = "Searching document chunks and generating an answer…";
  try {
    const result = await request("/api/ask", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({question})});
    answer.textContent = `${result.answer}\n\nSources: ${result.citations.join(", ")}`;
  } catch (error) { answer.textContent = error.message; }
});

function escapeHtml(value) { const node = document.createElement("div"); node.textContent = value; return node.innerHTML; }

request("/api/health").then((health) => $("health").textContent = `Ollama: ${health.generationModel} + ${health.embeddingModel}`).catch(() => $("health").textContent = "Local server running · check Ollama models");
refreshJobs().catch(() => {});
