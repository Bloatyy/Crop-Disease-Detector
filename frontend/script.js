const API = (location.protocol === "file:") ? "http://localhost:5000" : "";
const POLL_INTERVAL = 8000;
let lastId = null;

document.addEventListener("DOMContentLoaded", () => {
    loadHistory();
    setInterval(checkNewDetections, POLL_INTERVAL);

    // File selection preview
    document.getElementById("fileInput").addEventListener("change", e => {
        const file = e.target.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = (e) => {
                document.getElementById("leafImage").src = e.target.result;
            };
            reader.readAsDataURL(file);
        }
    });
});

async function checkNewDetections() {
    try {
        const res = await fetch(`${API}/api/latest`);
        if (!res.ok) return;
        const data = await res.json();
        
        // If this is a new detection from the ESP32-CAM, show it!
        if (data.id !== lastId) {
            lastId = data.id;
            displayResult(data, true); // true = scroll to it
            loadHistory();
        }
    } catch (e) { console.warn("Background check failed", e); }
}

async function manualUpload() {
    const fileInput = document.getElementById("fileInput");
    const status = document.getElementById("uploadStatus");
    const loader = document.getElementById("loader");

    if (!fileInput.files[0]) {
        status.textContent = "⚠️ Please select a photo first.";
        return;
    }

    status.textContent = "";
    loader.classList.add("active");

    try {
        const file = fileInput.files[0];
        const arrayBuf = await file.arrayBuffer();
        
        const res = await fetch(`${API}/upload`, {
            method: "POST",
            headers: { "Content-Type": "image/jpeg" },
            body: arrayBuf,
        });

        if (res.ok) {
            const data = await res.json();
            displayResult(data, true);
            loadHistory();
            status.textContent = "✅ Analysis Complete!";
        } else {
            status.textContent = "❌ Error analyzing image.";
        }
    } catch (e) {
        status.textContent = "❌ Server unreachable.";
    } finally {
        loader.classList.remove("active");
    }
}

function displayResult(data, shouldScroll) {
    const container = document.getElementById("resultContainer");
    
    // Fill data
    document.getElementById("diseaseName").textContent = cleanLabel(data.disease);
    document.getElementById("confValue").textContent = Math.round((data.confidence || 0) * 100) + "%";
    
    const sevEl = document.getElementById("diseaseSeverity");
    sevEl.textContent = data.severity || "Unknown";
    sevEl.style.backgroundColor = getSeverityColor(data.severity);

    document.getElementById("causeText").textContent = data.cause || "No cause information provided.";
    document.getElementById("treatmentText").textContent = data.treatment || "No treatment information provided.";
    document.getElementById("fertText").textContent = data.fertilizer || "No fertilizer information provided.";

    // Update image if it's from a fetch (has image_url)
    if (data.image_url) {
        document.getElementById("leafImage").src = `${API}${data.image_url}`;
    }

    // Reveal and scroll
    container.classList.remove("hidden");
    if (shouldScroll) {
        setTimeout(() => {
            container.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 100);
    }
}

async function loadHistory() {
    try {
        const res = await fetch(`${API}/api/history?limit=10`);
        const rows = await res.json();
        const body = document.getElementById("historyBody");
        
        if (!rows.length) {
            body.innerHTML = '<tr><td colspan="4" class="no-data">No history yet.</td></tr>';
            return;
        }

        body.innerHTML = rows.map(d => `
            <tr>
                <td style="color:var(--muted); font-size: 0.75rem;">${formatTime(d.timestamp)}</td>
                <td><img class="thumb" src="${API}${d.image_url}" onclick="displayResult(${JSON.stringify(d).replace(/"/g, '&quot;')}, true)" style="cursor:pointer"></td>
                <td style="font-weight:700">${cleanLabel(d.disease)}</td>
                <td><span class="badge" style="background:${getSeverityColor(d.severity)}">${d.severity || '—'}</span></td>
            </tr>
        `).join("");
    } catch (e) {}
}

// Helpers
function cleanLabel(l) { return l ? l.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()) : "Unknown"; }
function formatTime(iso) { return new Date(iso).toLocaleString([], {hour:'2-digit', minute:'2-digit', day:'numeric', month:'short'}); }
function getSeverityColor(s) {
    if (!s) return "#3b82f6";
    const low = s.toLowerCase();
    if (low.includes("critical") || low.includes("high")) return "#ef4444";
    if (low.includes("moderate")) return "#f59e0b";
    if (low.includes("none") || low.includes("healthy")) return "#22c55e";
    return "#3b82f6";
}
