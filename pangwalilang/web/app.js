const esc = (val) =>
  String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

async function apiGet(url, headers = {}) {
  const res = await fetch(url, { headers });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

async function apiPost(url, payload, headers = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

function setRoute(routeName) {
  const valid = ["home", "dictionary", "scripts", "dialects", "grammar", "heritage", "contribute", "research"];
  const target = valid.includes(routeName) ? routeName : "home";
  document.querySelectorAll(".view").forEach((el) => {
    el.classList.toggle("active", el.dataset.view === target);
  });
  document.querySelectorAll(".primary-nav a").forEach((a) => {
    a.classList.toggle("active", a.dataset.route === target);
  });
  const nav = document.getElementById("primary-nav");
  if (nav.classList.contains("open")) {
    nav.classList.remove("open");
    document.getElementById("nav-toggle").setAttribute("aria-expanded", "false");
  }
  document.getElementById("live-status").textContent = `Switched to ${target} section.`;
}

function initNavigation() {
  document.getElementById("nav-toggle").addEventListener("click", (e) => {
    const nav = document.getElementById("primary-nav");
    const open = nav.classList.toggle("open");
    e.currentTarget.setAttribute("aria-expanded", String(open));
  });
  window.addEventListener("hashchange", () => {
    setRoute((location.hash || "#home").slice(1));
  });
  setRoute((location.hash || "#home").slice(1));
}

async function loadHome() {
  const [dash, dict] = await Promise.all([
    apiGet("/api/research/dashboard"),
    apiGet("/api/dictionary?q="),
  ]);
  document.getElementById("snap-attested").textContent = dash.vocabulary.total_published_source_attested;
  document.getElementById("snap-native").textContent = dash.vocabulary.native_speaker_verified;

  const featured = dict.results.slice(0, 8);
  const wrap = document.getElementById("featured-vocab");
  wrap.innerHTML = featured
    .map(
      (e) => `
      <article class="card word-card" tabindex="0" data-entry-id="${esc(e.id)}">
        <div class="word-head">${esc(e.headword)}</div>
        <div class="muted">${esc(e.romanization)} · <em>${esc(e.part_of_speech)}</em></div>
        <p>${esc((e.meanings.english || []).join(", "))}</p>
        <span class="badge badge-warn">Published-Source Attested</span>
      </article>`
    )
    .join("");
  wrap.querySelectorAll("[data-entry-id]").forEach((card) => {
    card.addEventListener("click", () => {
      location.hash = "#dictionary";
      loadWordDetail(card.dataset.entryId);
    });
  });
}

async function loadCategories() {
  const data = await apiGet("/api/dictionary/categories");
  const select = document.getElementById("dict-category");
  select.innerHTML =
    `<option value="">All categories</option>` +
    data.categories
      .map((c) => `<option value="${esc(c.id)}">${esc(c.name)} (${data.counts[c.id] || 0})</option>`)
      .join("");
}

async function searchDictionary() {
  const params = new URLSearchParams({
    q: document.getElementById("dict-query").value,
    search_in: document.getElementById("dict-scope").value,
    category: document.getElementById("dict-category").value,
    part_of_speech: document.getElementById("dict-pos").value,
    dialect: document.getElementById("dict-dialect").value,
    exact: String(document.getElementById("dict-exact").checked),
  });
  const data = await apiGet(`/api/dictionary?${params.toString()}`);
  document.getElementById("dict-count").textContent = `Showing ${data.count} record(s)`;
  const list = document.getElementById("dict-results");
  if (!data.results.length) {
    list.innerHTML = `<div class="card"><p>No dictionary entries matched your filters.</p></div>`;
    return;
  }
  list.innerHTML = data.results
    .map(
      (e) => `
      <article class="card word-card" tabindex="0" data-id="${esc(e.id)}">
        <div class="word-head">${esc(e.headword)}</div>
        <div class="muted">${esc(e.romanization || "—")} · ${esc(e.part_of_speech)}</div>
        <p>${esc((e.meanings.english || []).join("; "))}</p>
        <div class="badge-row">
          <span class="badge">${esc(e.semantic_category)}</span>
          <span class="badge badge-warn">${e.native_speaker_verified ? "Native Verified" : "Published-Source Only"}</span>
        </div>
      </article>`
    )
    .join("");
  list.querySelectorAll("[data-id]").forEach((el) => {
    el.addEventListener("click", () => loadWordDetail(el.dataset.id));
    el.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        loadWordDetail(el.dataset.id);
      }
    });
  });
}

async function loadWordDetail(id) {
  const e = await apiGet(`/api/dictionary/${encodeURIComponent(id)}`);
  const panel = document.getElementById("dict-detail");
  panel.innerHTML = `
    <h2>${esc(e.headword)} <small class="muted">(${esc(e.id)})</small></h2>
    <div class="badge-row">
      <span class="badge">${esc(e.part_of_speech)}</span>
      <span class="badge">${esc(e.semantic_category)}</span>
      <span class="badge badge-warn">${e.native_speaker_verified ? "Native-Speaker Verified" : "Published-Source Attested (Pending Native Review)"}</span>
    </div>
    <table>
      <tr><th>Devanagari</th><td>${esc(e.devanagari || "Not attested")}</td></tr>
      <tr><th>Takri</th><td>${esc(e.takri || "Not attested")}</td></tr>
      <tr><th>Romanization</th><td>${esc(e.romanization || "Not attested")}</td></tr>
      <tr><th>IPA</th><td>${esc(e.ipa || "Not attested")}</td></tr>
      <tr><th>English</th><td>${esc((e.meanings.english || []).join("; ") || "—")}</td></tr>
      <tr><th>Hindi</th><td>${esc((e.meanings.hindi || []).join("; ") || "Not attested")}</td></tr>
      <tr><th>Urdu</th><td>${esc((e.meanings.urdu || []).join("; ") || "Not attested")}</td></tr>
      <tr><th>Variants</th><td>${esc((e.variants || []).join(", ") || "None recorded")}</td></tr>
      <tr><th>Dialect Tags</th><td>${esc((e.dialect || []).join(", "))}</td></tr>
      <tr><th>Sources</th><td>${esc((e.source || []).join(", "))}</td></tr>
      <tr><th>License</th><td>${esc(e.license)}</td></tr>
    </table>
    <p><strong>Definition:</strong> ${esc(e.definition || "—")}</p>
    <p><strong>Examples:</strong> ${e.examples && e.examples.length ? esc(e.examples.join(" | ")) : "None recorded yet"}</p>
    ${e.audit_notes ? `<p class="notice-banner">${esc(e.audit_notes)}</p>` : ""}
  `;
}

function initScriptAndTranslation() {
  document.getElementById("script-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const out = document.getElementById("script-output");
    try {
      const payload = {
        text: document.getElementById("script-input").value,
        target: document.getElementById("script-target").value,
        source: document.getElementById("script-source").value || null,
      };
      const res = await apiPost("/api/scripts/convert", payload);
      out.innerHTML = `
        <p><strong>Output:</strong> ${esc(res.output ?? "Unavailable (not fabricated)")}</p>
        <p class="muted">Method: <code>${esc(res.method)}</code> · Approximate: ${res.is_approximate} · Translation: ${res.is_translation}</p>
        <p>${esc(res.note)}</p>
        ${res.unsupported_characters && res.unsupported_characters.length ? `<p class="badge badge-warn">Unsupported chars preserved: ${esc(res.unsupported_characters.join(", "))}</p>` : ""}
        ${res.warnings && res.warnings.length ? `<ul class="clean-list">${res.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>` : ""}
      `;
    } catch (err) {
      out.innerHTML = `<p class="badge badge-warn">${esc(err.message)}</p>`;
    }
  });

  document.getElementById("trans-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const out = document.getElementById("trans-output");
    try {
      const params = new URLSearchParams({
        text: document.getElementById("trans-input").value,
        target: document.getElementById("trans-target").value,
        match_mode: document.getElementById("trans-mode").value,
      });
      const res = await apiGet(`/api/translation?${params.toString()}`);
      if (!res.found) {
        out.innerHTML = `<p><strong>Unavailable:</strong> ${esc(res.message)}</p><p class="muted">${esc(res.disclaimer)}</p>`;
        return;
      }
      out.innerHTML = `
        <p class="muted">Match type: <strong>${esc(res.match_type)}</strong> · ${esc(res.disclaimer)}</p>
        ${res.results
          .map(
            (r) => `<div class="card"><strong>${esc(r.translation)}</strong> <span class="badge">${esc(r.level)}</span><div class="muted">Source: ${esc((r.source || []).join(", "))} · Native verified: ${r.native_speaker_verified}</div></div>`
          )
          .join("")}
      `;
    } catch (err) {
      out.innerHTML = `<p class="badge badge-warn">${esc(err.message)}</p>`;
    }
  });
}

async function loadDialects() {
  const data = await apiGet("/api/dialects");
  document.getElementById("dialect-cards").innerHTML = data.dialects
    .map(
      (d) => `
      <article class="card">
        <h3>${esc(d.name)}</h3>
        <p class="muted">${esc(d.region)}</p>
        <p>${esc(d.linguistic_notes)}</p>
        <div class="badge-row">
          <span class="badge">${esc(d.boundary_certainty)}</span>
          <span class="badge badge-warn">Native Verified: ${d.native_speaker_verified}</span>
        </div>
      </article>`
    )
    .join("");

  document.getElementById("neighbor-langs").innerHTML = `
    <table>
      <tr><th>Language / Variety</th><th>Documented Affinity / Note</th></tr>
      ${data.related_languages
        .map(
          (n) => `<tr><td><strong>${esc(n.name)}</strong></td><td>${esc(n.lexical_similarity || n.relationship_note)}</td></tr>`
        )
        .join("")}
    </table>`;

  const compareFn = async () => {
    const word = document.getElementById("dialect-word").value;
    const res = await apiGet(`/api/dialects/compare?word=${encodeURIComponent(word)}`);
    const out = document.getElementById("dialect-compare-output");
    out.innerHTML = `
      <p><strong>General Pangwali Matches:</strong> ${res.general_pangwali_matches.length} · <strong>Dialect-Specific Evidence Found:</strong> ${res.has_dialect_specific_evidence}</p>
      <p class="muted">Dialects without specific recorded evidence: ${esc(res.missing_dialects.join(", ") || "None")}</p>
      <table>
        <tr><th>Dialect</th><th>Specific Evidence</th><th>Details</th></tr>
        ${Object.entries(res.by_dialect)
          .map(
            ([id, info]) => `<tr><td>${esc(info.dialect_name)}</td><td>${info.has_dialect_specific_evidence ? "Yes" : "None recorded yet"}</td><td>${info.regional_field_items.length} field item(s), ${info.pronunciation_evidence.length} audio record(s)</td></tr>`
          )
          .join("")}
      </table>
      <p class="muted">${esc(res.note)}</p>
    `;
  };
  document.getElementById("dialect-compare-form").addEventListener("submit", (e) => {
    e.preventDefault();
    compareFn();
  });
  compareFn();
}

async function loadGrammar() {
  const data = await apiGet("/api/grammar");
  document.getElementById("grammar-rules-list").innerHTML = data.rules
    .map(
      (r) => `
      <article class="card">
        <div class="badge-row">
          <span class="badge">${esc(r.domain)}</span>
          <span class="badge badge-warn">${esc(r.completeness)}</span>
        </div>
        <h3>${esc(r.topic)}</h3>
        <p>${esc(r.summary)}</p>
        ${r.examples && r.examples.length ? `<p class="muted"><strong>Examples:</strong> ${r.examples.map((ex) => `${esc(ex.pangwali)} (${esc(ex.romanization)})`).join("; ")}</p>` : `<p class="muted">No full sentence examples verified yet.</p>`}
        <p class="muted">Sources: ${esc((r.source || []).join(", "))}</p>
      </article>`
    )
    .join("");

  const analyzeFn = async () => {
    const sent = document.getElementById("grammar-sentence").value;
    const res = await apiPost("/api/grammar/analyze", { sentence: sent });
    document.getElementById("grammar-analyze-output").innerHTML = `
      <p>Tokens: <strong>${res.token_count}</strong> · Attested matches: <strong>${res.attested_token_count}</strong></p>
      <table>
        <tr><th>Token</th><th>Dictionary Match</th><th>Attested Case Marker</th></tr>
        ${res.tokens
          .map(
            (t) => `<tr><td>${esc(t.token)}</td><td>${t.known_in_dictionary ? esc(t.dictionary_matches.map((m) => `${m.part_of_speech}: ${(m.english || []).join("/")}`).join("; ")) : "Unattested"}</td><td>${t.case_marker ? esc(t.case_marker.case) : "—"}</td></tr>`
          )
          .join("")}
      </table>`;
  };
  document.getElementById("grammar-analyze-form").addEventListener("submit", (e) => {
    e.preventDefault();
    analyzeFn();
  });
  analyzeFn();
}

let heritageData = null;
function renderHeritageTab(tab) {
  const host = document.getElementById("heritage-content");
  if (!heritageData) return;
  if (tab === "books") {
    host.innerHTML = `<div class="card-grid cols-2">${heritageData.books
      .map(
        (b) => `
        <article class="card">
          <h3>${esc(b.title)}</h3>
          <p class="muted">${esc(b.author_or_storyteller)} · ${esc(b.completeness)}</p>
          <span class="badge ${b.has_local_text ? "" : "badge-warn"}">${b.has_local_text ? "Local Verified Excerpt Available" : "Metadata Reference Only"}</span>
          ${b.has_local_text ? `<div class="btn-row"><button class="btn btn-secondary" data-read-book="${esc(b.book_id)}">Read Excerpt</button></div><div id="book-reader-${esc(b.book_id)}"></div>` : ""}
        </article>`
      )
      .join("")}</div>`;
    host.querySelectorAll("[data-read-book]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const book = await apiGet(`/api/literature/books/${encodeURIComponent(btn.dataset.readBook)}`);
        const verses = book.content.chapters[0].sections[0].pages[0].paragraphs[0].verses;
        document.getElementById(`book-reader-${btn.dataset.readBook}`).innerHTML = `
          <div class="result-box">
            <p class="muted">SHA-256 checksum valid: <strong>${book.checksum_valid}</strong></p>
            ${verses.map((v) => `<p><strong>${esc(v.pangwali_text)}</strong><br/><span class="muted">${esc(v.transliteration)} — ${esc(v.english_translation)}</span></p>`).join("")}
          </div>`;
      });
    });
  } else if (tab === "works") {
    host.innerHTML = `<div class="card-grid cols-2">${heritageData.works
      .map((w) => `<article class="card"><h3>${esc(w.title)}</h3><p>${esc(w.english_translation)}</p><span class="badge">${esc(w.work_type)} · ${esc(w.completeness)}</span></article>`)
      .join("")}</div>`;
  } else if (tab === "songs") {
    host.innerHTML = `
      <div class="card-grid cols-2">${heritageData.traditions
        .map((t) => `<article class="card"><h3>${esc(t.name)}</h3><p>${esc(t.context)}</p><span class="badge">Musical Tradition</span></article>`)
        .join("")}</div>
      <div class="card section-block">
        <h3>Cataloged Songs (Metadata Only — No Fabricated Lyrics)</h3>
        <table>
          <tr><th>Title</th><th>Performer</th><th>Category</th><th>Lyrics Status</th></tr>
          ${heritageData.songs.map((s) => `<tr><td>${esc(s.original_title)}</td><td>${esc(s.performer_or_contributor)}</td><td>${esc(s.song_category)}</td><td>${esc(s.recording_metadata.lyrics_status)}</td></tr>`).join("")}
        </table>
      </div>`;
  } else if (tab === "folklore") {
    host.innerHTML = `<div class="card-grid cols-2">${heritageData.folklore
      .map((f) => `<article class="card"><h3>${esc(f.pangwali_text)}</h3><p class="muted">${esc(f.romanization)}</p><p>${esc(f.english_meaning)}</p><span class="badge">${esc(f.type)}</span></article>`)
      .join("")}</div>`;
  } else if (tab === "culture") {
    host.innerHTML = `<div class="card-grid cols-2">${heritageData.culture
      .map((c) => `<article class="card"><h3>${esc(c.name)}</h3><p class="muted">${esc(c.season_or_timing)}</p><p>${esc(c.summary)}</p><ul class="clean-list">${c.key_customs.map((k) => `<li>${esc(k)}</li>`).join("")}</ul></article>`)
      .join("")}</div>`;
  } else if (tab === "conversations") {
    host.innerHTML = `
      <div class="card">
        <h3>Attested Conversational Idioms (${heritageData.conversations.records.length})</h3>
        ${heritageData.conversations.records.map((r) => `<p><strong>${esc(r.pangwali_expression)}</strong> (${esc(r.romanization)}) — ${esc(r.english_meaning)}</p>`).join("")}
        <h3>Pending Field Collection Domains (${heritageData.conversations.pending_domains.length})</h3>
        <p class="muted">${esc(heritageData.conversations.pending_domains.join(", "))}</p>
      </div>`;
  }
}

async function loadHeritage() {
  heritageData = await apiGet("/api/literature");
  document.querySelectorAll(".subtab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".subtab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderHeritageTab(btn.dataset.subtab);
    });
  });
  renderHeritageTab("books");
}

function renderContributionFields(kind) {
  const host = document.getElementById("contrib-dynamic-fields");
  if (kind === "vocabulary") {
    host.innerHTML = `
      <label for="f-headword">Pangwali Headword</label><input id="f-headword" type="text" required />
      <label for="f-roman">Romanization</label><input id="f-roman" type="text" />
      <label for="f-eng">English Meaning</label><input id="f-eng" type="text" required />`;
  } else if (kind === "correction") {
    host.innerHTML = `
      <label for="f-target">Target Entry ID (e.g. PANG-000006)</label><input id="f-target" type="text" required />
      <label for="f-field">Field Name</label><input id="f-field" type="text" required value="devanagari" />
      <label for="f-val">Proposed Value</label><input id="f-val" type="text" required />
      <label for="f-reason">Reason</label><input id="f-reason" type="text" required />`;
  } else if (kind === "regional_variant") {
    host.innerHTML = `
      <label for="f-target">Target Entry ID</label><input id="f-target" type="text" required />
      <label for="f-var">Regional Variant Form</label><input id="f-var" type="text" required />
      <label for="f-roman">Romanization</label><input id="f-roman" type="text" />`;
  } else if (kind === "pronunciation") {
    host.innerHTML = `
      <label for="f-target">Target Entry ID</label><input id="f-target" type="text" required />
      <label for="f-audio">Audio Recording URI / Reference</label><input id="f-audio" type="text" required placeholder="recordings/killar/sample.wav" />`;
  } else if (kind === "conversation") {
    host.innerHTML = `
      <label for="f-domain">Domain</label><input id="f-domain" type="text" required value="greetings" />
      <label for="f-expr">Pangwali Expression</label><input id="f-expr" type="text" required />
      <label for="f-eng">English Meaning</label><input id="f-eng" type="text" required />
      <label for="f-ctx">Context of Use</label><input id="f-ctx" type="text" required />`;
  } else {
    host.innerHTML = `
      <label for="f-title">Title</label><input id="f-title" type="text" required />
      <label for="f-text">Original Pangwali Text</label><textarea id="f-text" rows="3" required></textarea>
      <label for="f-eng">English Translation (optional)</label><input id="f-eng" type="text" />`;
  }
}

async function initCommunity() {
  const typeEl = document.getElementById("contrib-type");
  renderContributionFields(typeEl.value);
  typeEl.addEventListener("change", () => renderContributionFields(typeEl.value));

  const refreshSummary = async () => {
    const sum = await apiGet("/api/community/summary");
    document.getElementById("contrib-public-summary").innerHTML = `
      <p>Total queued submissions: <strong>${sum.total_submissions}</strong> · Recordings: <strong>${sum.pronunciation_recordings}</strong></p>
      <p class="muted">${esc(sum.privacy_note)}</p>`;
  };
  await refreshSummary();

  document.getElementById("contrib-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const kind = typeEl.value;
    const payload = {
      submission_type: kind,
      dialect: document.getElementById("contrib-dialect").value,
      contributor_name: document.getElementById("contrib-name").value,
      is_native_speaker: document.getElementById("contrib-native").checked,
      source_info: document.getElementById("contrib-source").value,
      license: document.getElementById("contrib-license").value,
      consent_granted: document.getElementById("contrib-consent").checked,
    };
    if (kind === "vocabulary") {
      payload.headword = document.getElementById("f-headword").value;
      payload.romanization = document.getElementById("f-roman").value;
      payload.english_meaning = [document.getElementById("f-eng").value];
    } else if (kind === "correction") {
      payload.target_id = document.getElementById("f-target").value;
      payload.field_name = document.getElementById("f-field").value;
      payload.proposed_value = document.getElementById("f-val").value;
      payload.reason = document.getElementById("f-reason").value;
    } else if (kind === "regional_variant") {
      payload.target_id = document.getElementById("f-target").value;
      payload.variant_form = document.getElementById("f-var").value;
      payload.romanization = document.getElementById("f-roman").value;
    } else if (kind === "pronunciation") {
      payload.target_id = document.getElementById("f-target").value;
      payload.audio_uri = document.getElementById("f-audio").value;
    } else if (kind === "conversation") {
      payload.domain = document.getElementById("f-domain").value;
      payload.pangwali_expression = document.getElementById("f-expr").value;
      payload.english_meaning = document.getElementById("f-eng").value;
      payload.context_of_use = document.getElementById("f-ctx").value;
    } else {
      payload.title = document.getElementById("f-title").value;
      payload.pangwali_text = document.getElementById("f-text").value;
      payload.english_translation = document.getElementById("f-eng").value;
    }
    const out = document.getElementById("contrib-result");
    try {
      const res = await apiPost("/api/community/submit", payload);
      out.innerHTML = `<p><strong>${esc(res.submission_id)}</strong> queued (<code>${esc(res.verification_status)}</code>). ${esc(res.message)}</p>`;
      await refreshSummary();
    } catch (err) {
      out.innerHTML = `<p class="badge badge-warn">${esc(err.message)}</p>`;
    }
  });

  document.getElementById("status-lookup-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const out = document.getElementById("status-lookup-out");
    try {
      const id = document.getElementById("status-sub-id").value.trim();
      const s = await apiGet(`/api/community/status?id=${encodeURIComponent(id)}`);
      out.innerHTML = `<p><strong>${esc(s.submission_id)}</strong>: <code>${esc(s.verification_status)}</code> · Conflicts: ${s.has_conflicting_reviews} · Withdrawn: ${s.consent_withdrawn}</p>`;
    } catch (err) {
      out.innerHTML = `<p class="badge badge-warn">${esc(err.message)}</p>`;
    }
  });

  document.getElementById("register-contrib-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const out = document.getElementById("reg-contrib-out");
    try {
      const res = await apiPost("/api/community/register", {
        display_handle: document.getElementById("reg-handle").value,
        privacy_level: document.getElementById("reg-privacy").value,
        is_native_speaker: document.getElementById("reg-native").checked,
      });
      out.innerHTML = `<p>Registered <strong>${esc(res.contributor_id)}</strong> (<code>${esc(res.privacy_level)}</code>).</p>`;
    } catch (err) {
      out.innerHTML = `<p class="badge badge-warn">${esc(err.message)}</p>`;
    }
  });
}

async function loadResearchDashboard() {
  const [dash, analytics] = await Promise.all([
    apiGet("/api/research/dashboard"),
    apiGet("/api/research/analytics"),
  ]);
  const cards = [
    ["Published-Source Vocabulary", dash.vocabulary.total_published_source_attested],
    ["Native-Speaker Verified", dash.vocabulary.native_speaker_verified],
    ["Entries Awaiting Review", dash.vocabulary.entries_awaiting_native_review],
    ["Pronunciation Recordings", dash.pronunciation_audio.audio_recordings_collected],
    ["Pending Conversation Domains", dash.conversations.pending_domains_count],
    ["Grammar Rules (Partial)", dash.grammar.published_source_rules],
  ];
  document.getElementById("research-metrics").innerHTML = cards
    .map(([lbl, val]) => `<div class="card"><div class="stat-val">${esc(val)}</div><div class="stat-lbl">${esc(lbl)}</div></div>`)
    .join("");

  document.getElementById("research-details").innerHTML = `
    <div class="card">
      <h3>Missing Script &amp; IPA Fields</h3>
      <table>
        <tr><th>Missing Devanagari</th><td>${analytics.missing_ipa_and_script_information.missing_devanagari}</td></tr>
        <tr><th>Missing Takri</th><td>${analytics.missing_ipa_and_script_information.missing_takri}</td></tr>
        <tr><th>Missing IPA</th><td>${analytics.missing_ipa_and_script_information.missing_ipa}</td></tr>
      </table>
    </div>
    <div class="card">
      <h3>Source Distribution</h3>
      <table>
        ${Object.entries(analytics.source_distribution).map(([s, c]) => `<tr><td><code>${esc(s)}</code></td><td>${c}</td></tr>`).join("")}
      </table>
    </div>`;

  document.getElementById("research-auth-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const token = document.getElementById("research-token").value;
    const out = document.getElementById("research-private-output");
    try {
      const [data, conflicts] = await Promise.all([
        apiGet("/api/research/submissions", { Authorization: `Bearer ${token}` }),
        apiGet("/api/research/conflicts", { Authorization: `Bearer ${token}` }),
      ]);
      out.innerHTML = `
        <p>Authenticated. Queued submissions: <strong>${data.submissions.length}</strong> · Audio records: <strong>${data.audio_recordings.length}</strong> · Dictionary campaign reviews: <strong>${data.dictionary_verifications.length}</strong> · Assignments: <strong>${data.assignments.length}</strong>.</p>
        <p class="muted">Conflicting submission reviews: <strong>${conflicts.submission_conflicts.conflict_count}</strong> · Dictionary meaning conflicts: <strong>${conflicts.dictionary_campaign_conflicts.conflicting_meaning_reports.length}</strong>.</p>`;
    } catch (err) {
      out.innerHTML = `<p class="badge badge-warn">${esc(err.message)}</p>`;
    }
  });
}

async function bootstrap() {
  initNavigation();
  await Promise.all([
    loadHome(),
    loadCategories(),
    searchDictionary(),
    loadDialects(),
    loadGrammar(),
    loadHeritage(),
    initCommunity(),
    loadResearchDashboard(),
  ]);
  initScriptAndTranslation();

  document.getElementById("dict-filter-form").addEventListener("submit", (e) => {
    e.preventDefault();
    searchDictionary();
  });
  document.getElementById("dict-reset").addEventListener("click", () => {
    document.getElementById("dict-filter-form").reset();
    searchDictionary();
  });
}

bootstrap().catch((err) => {
  console.error(err);
});
