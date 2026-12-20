/* ShodhRadar front-end. Reads data/jobs.json (refreshed daily by the robot). */
(function () {
  const S = window.SITE || {};
  const $ = (s, r = document) => r.querySelector(s);
  const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  /* ---------- shared header / footer ---------- */
  const LOGO = `<svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true"><circle cx="17" cy="17" r="16" fill="#0f766e"/><circle cx="17" cy="17" r="10.5" fill="none" stroke="#5eead4" stroke-width="1.6" opacity=".7"/><circle cx="17" cy="17" r="5" fill="none" stroke="#99f6e4" stroke-width="1.6"/><path d="M17 17 L28 9" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/><circle cx="24" cy="21.5" r="2.3" fill="#f59e0b"/></svg>`;
  function chrome() {
    const page = document.body.dataset.page || "home";
    const nav = [["home", "index.html", "Vacancies"], ["alerts", "alerts.html", "Job alerts"], ["advertise", "advertise.html", "Advertise"], ["about", "about.html", "About"]];
    const tg = S.telegramUrl ? `<a href="${esc(S.telegramUrl)}" target="_blank" rel="noopener">📢 Join our Telegram for daily alerts →</a>` : "";
    const h = document.createElement("div");
    h.innerHTML = `
      <div class="topbar"><div class="wrap"><span>Collected daily from official institute websites — always verify on the official notice.</span>${tg}</div></div>
      <header class="site"><div class="wrap">
        <a class="logo" href="index.html">${LOGO}<span>${esc(S.name)}<small>${esc(S.tagline)}</small></span></a>
        <nav class="main">${nav.map(([k, u, t]) => `<a href="${u}" class="${k === page ? "on" : ""}">${t}</a>`).join("")}
          ${S.telegramUrl ? `<a class="cta" href="${esc(S.telegramUrl)}" target="_blank" rel="noopener">Get alerts</a>` : ""}</nav>
      </div></header>`;
    document.body.prepend(...h.children);
    const f = document.createElement("footer");
    f.className = "site";
    f.innerHTML = `<div class="wrap">
        <div><div class="logo" style="color:#fff">${LOGO}<span>${esc(S.name)}</span></div>
          <p>JRF, SRF, project, research associate, postdoc and PhD notices from institutes across India, plus international positions and fellowships.</p></div>
        <div><b>Explore</b><a href="index.html">All vacancies</a><a href="alerts.html">Premium alerts</a><a href="feed.xml">RSS feed</a></div>
        <div><b>About</b><a href="about.html">About & contact</a><a href="advertise.html">Advertise / sponsor</a><a href="privacy.html">Privacy policy</a><a href="about.html#disclaimer">Disclaimer</a></div>
        <div class="fine">© ${new Date().getFullYear()} ${esc(S.name)}. We are not a recruiting agency and are not affiliated with any institute. Every listing links to the official notice; dates shown are read automatically and may be wrong — always check the official advertisement.</div>
      </div>`;
    document.body.append(f);
  }

  /* ---------- AdSense ---------- */
  function ads() {
    const slots = document.querySelectorAll(".ad[data-slot]:not([data-filled])");
    if (!S.adsenseClient) return;
    if (!window.__adsLoaded) {
      window.__adsLoaded = true;
      const sc = document.createElement("script");
      sc.async = true; sc.crossOrigin = "anonymous";
      sc.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" + S.adsenseClient;
      document.head.append(sc);
    }
    slots.forEach((el) => {
      el.dataset.filled = "1";
      const id = (S.adSlots || {})[el.dataset.slot];
      el.innerHTML = `<ins class="adsbygoogle" data-ad-client="${esc(S.adsenseClient)}" ${id ? `data-ad-slot="${esc(id)}"` : ""} data-ad-format="auto" data-full-width-responsive="true"></ins>`;
      el.style.border = "0"; el.style.background = "transparent";
      try { (window.adsbygoogle = window.adsbygoogle || []).push({}); } catch (e) {}
    });
  }
  function analytics() {
    if (!S.analyticsId) return;
    const sc = document.createElement("script");
    sc.async = true; sc.src = "https://www.googletagmanager.com/gtag/js?id=" + S.analyticsId;
    document.head.append(sc);
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { dataLayer.push(arguments); };
    gtag("js", new Date()); gtag("config", S.analyticsId);
  }

  /* ---------- listings page ---------- */
  const CAT_CLASS = { "PhD Admission": "cat-phd", "JRF / SRF": "cat-jrf", "Research Associate": "cat-ra", "Postdoc": "cat-post", "Project Staff": "cat-proj" };
  const PAGE = 25;
  let ALL = [], VIEW = [], shown = PAGE, today = new Date().toISOString().slice(0, 10), REGION = "India";
  const regionOf = (j) => j.region || "India";
  const locOf = (j) => (regionOf(j) === "India" ? j.state : j.country) || "";

  function daysBetween(a, b) { return Math.round((new Date(b) - new Date(a)) / 86400000); }
  function fmt(d) { return d ? new Date(d + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : ""; }

  function fellowCard(j) {
    let status;
    if (j.rolling) status = `<span class="tag roll">Open all year</span>`;
    else if (j.last_date && j.last_date >= today && (!j.open_date || j.open_date <= today)) status = `<span class="tag open">Call open</span>`;
    else if (j.open_date && j.open_date > today) status = `<span class="tag upd">Opens ${fmt(j.open_date)}</span>`;
    else status = `<span class="tag closed">Check current call</span>`;
    const left = j.last_date && j.last_date >= today ? daysBetween(today, j.last_date) : null;
    return `<article class="job">
      <div class="top">${status}<span class="tag ${CAT_CLASS[j.category] || ""}">${esc(j.category)}</span><span class="tag">${esc(j.subject)}</span></div>
      <h3>${esc(j.title)}</h3>
      <div class="meta"><span>🏛 <b>${esc(j.institute)}</b></span><span>📍 ${esc(j.country)}</span>
        ${left !== null ? `<span class="deadline ${left <= 7 ? "soon" : ""}">⏳ Last date ${fmt(j.last_date)} (${left} days left)</span>` : ""}</div>
      <p class="summary">${esc(j.summary)}</p>
      <p class="summary"><b>When:</b> ${esc(j.window)}</p>
      <div class="actions"><a class="btn primary" href="${esc(j.link)}" target="_blank" rel="noopener nofollow">Official page ↗</a></div>
    </article>`;
  }

  function card(j) {
    if (regionOf(j) === "Fellowships") return fellowCard(j);
    const isNew = daysBetween(j.first_seen, today) <= 1;
    const left = j.last_date ? daysBetween(today, j.last_date) : null;
    const share = encodeURIComponent(`${j.title} — ${j.institute}\nOfficial link: ${j.link}\nMore: ${location.origin}${location.pathname}`);
    return `<article class="job ${j.sponsored ? "sponsored" : ""}">
      <div class="top">
        ${j.sponsored ? `<span class="tag spon">Featured</span>` : ""}
        ${isNew ? `<span class="tag new">NEW</span>` : ""}
        <span class="tag ${CAT_CLASS[j.category] || ""}">${esc(j.category)}</span>
        <span class="tag">${esc(j.subject)}</span>
        ${j.walk_in ? `<span class="tag walk">Walk-in</span>` : ""}
        ${j.is_update ? `<span class="tag upd">Result / update</span>` : ""}
      </div>
      <h3>${esc(j.title)}</h3>
      <div class="meta">
        <span>🏛 <b>${esc(j.institute)}</b></span>
        ${regionOf(j) === "India" ? (j.state ? `<span>📍 ${esc(j.city ? j.city + ", " : "")}${esc(j.state)}</span>` : "") : (j.country ? `<span>📍 ${esc(j.country)}</span>` : "")}
        ${j.via && j.via !== j.institute ? `<span>via ${esc(j.via)}</span>` : ""}
        <span>🗓 Found ${fmt(j.first_seen)}</span>
        ${j.last_date ? `<span class="deadline ${left <= 5 ? "soon" : ""}">⏳ Last date ~ ${fmt(j.last_date)}${left >= 0 ? ` (${left} day${left === 1 ? "" : "s"} left)` : ""}</span>` : ""}
      </div>
      <div class="actions">
        <a class="btn primary" href="${esc(j.link)}" target="_blank" rel="noopener nofollow">Official notice ↗</a>
        <a class="btn" href="${esc(j.source_page)}" target="_blank" rel="noopener nofollow">Institute page</a>
        <a class="btn wa" href="https://wa.me/?text=${share}" target="_blank" rel="noopener">Share</a>
      </div>
    </article>`;
  }

  function options(sel, values, label) {
    const el = $(sel); if (!el) return;
    const counts = {};
    values.forEach((v) => v && (counts[v] = (counts[v] || 0) + 1));
    el.innerHTML = `<option value="">${label}</option>` + Object.keys(counts).sort().map((v) => `<option value="${esc(v)}">${esc(v)} (${counts[v]})</option>`).join("");
  }

  function buildFilters() {
    const sub = ALL.filter((j) => regionOf(j) === REGION);
    const keep = (sel) => $(sel).value;
    const saved = { cat: keep("#f-cat"), sub: keep("#f-sub"), org: keep("#f-org"), loc: keep("#f-state") };
    options("#f-cat", sub.map((j) => j.category), REGION === "Fellowships" ? "All levels" : "All position types");
    options("#f-sub", sub.map((j) => j.subject), "All subjects");
    options("#f-org", sub.map((j) => j.org_type), "All institute types");
    options("#f-state", sub.map(locOf), REGION === "India" ? "All states" : "All countries");
    $("#loc-label").textContent = REGION === "India" ? "State" : "Country";
    $("#f-org").disabled = REGION === "Fellowships";
    [["#f-cat", saved.cat], ["#f-sub", saved.sub], ["#f-org", saved.org], ["#f-state", saved.loc]].forEach(([s, v]) => { if ([...$(s).options].some((o) => o.value === v)) $(s).value = v; });
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("on", t.dataset.region === REGION));
  }

  function apply() {
    const q = ($("#q").value || "").toLowerCase().trim().split(/\s+/).filter(Boolean);
    const f = { category: $("#f-cat").value, subject: $("#f-sub").value, org_type: REGION === "Fellowships" ? "" : $("#f-org").value };
    const loc = $("#f-state").value;
    const open = $("#f-open").checked, hideUpd = $("#f-upd").checked, newOnly = $("#f-new").checked;
    VIEW = ALL.filter((j) => {
      if (regionOf(j) !== REGION) return false;
      for (const k in f) if (f[k] && j[k] !== f[k]) return false;
      if (loc && locOf(j) !== loc) return false;
      if (open && j.last_date && j.last_date < today) return false;
      if (hideUpd && j.is_update) return false;
      if (newOnly && (!j.first_seen || daysBetween(j.first_seen, today) > 1)) return false;
      if (q.length) { const hay = `${j.title} ${j.institute} ${j.subject} ${j.category} ${j.state || ""} ${j.city || ""} ${j.country || ""} ${j.summary || ""}`.toLowerCase(); if (!q.every((w) => hay.includes(w))) return false; }
      return true;
    });
    const sort = $("#sort").value;
    VIEW.sort((a, b) => (b.sponsored ? 1 : 0) - (a.sponsored ? 1 : 0) ||
      (sort === "deadline" ? (a.last_date || "9999").localeCompare(b.last_date || "9999") : (b.first_seen || "").localeCompare(a.first_seen || "")));
    document.querySelectorAll(".chip[data-cat]").forEach((c) => c.classList.toggle("on", c.dataset.cat === f.category));
    shown = PAGE; render();
    const params = new URLSearchParams();
    if (REGION !== "India") params.set("region", REGION);
    if (loc) params.set("loc", loc);
    if ($("#q").value) params.set("q", $("#q").value);
    Object.entries(f).forEach(([k, v]) => v && params.set(k, v));
    history.replaceState(null, "", params.toString() ? "?" + params : location.pathname);
  }

  function render() {
    $("#count").textContent = REGION === "Fellowships" ? `${VIEW.length} fellowship${VIEW.length === 1 ? "" : "s"}` : `${VIEW.length} ${REGION === "International" ? "international " : ""}vacanc${VIEW.length === 1 ? "y" : "ies"}`;
    if (!ALL.filter((j) => regionOf(j) === REGION).length) { $("#list").innerHTML = `<div class="empty panel"><b>Vacancies are being collected.</b><br>The first daily update hasn't run yet — check back shortly.</div>`; $("#more").hidden = true; return; }
    if (!VIEW.length) { $("#list").innerHTML = `<div class="empty panel"><b>No vacancies match these filters.</b><br>Try removing a filter, or join our Telegram channel to get new ones as they appear.</div>`; $("#more").hidden = true; return; }
    let html = "";
    VIEW.slice(0, shown).forEach((j, i) => { html += card(j); if (i === 4 || i === 14) html += `<div class="ad" data-slot="feed">Advertisement</div>`; });
    $("#list").innerHTML = html;
    $("#more").hidden = shown >= VIEW.length;
    if (S.adsenseClient) ads();
  }

  async function home() {
    let data;
    try { data = await (await fetch("data/jobs.json?v=" + Date.now())).json(); }
    catch (e) { $("#list").innerHTML = `<div class="empty panel">Could not load vacancies right now. Please refresh.</div>`; return; }
    ALL = data.jobs || [];
    try {
      const fd = await (await fetch("data/fellowships.json?v=" + Date.now())).json();
      ALL = ALL.concat((fd.fellowships || []).map((x) => ({ ...x, region: "Fellowships", org_type: "Fellowship", source_page: x.link })));
    } catch (e) {}
    const jobsOnly = ALL.filter((j) => regionOf(j) !== "Fellowships");
    $("#s-total").textContent = jobsOnly.length.toLocaleString("en-IN");
    ["India", "International", "Fellowships"].forEach((r) => ($("#n-" + r).textContent = ALL.filter((j) => regionOf(j) === r).length));
    $("#s-new").textContent = jobsOnly.filter((j) => daysBetween(j.first_seen, today) <= 1).length;
    $("#s-inst").textContent = new Set(jobsOnly.map((j) => j.institute)).size;
    $("#s-upd").textContent = data.updated ? new Date(data.updated).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "—";
    const p = new URLSearchParams(location.search);
    if (["International", "Fellowships"].includes(p.get("region"))) REGION = p.get("region");
    buildFilters();
    $("#q").value = p.get("q") || "";
    [["category", "#f-cat"], ["subject", "#f-sub"], ["org_type", "#f-org"], ["loc", "#f-state"]].forEach(([k, s]) => p.get(k) && ($(s).value = p.get(k)));
    document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => { REGION = t.dataset.region; $("#f-cat").value = ""; $("#f-org").value = ""; $("#f-state").value = ""; buildFilters(); apply(); }));
    ["#f-cat", "#f-sub", "#f-org", "#f-state", "#f-open", "#f-upd", "#f-new", "#sort"].forEach((s) => $(s).addEventListener("change", apply));
    let t; $("#q").addEventListener("input", () => { clearTimeout(t); t = setTimeout(apply, 200); });
    $("#searchform").addEventListener("submit", (e) => { e.preventDefault(); apply(); });
    $("#reset").addEventListener("click", () => { $("#q").value = ""; ["#f-cat", "#f-sub", "#f-org", "#f-state"].forEach((s) => ($(s).value = "")); $("#f-new").checked = false; apply(); });
    document.querySelectorAll(".chip[data-cat]").forEach((c) => c.addEventListener("click", () => { $("#f-cat").value = $("#f-cat").value === c.dataset.cat ? "" : c.dataset.cat; apply(); }));
    $("#more").addEventListener("click", () => { shown += PAGE; render(); });
    apply();
  }

  function fillLinks() {
    document.querySelectorAll("[data-link]").forEach((el) => {
      const v = S[el.dataset.link];
      if (v) el.href = v; else el.hidden = true;
    });
    document.querySelectorAll("[data-text]").forEach((el) => { if (S[el.dataset.text]) el.textContent = S[el.dataset.text]; });
    document.querySelectorAll("[data-mail]").forEach((el) => { el.href = "mailto:" + S.contactEmail; el.textContent = el.textContent || S.contactEmail; });
  }

  chrome(); fillLinks(); analytics(); ads();
  if (document.body.dataset.page === "home") home();
})();
