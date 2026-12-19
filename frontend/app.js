const API = "http://localhost:8000";
const form = document.getElementById("shorten-form");
const result = document.getElementById("result");
const tbody = document.getElementById("links-body");

function showError(text) {
  result.className = "error";
  result.textContent = text;
}

function showSuccess(data) {
  result.className = "success";
  result.textContent = "";
  const span = document.createElement("span");
  span.textContent = data.short_url + " ";
  const btn = document.createElement("button");
  btn.type = "button";
  btn.textContent = "Copy to Clipboard";
  btn.onclick = async () => {
    await navigator.clipboard.writeText(data.short_url);
    btn.textContent = "Copied!";
  };
  result.append(span, btn);
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = { original_url: document.getElementById("original-url").value };
  const alias = document.getElementById("custom-alias").value.trim();
  const expiry = document.getElementById("expiry").value;
  if (alias) body.custom_alias = alias;
  if (expiry) body.expires_in_minutes = Number(expiry);

  try {
    const res = await fetch(`${API}/shorten`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": document.getElementById("secret").value,
      },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) {
      const msg = typeof data.detail === "string" ? data.detail : "Invalid input";
      showError(`Error ${res.status}: ${msg}`);
      return;
    }
    showSuccess(data);
    loadLinks();
  } catch (err) {
    showError("Server se connect nahi ho pa raha");
  }
});

async function loadLinks() {
  try {
    const res = await fetch(`${API}/api/links`);
    const links = await res.json();
    tbody.textContent = "";
    for (const l of links) {
      const tr = document.createElement("tr");

      const tdCode = document.createElement("td");
      const a = document.createElement("a");
      a.href = `${API}/${l.short_code}`;
      a.target = "_blank";
      a.textContent = l.short_code;
      tdCode.append(a);

      const tdUrl = document.createElement("td");
      tdUrl.textContent = l.original_url;

      const tdClicks = document.createElement("td");
      tdClicks.textContent = l.clicks;

      const tdStatus = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = "badge " + (l.is_expired ? "expired" : "active");
      badge.textContent = l.is_expired ? "Expired" : "Active";
      tdStatus.append(badge);

      const tdExp = document.createElement("td");
      tdExp.textContent = l.expires_at ? new Date(l.expires_at).toLocaleString() : "Never";

      tr.append(tdCode, tdUrl, tdClicks, tdStatus, tdExp);
      tbody.append(tr);
    }
  } catch (err) {
    showError("Links load nahi ho paaye");
  }
}

document.getElementById("refresh").addEventListener("click", loadLinks);
loadLinks();