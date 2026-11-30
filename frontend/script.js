const API_URL = "";
let currentScan = null;
const $ = (id) => document.getElementById(id);

const authSection = $("auth-section");
const appShell = $("app-shell");
const loginForm = $("login-form");
const signupForm = $("signup-form");
const loginTab = $("login-tab");
const signupTab = $("signup-tab");
const authHeading = $("auth-heading");
const authDescription = $("auth-description");
const authMessage = $("auth-message");
const scanButton = $("scan-button");
const scanMessage = $("scan-message");
const aiResults = $("ai-results");

// ---------------- API AND SAFE DOM HELPERS ----------------
async function apiRequest(endpoint, options = {}) {
    let response;
    try {
        response = await fetch(`${API_URL}${endpoint}`, {
            ...options,
            credentials: "include",
            headers: { "Content-Type": "application/json", ...options.headers }
        });
    } catch (error) {
        throw new Error("Cannot connect to the backend. Start backend/app.py and try again.");
    }

    let data;
    try { data = await response.json(); }
    catch { throw new Error("The server returned an unreadable response."); }

    if (!response.ok) {
        if (response.status === 401 && endpoint !== "/api/login" && endpoint !== "/api/register") {
            showAuthentication();
        }
        throw new Error(data.error || data.message || `Request failed (${response.status}).`);
    }
    return data;
}

function addTextElement(parent, tag, text, className = "") {
    const element = document.createElement(tag);
    element.textContent = text == null ? "" : String(text);
    if (className) element.className = className;
    parent.appendChild(element);
    return element;
}

function setButton(button, text, disabled = false) {
    button.textContent = text;
    button.disabled = disabled;
}

function renderInlineText(parent, text) {
    const pattern = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)/g;
    String(text).split(pattern).forEach(part => {
        if (part.startsWith("`") && part.endsWith("`")) {
            const code = document.createElement("code");
            code.textContent = part.slice(1, -1);
            parent.appendChild(code);
        } else if (part.startsWith("**") && part.endsWith("**")) {
            const strong = document.createElement("strong");
            strong.textContent = part.slice(2, -2);
            parent.appendChild(strong);
        } else if (part.startsWith("*") && part.endsWith("*")) {
            const italic = document.createElement("em");
            italic.textContent = part.slice(1, -1);
            parent.appendChild(italic);
        } else {
            parent.appendChild(document.createTextNode(part));
        }
    });
}

function renderAIContent(parent, content) {
    if (!content) {
        addTextElement(parent, "p", "No AI content was generated.");
        return;
    }
    const normalized = String(content)
        .replace(/\\([<>`*])/g, "$1")
        .replace(/\r\n/g, "\n");
    const lines = normalized.split("\n");
    let paragraph = [];
    let list = null;
    let listType = "";
    let codeLines = [];
    let inCode = false;
    let codeLanguage = "";

    const flushParagraph = () => {
        if (!paragraph.length) return;
        const p = document.createElement("p");
        p.className = "ai-paragraph";
        renderInlineText(p, paragraph.join(" "));
        parent.appendChild(p);
        paragraph = [];
    };
    const closeList = () => { list = null; listType = ""; };
    const flushCode = () => {
        const card = document.createElement("div");
        card.className = "ai-code-card";
        const header = addTextElement(card, "div", codeLanguage || "CODE", "ai-code-header");
        const pre = document.createElement("pre");
        const code = document.createElement("code");
        code.textContent = codeLines.join("\n");
        pre.appendChild(code);
        card.appendChild(pre);
        parent.appendChild(card);
        codeLines = [];
        codeLanguage = "";
    };

    lines.forEach(raw => {
        const line = raw.trim();
        if (line.startsWith("```")) {
            flushParagraph(); closeList();
            if (!inCode) { inCode = true; codeLanguage = line.slice(3).trim(); codeLines = []; }
            else { inCode = false; flushCode(); }
            return;
        }
        if (inCode) { codeLines.push(raw); return; }
        if (!line) { flushParagraph(); closeList(); return; }
        if (/^---+$/.test(line)) {
            flushParagraph(); closeList();
            parent.appendChild(document.createElement("hr"));
            return;
        }
        const heading = line.match(/^(#{1,4})\s+(.+)$/);
        if (heading) {
            flushParagraph(); closeList();
            const element = document.createElement(heading[1].length <= 2 ? "h3" : "h4");
            element.className = "ai-section-heading";
            renderInlineText(element, heading[2]);
            parent.appendChild(element);
            return;
        }
        const item = line.match(/^(?:([-*])\s+|(\d+)[.)]\s+)(.+)$/);
        if (item) {
            flushParagraph();
            const nextType = item[2] ? "ol" : "ul";
            if (!list || listType !== nextType) {
                closeList();
                list = document.createElement(nextType);
                list.className = "ai-list";
                listType = nextType;
                parent.appendChild(list);
            }
            const li = document.createElement("li");
            renderInlineText(li, item[3]);
            list.appendChild(li);
            return;
        }
        closeList();
        paragraph.push(line);
    });
    flushParagraph();
    if (inCode && codeLines.length) flushCode();
}

function renderCodeComparison(parent, before, after) {
    if (!before && !after) return;
    const comparison = document.createElement("div");
    comparison.className = "ai-code-comparison";
    [["Observed markup", before, "before"], ["Suggested replacement", after, "after"]].forEach(([label, value, type]) => {
        if (!value) return;
        const panel = document.createElement("div");
        panel.className = `ai-comparison-panel ${type}`;
        addTextElement(panel, "h4", label);
        const pre = document.createElement("pre");
        const code = document.createElement("code");
        code.textContent = value;
        pre.appendChild(code);
        panel.appendChild(pre);
        comparison.appendChild(panel);
    });
    parent.appendChild(comparison);
}

// ---------------- AUTHENTICATION ----------------
function showLogin() {
    loginForm.hidden = false;
    signupForm.hidden = true;
    loginTab.classList.add("active");
    signupTab.classList.remove("active");
    authHeading.textContent = "Welcome Back";
    authDescription.textContent = "Sign in to access your accessibility dashboard.";
    authMessage.textContent = "";
}

function showSignup() {
    loginForm.hidden = true;
    signupForm.hidden = false;
    signupTab.classList.add("active");
    loginTab.classList.remove("active");
    authHeading.textContent = "Create Account";
    authDescription.textContent = "Register to start analyzing website accessibility.";
    authMessage.textContent = "";
}

function showDashboard(name) {
    authSection.hidden = true;
    authSection.style.display = "none";
    appShell.hidden = false;
    appShell.style.display = "block";
    $("user-name").textContent = name || "User";
}

function showAuthentication() {
    appShell.hidden = true;
    appShell.style.display = "none";
    authSection.hidden = false;
    authSection.style.display = "flex";
    currentScan = null;
    showLogin();
}

loginTab.addEventListener("click", showLogin);
signupTab.addEventListener("click", showSignup);

signupForm.addEventListener("submit", async event => {
    event.preventDefault();
    const name = $("signup-name").value.trim();
    const email = $("signup-email").value.trim();
    const password = $("signup-password").value;
    authMessage.textContent = "Creating your account...";
    try {
        const data = await apiRequest("/api/register", {
            method: "POST", body: JSON.stringify({ name, email, password })
        });
        authMessage.textContent = data.message || "Registration successful. Please login.";
        signupForm.reset();
        window.setTimeout(showLogin, 900);
    } catch (error) { authMessage.textContent = error.message; }
});

loginForm.addEventListener("submit", async event => {
    event.preventDefault();
    const email = $("login-email").value.trim();
    const password = $("login-password").value;
    authMessage.textContent = "Checking login details...";
    try {
        const data = await apiRequest("/api/login", {
            method: "POST", body: JSON.stringify({ email, password })
        });
        loginForm.reset();
        showDashboard(data.user?.name || email);
        authMessage.textContent = "";
        loadHistory();
    } catch (error) { authMessage.textContent = error.message; }
});

$("logout-button").addEventListener("click", async () => {
    try {
        await apiRequest("/api/logout", { method: "POST" });
        resetResults();
        showAuthentication();
    } catch (error) { alert("Logout failed: " + error.message); }
});

async function checkSession() {
    try {
        const data = await apiRequest("/api/me");
        if (data.authenticated) {
            showDashboard(data.user?.name || data.name || "User");
            loadHistory();
        } else showAuthentication();
    } catch { showAuthentication(); }
}

// ---------------- SCAN DASHBOARD ----------------
function resetMetrics() {
    ["axe-violations", "custom-findings", "incomplete-checks", "inapplicable-checks"].forEach(id => {
        if ($(id)) $(id).textContent = "--";
    });
    $("severity-breakdown").textContent = "Severity data will appear after a scan.";
    $("score-disclaimer").textContent = "The score is an application-generated estimate, not an official WCAG score.";
}

function resetResults() {
    currentScan = null;
    $("accessibility-score").textContent = "--";
    $("score-status").textContent = "Awaiting scan";
    $("total-issues").textContent = "--";
    $("critical-issues").textContent = "--";
    $("passed-checks").textContent = "--";
    $("issues-container").textContent = "Your scan results will appear here.";
    aiResults.textContent = "AI explanations and suggested fixes will appear here.";
    $("explain-button").disabled = true;
    $("fix-button").disabled = true;
    $("report-button").disabled = true;
    $("comparison-container").hidden = true;
    resetMetrics();
}

function renderSeverityBreakdown(summary = {}) {
    const container = $("severity-breakdown");
    container.innerHTML = "";
    const entries = [
        ["Critical", "critical", "#ff627c"],
        ["Serious", "serious", "#ff9b63"],
        ["Moderate", "moderate", "#f3c969"],
        ["Minor", "minor", "#62c8e8"],
        ["Unknown", "unknown", "#9aa5bd"]
    ];
    const max = Math.max(1, ...entries.map(([, key]) => Number(summary[key] || 0)));
    entries.forEach(([label, key, color]) => {
        const row = document.createElement("div");
        row.className = "severity-row";
        addTextElement(row, "span", label, "severity-label");
        const track = document.createElement("div");
        track.className = "severity-track";
        const fill = document.createElement("div");
        fill.className = "severity-fill";
        fill.style.width = `${(Number(summary[key] || 0) / max) * 100}%`;
        fill.style.background = color;
        track.appendChild(fill);
        row.appendChild(track);
        addTextElement(row, "strong", Number(summary[key] || 0));
        container.appendChild(row);
    });
}

function displayMetrics(data) {
    $("axe-violations").textContent = data.axe_violations ?? 0;
    $("custom-findings").textContent = data.custom_issues ?? 0;
    $("incomplete-checks").textContent = data.incomplete_checks ?? 0;
    $("inapplicable-checks").textContent = data.inapplicable_checks ?? 0;
    $("score-disclaimer").textContent = data.score_disclaimer || "Heuristic estimate; not an official WCAG score.";
    renderSeverityBreakdown(data.severity_summary || {});
}

function displayIssues(issues) {
    const container = $("issues-container");
    container.innerHTML = "";
    if (!Array.isArray(issues) || !issues.length) {
        addTextElement(container, "p", "No accessibility issues were returned.");
        return;
    }
    issues.forEach((issue, index) => {
        const card = document.createElement("article");
        card.className = "issue-card";
        const top = document.createElement("div");
        top.className = "issue-card-top";
        addTextElement(top, "h3", `${index + 1}. ${issue.title || issue.id || "Accessibility issue"}`);
        addTextElement(top, "span", (issue.severity || "unknown").toUpperCase(), `severity severity-${issue.severity || "unknown"}`);
        card.appendChild(top);
        addTextElement(card, "p", issue.description || "No description available.");
        const criteria = Array.isArray(issue.wcag_reference) ? issue.wcag_reference.join(", ") : issue.wcag_reference;
        addTextElement(card, "p", `WCAG: ${criteria || "Requires review"} | Level: ${issue.wcag_level || "Not determined"}`);
        addTextElement(card, "p", `Mapping confidence: ${issue.wcag_confidence || "Requires review"} | Source: ${issue.source || "axe-core"}`, "issue-meta");
        if (issue.recommendation && /^https?:\/\//i.test(issue.recommendation)) {
            const link = document.createElement("a");
            link.href = issue.recommendation;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = "Open rule guidance";
            link.className = "issue-guidance-link";
            card.appendChild(link);
        } else if (issue.recommendation) {
            addTextElement(card, "p", `Recommendation: ${issue.recommendation}`);
        }
        addTextElement(card, "p", `Affected elements: ${issue.affected_elements ?? (issue.elements || []).length ?? 0}`, "issue-meta");
        container.appendChild(card);
    });
}

scanButton.addEventListener("click", async () => {
    let url = $("website-url").value.trim();
    if (!url) { scanMessage.textContent = "Please enter a website URL."; return; }
    if (!/^https?:\/\//i.test(url)) url = `https://${url}`;
    try {
        const parsed = new URL(url);
        if (!["http:", "https:"].includes(parsed.protocol)) throw new Error("Use an HTTP or HTTPS website URL.");
        url = parsed.href;
    } catch (error) { scanMessage.textContent = error.message || "Please enter a valid website URL."; return; }

    resetResults();
    scanButton.disabled = true;
    scanButton.textContent = "Scanning...";
    scanMessage.textContent = "Running axe-core and custom accessibility checks. Please wait...";
    try {
        const data = await apiRequest("/api/scan", { method: "POST", body: JSON.stringify({ url }) });
        currentScan = data;
        $("website-url").value = data.url || url;
        $("accessibility-score").textContent = data.score ?? "--";
        $("score-status").textContent = data.status ?? "Completed";
        $("total-issues").textContent = data.total_issues ?? 0;
        $("critical-issues").textContent = data.severity_summary?.critical ?? 0;
        $("passed-checks").textContent = data.passed_checks ?? "--";
        displayMetrics(data);
        displayIssues(data.issues || []);
        aiResults.textContent = "Scan completed. Choose an AI assistance option to continue.";
        $("explain-button").disabled = false;
        $("fix-button").disabled = false;
        $("report-button").disabled = false;
        scanMessage.textContent = "Accessibility scan completed successfully.";
        $("results").scrollIntoView({ behavior: "smooth", block: "start" });
        loadHistory();
    } catch (error) {
        scanMessage.textContent = "Scan failed: " + error.message;
    } finally {
        scanButton.disabled = false;
        scanButton.textContent = "Scan Website";
    }
});

// ---------------- AI RESULTS ----------------
function displayAIResults(title, results, resultField) {
    aiResults.innerHTML = "";
    addTextElement(aiResults, "h3", title, "ai-result-heading");
    if (!Array.isArray(results) || !results.length) {
        addTextElement(aiResults, "p", "No AI results were returned.");
        return;
    }
    results.forEach((item, index) => {
        const card = document.createElement("article");
        card.className = "ai-insight-card";
        const header = document.createElement("div");
        header.className = "ai-insight-header";
        addTextElement(header, "h3", `${index + 1}. ${item.title || item.issue_id || "Accessibility finding"}`);
        addTextElement(header, "span", (item.status || "generated").replaceAll("_", " "), `ai-status ai-status-${item.status || "success"}`);
        card.appendChild(header);
        const body = document.createElement("div");
        body.className = "ai-insight-content";
        if (item[resultField]) renderAIContent(body, item[resultField]);
        else addTextElement(body, "p", item.message || "AI could not generate content for this finding.");
        if (item.code_comparison_available || item.incorrect_html || item.corrected_html) {
            addTextElement(body, "h4", "Before / After Code Comparison", "ai-section-heading");
            renderCodeComparison(body, item.incorrect_html, item.corrected_html);
        }
        if (item.testing_note) addTextElement(body, "p", `Verification: ${item.testing_note}`, "ai-verification-note");
        card.appendChild(body);
        aiResults.appendChild(card);
    });
}

$("explain-button").addEventListener("click", async function() {
    if (!currentScan?.issues?.length) { aiResults.textContent = "Please complete a website scan first."; return; }
    const button = this;
    setButton(button, "AI is analyzing...", true);
    aiResults.textContent = "Gemini AI is preparing issue-specific explanations...";
    try {
        const data = await apiRequest("/api/ai-explain", {
            method: "POST", body: JSON.stringify({ issues: currentScan.issues })
        });
        currentScan.ai_explanations = data.explanations || [];
        const byId = new Map(currentScan.ai_explanations.map(item => [item.issue_id, item]));
        currentScan.issues = currentScan.issues.map(issue => ({
            ...issue,
            ai_explanation: byId.get(issue.id)?.ai_explanation || issue.ai_explanation
        }));
        displayAIResults("AI Accessibility Explanations", currentScan.ai_explanations, "ai_explanation");
    } catch (error) { aiResults.textContent = "AI explanation failed: " + error.message; }
    finally { setButton(button, "✦ Explain Issues with AI", false); }
});

$("fix-button").addEventListener("click", async function() {
    if (!currentScan?.issues?.length) { aiResults.textContent = "Please complete a website scan first."; return; }
    const button = this;
    setButton(button, "Generating fixes...", true);
    aiResults.textContent = "Gemini AI is generating reviewable code suggestions...";
    try {
        const data = await apiRequest("/api/generate-fixes", {
            method: "POST", body: JSON.stringify({ issues: currentScan.issues })
        });
        currentScan.ai_fixes = data.fixes || [];
        const byId = new Map(currentScan.ai_fixes.map(item => [item.issue_id, item]));
        currentScan.issues = currentScan.issues.map(issue => ({ ...issue, ...(byId.get(issue.id) || {}) }));
        displayAIResults("AI Suggested Code Fixes", currentScan.ai_fixes, "suggested_fix");
    } catch (error) { aiResults.textContent = "Code fix generation failed: " + error.message; }
    finally { setButton(button, "⌘ Generate Code Fixes", false); }
});

// ---------------- PDF REPORT ----------------
$("report-button").addEventListener("click", async function() {
    if (!currentScan) { aiResults.textContent = "Please complete a website scan first."; return; }
    const button = this;
    setButton(button, "Generating PDF...", true);
    try {
        const response = await fetch(`${API_URL}/api/report/download`, {
            method: "POST", credentials: "include",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(currentScan)
        });
        if (!response.ok) {
            let message = "PDF download failed.";
            try { const errorData = await response.json(); message = errorData.error || message; } catch {}
            throw new Error(message);
        }
        const blob = await response.blob();
        if (!blob.size || blob.type !== "application/pdf") throw new Error("The server did not return a valid PDF file.");
        const objectURL = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = objectURL;
        link.download = "AccessAble_AI_Report.pdf";
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(objectURL), 1500);
        aiResults.textContent = "Your accessibility audit report has been generated and downloaded.";
    } catch (error) { aiResults.textContent = "PDF download failed: " + error.message; }
    finally { setButton(button, "↓ Generate PDF Report", false); }
});

// ---------------- HISTORY AND SCAN COMPARISON ----------------
async function compareScans(url) {
    const panel = $("comparison-container");
    panel.hidden = false;
    panel.innerHTML = "";
    addTextElement(panel, "h3", "Comparing your latest scans...");
    try {
        const data = await apiRequest("/api/compare", {
            method: "POST", body: JSON.stringify({ url })
        });
        panel.innerHTML = "";
        addTextElement(panel, "h3", "Scan-to-Scan Progress");
        addTextElement(panel, "p", data.website_url, "comparison-url");
        const grid = document.createElement("div");
        grid.className = "comparison-grid";
        const previous = document.createElement("div");
        previous.className = "comparison-stat";
        addTextElement(previous, "span", "Previous scan");
        addTextElement(previous, "strong", `${data.previous_scan.accessibility_score}/100`);
        addTextElement(previous, "small", `${data.previous_scan.total_issues} findings · ${data.previous_scan.scan_date}`);
        const latest = document.createElement("div");
        latest.className = "comparison-stat current";
        addTextElement(latest, "span", "Latest scan");
        addTextElement(latest, "strong", `${data.latest_scan.accessibility_score}/100`);
        addTextElement(latest, "small", `${data.latest_scan.total_issues} findings · ${data.latest_scan.scan_date}`);
        grid.append(previous, latest);
        panel.appendChild(grid);
        const scoreChange = Number(data.score_difference || 0);
        const issueChange = Number(data.issue_difference || 0);
        addTextElement(panel, "p", `Score change: ${scoreChange > 0 ? "+" : ""}${scoreChange} points (${data.score_status}).`);
        addTextElement(panel, "p", `Issue change: ${issueChange > 0 ? issueChange + " fewer" : issueChange < 0 ? Math.abs(issueChange) + " more" : "no change in"} findings (${data.issue_status}).`);
        addTextElement(panel, "p", "Comparison uses the application's heuristic score and issue count; it is not a WCAG certification.", "comparison-note");
    } catch (error) {
        panel.innerHTML = "";
        addTextElement(panel, "p", error.message);
    }
    panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function loadHistory() {
    const container = $("history-container");
    try {
        const data = await apiRequest("/api/history");
        const records = Array.isArray(data.history) ? data.history : [];
        container.innerHTML = "";
        if (!records.length) {
            const empty = document.createElement("div");
            empty.className = "empty-state";
            addTextElement(empty, "p", "No previous scans found for this account.");
            container.appendChild(empty);
            return;
        }
        records.forEach(record => {
            const card = document.createElement("article");
            card.className = "history-card";
            const top = document.createElement("div");
            top.className = "history-card-top";
            addTextElement(top, "h3", record.website_url || "Website");
            addTextElement(top, "span", `${record.accessibility_score ?? "--"}/100`, "history-score");
            card.appendChild(top);
            addTextElement(card, "p", `Total issues: ${record.total_issues ?? "--"}`);
            addTextElement(card, "p", `Scan date: ${record.scan_date || "--"}`);
            const compare = document.createElement("button");
            compare.type = "button";
            compare.className = "compare-button";
            compare.textContent = "Compare latest scans";
            compare.addEventListener("click", () => compareScans(record.website_url));
            card.appendChild(compare);
            container.appendChild(card);
        });
    } catch (error) {
        container.textContent = "Unable to load scan history: " + error.message;
    }
}

$("history-button").addEventListener("click", loadHistory);
checkSession();
