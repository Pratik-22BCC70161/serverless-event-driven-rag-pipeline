const config = window.APP_CONFIG || {};
const elements = Object.fromEntries([
  "login-button", "logout-button", "user-status", "file-input", "upload-button",
  "upload-status", "refresh-jobs", "job-list", "question", "ask-button", "answer",
  "configuration-notice"
].map((id) => [id, document.getElementById(id)]));

let idToken = sessionStorage.getItem("idToken");

function configured() {
  return [config.graphqlUrl, config.cognitoHostedUiBaseUrl, config.clientId, config.redirectUri]
    .every((value) => value && !value.includes("YOUR_"));
}

function setEnabled(signedIn) {
  elements["login-button"].hidden = signedIn;
  elements["logout-button"].hidden = !signedIn;
  ["file-input", "upload-button", "refresh-jobs", "question", "ask-button"].forEach((id) => {
    elements[id].disabled = !signedIn;
  });
  elements["user-status"].textContent = signedIn ? "Signed in" : "Not signed in";
}

function base64Url(bytes) {
  return btoa(String.fromCharCode(...new Uint8Array(bytes))).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
}

async function sha256(value) {
  return base64Url(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value)));
}

async function login() {
  const verifier = base64Url(crypto.getRandomValues(new Uint8Array(32)));
  sessionStorage.setItem("pkce_verifier", verifier);
  const params = new URLSearchParams({
    client_id: config.clientId,
    response_type: "code",
    scope: "openid email profile",
    redirect_uri: config.redirectUri,
    code_challenge: await sha256(verifier),
    code_challenge_method: "S256"
  });
  location.assign(`${config.cognitoHostedUiBaseUrl}/login?${params}`);
}

async function exchangeCode() {
  const code = new URLSearchParams(location.search).get("code");
  if (!code) return;
  const body = new URLSearchParams({
    grant_type: "authorization_code", code, client_id: config.clientId,
    redirect_uri: config.redirectUri, code_verifier: sessionStorage.getItem("pkce_verifier") || ""
  });
  const response = await fetch(`${config.cognitoHostedUiBaseUrl}/oauth2/token`, {
    method: "POST", headers: {"Content-Type": "application/x-www-form-urlencoded"}, body
  });
  if (!response.ok) throw new Error("Cognito sign-in could not exchange the authorization code.");
  idToken = (await response.json()).id_token;
  sessionStorage.setItem("idToken", idToken);
  history.replaceState({}, document.title, config.redirectUri);
}

async function graphQl(query, variables = {}) {
  const response = await fetch(config.graphqlUrl, {
    method: "POST",
    headers: {"Content-Type": "application/json", Authorization: idToken},
    body: JSON.stringify({query, variables})
  });
  const result = await response.json();
  if (!response.ok || result.errors) throw new Error(result.errors?.[0]?.message || "GraphQL request failed.");
  return result.data;
}

async function refreshJobs() {
  const { listJobs } = await graphQl(`query { listJobs(limit: 20) { jobId sourceKey status createdAt updatedAt } }`);
  elements["job-list"].innerHTML = listJobs.length ? listJobs.map((job) => `
    <div class="job"><strong>${escapeHtml(job.status)} · ${escapeHtml(job.sourceKey.split("/").at(-1))}</strong>
    <span>${new Date(job.updatedAt * 1000).toLocaleString()}</span></div>`).join("") : "<p class=\"muted\">No uploads yet.</p>";
}

async function upload() {
  const file = elements["file-input"].files[0];
  if (!file) return;
  elements["upload-status"].textContent = "Creating a secure upload link…";
  const contentType = file.type || (file.name.endsWith(".pdf") ? "application/pdf" : "text/plain");
  const { createUploadUrl } = await graphQl(
    `mutation($filename:String!,$contentType:String!){createUploadUrl(filename:$filename,contentType:$contentType){uploadUrl}}`,
    {filename: file.name, contentType}
  );
  const response = await fetch(createUploadUrl.uploadUrl, {method: "PUT", headers: {"Content-Type": contentType}, body: file});
  if (!response.ok) throw new Error("Upload to S3 failed.");
  elements["upload-status"].textContent = "Uploaded. Processing has started; refresh jobs in a few seconds.";
  setTimeout(() => refreshJobs().catch(showError), 5000);
}

async function ask(event) {
  event.preventDefault();
  const question = elements.question.value.trim();
  if (!question) return;
  elements.answer.hidden = false;
  elements.answer.textContent = "Finding relevant document passages…";
  const { ask: result } = await graphQl(`query($question:String!){ask(question:$question){answer citations}}`, {question});
  elements.answer.innerHTML = `<strong>Answer</strong><p>${escapeHtml(result.answer)}</p>${result.citations.length ? `<strong>Sources</strong><ul class="citations">${result.citations.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>` : ""}`;
}

function escapeHtml(value) { const node = document.createElement("div"); node.textContent = value; return node.innerHTML; }
function showError(error) { elements["upload-status"].textContent = error.message; elements.answer.textContent = error.message; elements.answer.hidden = false; }

elements["login-button"].addEventListener("click", () => login().catch(showError));
elements["logout-button"].addEventListener("click", () => { sessionStorage.clear(); location.assign(config.redirectUri); });
elements["upload-button"].addEventListener("click", () => upload().catch(showError));
elements["refresh-jobs"].addEventListener("click", () => refreshJobs().catch(showError));
document.getElementById("ask-form").addEventListener("submit", (event) => ask(event).catch(showError));

(async () => {
  if (!configured()) {
    elements["configuration-notice"].hidden = false;
    elements["configuration-notice"].textContent = "Copy config.js.example to config.js and enter the deployment outputs before using this app.";
    return;
  }
  try { await exchangeCode(); } catch (error) { showError(error); }
  setEnabled(Boolean(idToken));
  if (idToken) refreshJobs().catch(showError);
})();
