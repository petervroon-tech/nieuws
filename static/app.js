const state = {
  query: "",
  type: "all",
  source: "all",
  speakingId: null,
  allItems: [],
  sources: [],
  lastUpdated: "",
  versionInfo: null,
  displayLimit: 120,
};

const el = {
  searchForm: document.getElementById("searchForm"),
  searchInput: document.getElementById("searchInput"),
  clearSearchBtn: document.getElementById("clearSearchBtn"),
  topicChips: document.querySelectorAll(".topic-chip"),
  tabBtns: document.querySelectorAll(".tab-btn"),
  sourceSelect: document.getElementById("sourceSelect"),
  wideViewBtn: document.getElementById("wideViewBtn"),
  resultsGrid: document.getElementById("resultsGrid"),
  emptyState: document.getElementById("emptyState"),
  statusBar: document.getElementById("statusBar"),
  lastUpdated: document.getElementById("lastUpdated"),
  refreshBtn: document.getElementById("refreshBtn"),
  helpBtn: document.getElementById("helpBtn"),
  themeBtn: document.getElementById("themeBtn"),
  versionBadge: document.getElementById("versionBadge"),
  versionText: document.getElementById("versionText"),
  helpModal: document.getElementById("helpModal"),
  helpModalBackdrop: document.getElementById("helpModalBackdrop"),
  closeHelpModal: document.getElementById("closeHelpModal"),
  helpVersionMeta: document.getElementById("helpVersionMeta"),
  helpFeaturesList: document.getElementById("helpFeaturesList"),
  feedbackToast: document.getElementById("feedbackToast"),
  loadMoreWrap: document.getElementById("loadMoreWrap"),
  loadMoreBtn: document.getElementById("loadMoreBtn"),
  showAllBtn: document.getElementById("showAllBtn"),
  resetAllBtn: document.getElementById("resetAllBtn"),
  videoModal: document.getElementById("videoModal"),
  videoModalBackdrop: document.getElementById("videoModalBackdrop"),
  theaterVideoBtn: document.getElementById("theaterVideoBtn"),
  closeVideoModal: document.getElementById("closeVideoModal"),
  videoModalTitle: document.getElementById("videoModalTitle"),
  videoIframe: document.getElementById("videoIframe"),
  articleModal: document.getElementById("articleModal"),
  articleModalBackdrop: document.getElementById("articleModalBackdrop"),
  closeArticleModal: document.getElementById("closeArticleModal"),
  articleModalTitle: document.getElementById("articleModalTitle"),
  articleModalSource: document.getElementById("articleModalSource"),
  articleModalTime: document.getElementById("articleModalTime"),
  articleModalImageWrap: document.getElementById("articleModalImageWrap"),
  articleModalImage: document.getElementById("articleModalImage"),
  articleModalText: document.getElementById("articleModalText"),
  articleModalSpeak: document.getElementById("articleModalSpeak"),
  articleModalExternal: document.getElementById("articleModalExternal"),
  audioBar: document.getElementById("audioBar"),
  audioElement: document.getElementById("audioElement"),
  audioTitle: document.getElementById("audioTitle"),
  audioSource: document.getElementById("audioSource"),
  closeAudioBar: document.getElementById("closeAudioBar"),
};

function escapeHtml(str) {
  return String(str || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function highlightText(text, query) {
  const safe = escapeHtml(text);
  const terms = query.trim().split(/\s+/).filter(Boolean);
  if (!terms.length) return safe;
  const pattern = terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
  return safe.replace(new RegExp(`(${pattern})`, "gi"), "<mark>$1</mark>");
}

function formatRelativeTime(isoStr) {
  if (!isoStr) return "";
  const date = new Date(isoStr);
  const diffSec = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
  if (diffSec < 60) return "zojuist";
  const mins = Math.floor(diffSec / 60);
  if (mins < 60) return `${mins} min geleden`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours} uur geleden`;
  const days = Math.floor(hours / 24);
  if (days === 1) return "gisteren";
  if (days < 7) return `${days} dagen geleden`;
  return date.toLocaleDateString("nl-NL", { day: "numeric", month: "short" });
}

function typeLabel(type) {
  if (type === "read") return "📰 Lezen";
  if (type === "watch") return "🎬 Kijken";
  if (type === "listen") return "🎧 Horen";
  return type;
}

function filterAndRankItems() {
  const q = state.query.trim().toLowerCase();
  const terms = q.split(/\s+/).filter(Boolean);

  const matched = [];
  for (const item of state.allItems) {
    if (state.source !== "all" && item.source.toLowerCase() !== state.source.toLowerCase()) {
      continue;
    }
    if (terms.length) {
      const titleL = (item.title || "").toLowerCase();
      const descL = (item.description || "").toLowerCase();
      const srcL = (item.source || "").toLowerCase();
      const catL = (item.category || "").toLowerCase();
      const haystack = `${titleL} ${descL} ${srcL} ${catL}`;
      if (!terms.every((t) => haystack.includes(t))) continue;

      let score = 0;
      if (titleL.includes(q)) score += 10;
      for (const t of terms) {
        if (titleL.includes(t)) score += 4;
        else if (descL.includes(t)) score += 1;
      }
      matched.push({ ...item, _score: score });
    } else {
      matched.push(item);
    }
  }

  const counts = {
    all: matched.length,
    read: matched.filter((x) => x.type === "read").length,
    watch: matched.filter((x) => x.type === "watch").length,
    listen: matched.filter((x) => x.type === "listen").length,
    peter: matched.filter((x) => x.category === "Peter Vroon").length,
    gospel: matched.filter((x) => x.category === "Gospel").length,
  };

  const filtered =
    state.type === "all"
      ? matched
      : state.type === "peter"
      ? matched.filter((x) => x.category === "Peter Vroon")
      : state.type === "gospel"
      ? matched.filter((x) => x.category === "Gospel")
      : matched.filter((x) => x.type === state.type);

  if (terms.length) {
    filtered.sort((a, b) => (b._score || 0) - (a._score || 0) || (b.timestamp || 0) - (a.timestamp || 0));
  } else {
    filtered.sort((a, b) => (b.timestamp || 0) - (a.timestamp || 0));
  }

  return {
    counts,
    sources: state.sources,
    lastUpdated: state.lastUpdated,
    totalFiltered: filtered.length,
    items: state.type === "peter" ? filtered : filtered.slice(0, state.displayLimit),
  };
}

async function fetchNews(forceRefresh = false) {
  if (!forceRefresh && state.allItems.length > 0) {
    renderNews(filterAndRankItems());
    return;
  }

  el.resultsGrid.style.opacity = "0.6";
  try {
    const res = await fetch(`./data/news.json?t=${Date.now()}`, { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    state.allItems = data.items || [];
    state.sources = data.sources || [];
    state.lastUpdated = data.lastUpdated || "";
    renderNews(filterAndRankItems());
  } catch (err) {
    el.statusBar.textContent = "Fout bij het laden van nieuwsbronnen.";
    el.statusBar.classList.remove("hidden");
  } finally {
    el.resultsGrid.style.opacity = "1";
  }
}

function renderNews(data) {
  const { counts, sources, items, lastUpdated, totalFiltered } = data;

  document.getElementById("count-all").textContent = counts.all;
  document.getElementById("count-read").textContent = counts.read;
  document.getElementById("count-watch").textContent = counts.watch;
  document.getElementById("count-listen").textContent = counts.listen;
  document.getElementById("count-peter").textContent = counts.peter;
  document.getElementById("count-gospel").textContent = counts.gospel;

  // Update source dropdown while preserving selection
  const prevSource = state.source;
  el.sourceSelect.innerHTML = `<option value="all">Alle bronnen (${sources.length})</option>`;
  sources.forEach((src) => {
    const opt = document.createElement("option");
    opt.value = src;
    opt.textContent = src;
    if (src === prevSource) opt.selected = true;
    el.sourceSelect.appendChild(opt);
  });

  if (lastUpdated) {
    const t = new Date(lastUpdated).toLocaleTimeString("nl-NL", {
      hour: "2-digit",
      minute: "2-digit",
    });
    el.lastUpdated.textContent = `Bijgewerkt om ${t}`;
  }

  if (state.query || state.source !== "all") {
    const parts = [];
    if (state.query) parts.push(`zoekopdracht “${state.query}”`);
    if (state.source !== "all") parts.push(`bron ${state.source}`);
    el.statusBar.textContent = `${items.length} resultaten getoond voor ${parts.join(" · ")}`;
    el.statusBar.classList.remove("hidden");
  } else {
    el.statusBar.classList.add("hidden");
  }

  el.resultsGrid.innerHTML = "";
  if (!items.length) {
    el.emptyState.classList.remove("hidden");
    return;
  }
  el.emptyState.classList.add("hidden");

  const fragment = document.createDocumentFragment();
  items.forEach((item) => {
    const card = document.createElement("article");
    card.className = "card";

    const mediaHtml = item.image
      ? `<div class="card-media">
           <img src="${escapeHtml(item.image)}" alt="" loading="lazy" />
           ${item.type === "watch" && item.embedUrl
        ? `<button class="play-overlay" type="button" data-action="watch" aria-label="Video afspelen">▶</button>`
        : ""
      }
         </div>`
      : "";

    let actionsHtml = "";
    if (item.type === "watch" && item.embedUrl) {
      actionsHtml += `<button class="action-btn primary" type="button" data-action="watch">▶ Bekijk video</button>`;
    } else if (item.type === "listen" && item.audioUrl) {
      actionsHtml += `<button class="action-btn primary" type="button" data-action="listen">🎧 Luister nu</button>`;
    } else {
      actionsHtml += `<button class="action-btn primary" type="button" data-action="read">📖 Lees bericht</button>`;
    }
    if (item.type === "read" && "speechSynthesis" in window) {
      const isSpeaking = state.speakingId === item.id;
      actionsHtml += `<button class="action-btn" type="button" data-action="speak">${isSpeaking ? "⏹ Stop voorlezen" : "🔊 Voorlezen"
        }</button>`;
    }

    card.innerHTML = `
      ${mediaHtml}
      <div class="card-body">
        <div class="card-meta">
          <div class="badges">
            <span class="type-pill type-${escapeHtml(item.type)}">${typeLabel(item.type)}</span>
            <span class="source-pill">${escapeHtml(item.source)}</span>
          </div>
          <span>${formatRelativeTime(item.publishedAt)}</span>
        </div>
        <h2 class="card-title">
          <a href="${escapeHtml(item.link)}" data-action="open-item">
            ${highlightText(item.title, state.query)}
          </a>
        </h2>
        ${item.description
        ? `<p class="card-desc">${highlightText(item.description, state.query)}</p>`
        : ""
      }
        <div class="card-actions">${actionsHtml}</div>
      </div>
    `;

    const titleLink = card.querySelector('[data-action="open-item"]');
    if (titleLink) {
      titleLink.addEventListener("click", (e) => {
        e.preventDefault();
        if (item.type === "watch" && item.embedUrl) openVideoModal(item);
        else if (item.type === "listen" && item.audioUrl) playAudio(item);
        else openArticleModal(item);
      });
    }
    card.querySelectorAll('[data-action="read"]').forEach((btn) => {
      btn.addEventListener("click", () => openArticleModal(item));
    });
    card.querySelectorAll('[data-action="watch"]').forEach((btn) => {
      btn.addEventListener("click", () => openVideoModal(item));
    });
    const listenBtn = card.querySelector('[data-action="listen"]');
    if (listenBtn) {
      listenBtn.addEventListener("click", () => playAudio(item));
    }
    const speakBtn = card.querySelector('[data-action="speak"]');
    if (speakBtn) {
      speakBtn.addEventListener("click", () => toggleSpeak(item, speakBtn));
    }

    fragment.appendChild(card);
  });

  el.resultsGrid.appendChild(fragment);

  const remaining = (totalFiltered || 0) - items.length;
  if (remaining > 0) {
    el.loadMoreBtn.textContent = `+120 meer laden (${remaining} over)`;
    el.showAllBtn.textContent = `Toon alle ${totalFiltered}`;
    el.loadMoreWrap.classList.remove("hidden");
  } else {
    el.loadMoreWrap.classList.add("hidden");
  }
}

function openVideoModal(item) {
  el.videoModalTitle.textContent = item.title;
  el.videoIframe.src = item.embedUrl;
  el.videoModal.classList.remove("hidden");
}

let activeArticleItem = null;
function openArticleModal(item) {
  activeArticleItem = item;
  el.articleModalSource.textContent = `${item.source} · ${item.category}`;
  el.articleModalTime.textContent = formatRelativeTime(item.publishedAt);
  el.articleModalTitle.textContent = item.title;

  const hasFullHtml = Boolean(item.fullHtml && item.fullHtml.trim());
  const imgAlreadyInBody =
    hasFullHtml && item.image && item.fullHtml.includes(item.image);

  if (item.image && !imgAlreadyInBody) {
    el.articleModalImage.src = item.image;
    el.articleModalImageWrap.classList.remove("hidden");
  } else {
    el.articleModalImageWrap.classList.add("hidden");
  }

  el.articleModalText.innerHTML = "";
  if (hasFullHtml) {
    el.articleModalText.innerHTML = item.fullHtml;
  } else {
    const rawText = item.fullText || item.description || "Geen uitgebreide tekst beschikbaar in de feed.";
    rawText.split(/\n\n+/).forEach((para) => {
      const p = document.createElement("p");
      p.innerHTML = highlightText(para, state.query);
      el.articleModalText.appendChild(p);
    });
  }

  if (item.link) {
    el.articleModalExternal.href = item.link;
    el.articleModalExternal.classList.remove("hidden");
  } else {
    el.articleModalExternal.classList.add("hidden");
  }

  el.articleModalSpeak.textContent =
    state.speakingId === item.id ? "⏹ Stop voorlezen" : "🔊 Voorlezen";
  el.articleModal.classList.remove("hidden");
}

function closeArticleModal() {
  el.articleModal.classList.add("hidden");
  activeArticleItem = null;
}

function closeVideoModal() {
  el.videoModal.classList.add("hidden");
  el.videoIframe.src = "";
}

function playAudio(item) {
  el.audioTitle.textContent = item.title;
  el.audioSource.textContent = `${item.source} · ${item.feedName}`;
  el.audioElement.src = item.audioUrl;
  el.audioBar.classList.remove("hidden");
  el.audioElement.play().catch(() => { });
}

let speechToken = 0;
let cachedVoices = [];

function refreshVoices() {
  if (!("speechSynthesis" in window)) return [];
  cachedVoices = window.speechSynthesis.getVoices() || [];
  return cachedVoices;
}

if ("speechSynthesis" in window) {
  refreshVoices();
  window.speechSynthesis.addEventListener("voiceschanged", refreshVoices);
}

function scoreDutchVoice(v) {
  const name = (v.name || "").toLowerCase();
  const lang = (v.lang || "").toLowerCase();
  if (!lang.startsWith("nl")) return -1000;

  let score = 0;
  // Voorkeur voor Nederlands (NL) boven Vlaams
  if (lang === "nl-nl" || lang === "nl_nl") score += 20;

  // Sterke voorkeur voor natuurlijke / neurale / hoogwaardige vrouwenstemmen
  if (/natural|neural|online|premium|enhanced|siri|wavenet/.test(name)) score += 60;
  if (/fenna|colette|claire|lotte|ellen|sara|anna|nora|fleur|anne|google nederlands/.test(name)) score += 50;

  // Vermijd mannenstemmen en oude robotstemmen
  if (/xander|maarten|ruben|arnaud|frank|daan|bart|pieter/.test(name)) score -= 80;
  if (/espeak|compact|festival|mbrola/.test(name)) score -= 60;

  return score;
}

function pickDutchVoice() {
  const voices = cachedVoices.length ? cachedVoices : refreshVoices();
  const dutch = voices.filter((v) => v.lang && v.lang.toLowerCase().startsWith("nl"));
  if (dutch.length) {
    return [...dutch].sort((a, b) => scoreDutchVoice(b) - scoreDutchVoice(a))[0];
  }
  return voices.find((v) => v.default) || voices[0] || null;
}

function splitSpeechChunks(text, maxLen = 190) {
  const clean = String(text || "").replace(/\s+/g, " ").trim();
  if (!clean) return [];
  const sentences = clean.match(/[^.!?]+[.!?]*/g) || [clean];
  const chunks = [];
  let buf = "";
  for (const s of sentences) {
    const part = s.trim();
    if (!part) continue;
    if ((buf + " " + part).trim().length <= maxLen) {
      buf = (buf + " " + part).trim();
    } else {
      if (buf) chunks.push(buf);
      if (part.length <= maxLen) {
        buf = part;
      } else {
        for (let i = 0; i < part.length; i += maxLen) {
          chunks.push(part.slice(i, i + maxLen));
        }
        buf = "";
      }
    }
  }
  if (buf) chunks.push(buf);
  return chunks;
}

function stopSpeech() {
  speechToken += 1;
  state.speakingId = null;
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
  document.querySelectorAll('[data-action="speak"], #articleModalSpeak').forEach((b) => {
    b.textContent = "🔊 Voorlezen";
  });
}

function toggleSpeak(item, btn) {
  if (!("speechSynthesis" in window)) {
    showToast("Voorlezen wordt niet ondersteund in deze browser.");
    return;
  }
  if (state.speakingId === item.id) {
    stopSpeech();
    showToast("⏹ Voorlezen gestopt");
    return;
  }

  stopSpeech();
  const text = `${item.title}. ${item.description || ""}`;
  const chunks = splitSpeechChunks(text);
  if (!chunks.length) {
    showToast("Geen tekst om voor te lezen.");
    return;
  }

  const myToken = ++speechToken;
  state.speakingId = item.id;
  btn.textContent = "⏹ Stop voorlezen";
  const voice = pickDutchVoice();
  showToast(voice ? `🔊 Voorlezen (${voice.name})…` : "🔊 Bezig met voorlezen…");

  let idx = 0;
  function speakNext() {
    if (myToken !== speechToken || idx >= chunks.length) {
      if (myToken === speechToken) stopSpeech();
      return;
    }
    const u = new SpeechSynthesisUtterance(chunks[idx]);
    u.lang = "nl-NL";
    u.rate = 0.97;
    u.pitch = 1.03;
    if (voice) u.voice = voice;
    u.onend = () => {
      if (myToken !== speechToken) return;
      idx += 1;
      speakNext();
    };
    u.onerror = (ev) => {
      if (myToken !== speechToken) return;
      if (ev && ev.error !== "interrupted" && ev.error !== "canceled") {
        showToast("Voorlezen geblokkeerd of geen stem beschikbaar.");
      }
      stopSpeech();
    };
    try {
      window.speechSynthesis.resume();
      window.speechSynthesis.speak(u);
    } catch (_) {
      stopSpeech();
    }
  }

  // Korte pauze na cancel() voorkomt dat Safari/Chrome de nieuwe spraak overslaat
  setTimeout(speakNext, 60);
}

// Search interactions
let debounceTimer = null;
function setQuery(newQuery) {
  state.query = newQuery;
  el.searchInput.value = newQuery;
  el.clearSearchBtn.classList.toggle("hidden", !newQuery.trim());
  el.topicChips.forEach((chip) => {
    chip.classList.toggle("active", chip.dataset.topic.toLowerCase() === newQuery.trim().toLowerCase());
  });
}

el.searchInput.addEventListener("input", () => {
  setQuery(el.searchInput.value);
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => fetchNews(), 220);
});

el.searchForm.addEventListener("submit", (e) => {
  e.preventDefault();
  clearTimeout(debounceTimer);
  setQuery(el.searchInput.value);
  fetchNews();
});

el.clearSearchBtn.addEventListener("click", () => {
  setQuery("");
  fetchNews();
  el.searchInput.focus();
});

el.topicChips.forEach((chip) => {
  chip.addEventListener("click", () => {
    const topic = chip.dataset.topic;
    if (state.query.trim().toLowerCase() === topic.toLowerCase()) {
      setQuery("");
    } else {
      setQuery(topic);
    }
    fetchNews();
  });
});

el.tabBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    state.type = btn.dataset.type;
    state.displayLimit = 120;
    el.tabBtns.forEach((b) => {
      const active = b === btn;
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", String(active));
    });
    fetchNews();
  });
});

el.loadMoreBtn.addEventListener("click", () => {
  state.displayLimit += 120;
  fetchNews();
});

el.showAllBtn.addEventListener("click", () => {
  state.displayLimit = 10000;
  fetchNews();
});

el.sourceSelect.addEventListener("change", () => {
  state.source = el.sourceSelect.value;
  fetchNews();
});

el.refreshBtn.addEventListener("click", () => fetchNews(true));

el.resetAllBtn.addEventListener("click", () => {
  setQuery("");
  state.type = "all";
  state.source = "all";
  el.tabBtns.forEach((b) => {
    const active = b.dataset.type === "all";
    b.classList.toggle("active", active);
    b.setAttribute("aria-selected", String(active));
  });
  fetchNews();
});

// Modal & audio bar
el.closeVideoModal.addEventListener("click", closeVideoModal);
el.videoModalBackdrop.addEventListener("click", closeVideoModal);
el.theaterVideoBtn.addEventListener("click", () => {
  const modalBox = el.videoModal.querySelector(".modal-content");
  modalBox.classList.toggle("theater-mode");
  const isTheater = modalBox.classList.contains("theater-mode");
  el.theaterVideoBtn.classList.toggle("active-toggle", isTheater);
  const frameWrap = el.videoModal.querySelector(".video-frame-wrap");
  if (isTheater && frameWrap && frameWrap.requestFullscreen) {
    frameWrap.requestFullscreen().catch(() => {});
  } else if (!isTheater && document.fullscreenElement) {
    document.exitFullscreen().catch(() => {});
  }
});

// Breedte / horizontale weergave toggle
if (localStorage.getItem("wideView") === "1") {
  el.resultsGrid.classList.add("wide-view");
  el.wideViewBtn.classList.add("active-toggle");
}
el.wideViewBtn.addEventListener("click", () => {
  const isWide = el.resultsGrid.classList.toggle("wide-view");
  el.wideViewBtn.classList.toggle("active-toggle", isWide);
  localStorage.setItem("wideView", isWide ? "1" : "0");
});
el.closeArticleModal.addEventListener("click", closeArticleModal);
el.articleModalBackdrop.addEventListener("click", closeArticleModal);
el.articleModalSpeak.addEventListener("click", () => {
  if (!activeArticleItem) return;
  const textToRead = {
    ...activeArticleItem,
    description: activeArticleItem.fullText || activeArticleItem.description,
  };
  toggleSpeak(textToRead, el.articleModalSpeak);
});
let toastTimer = null;
function showToast(msg) {
  el.feedbackToast.textContent = msg;
  el.feedbackToast.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.feedbackToast.classList.add("hidden"), 3200);
}

async function loadVersion(manualCheck = false) {
  try {
    const res = await fetch(`./version.json?t=${Date.now()}`);
    if (!res.ok) return;
    const info = await res.json();
    const prevBuild = state.versionInfo ? state.versionInfo.build : null;
    state.versionInfo = info;
    el.versionText.textContent = `v${info.version} Build ${info.build}`;

    const ts = info.timestamp
      ? new Date(info.timestamp).toLocaleString("nl-NL", {
          day: "numeric",
          month: "short",
          hour: "2-digit",
          minute: "2-digit",
        })
      : "";
    el.helpVersionMeta.textContent = `${info.app_name || "PeterVroon Nieuws"} · v${info.version} (Build ${info.build}) · commit ${info.git_hash || "-"} · ${ts}`;

    el.helpFeaturesList.innerHTML = "";
    (info.features || []).forEach((feat) => {
      const li = document.createElement("li");
      li.textContent = feat;
      el.helpFeaturesList.appendChild(li);
    });

    if (prevBuild !== null && info.build !== prevBuild) {
      showToast(`🔄 Nieuwe versie live: v${info.version} Build ${info.build}`);
      fetchNews(true);
    } else if (manualCheck) {
      showToast(`✓ Actueel: v${info.version} Build ${info.build} (${info.git_hash})`);
      fetchNews(true);
    }
  } catch (_) {
    // negeer offline fout
  }
}

el.versionBadge.addEventListener("click", () => loadVersion(true));
el.helpBtn.addEventListener("click", () => el.helpModal.classList.remove("hidden"));
el.closeHelpModal.addEventListener("click", () => el.helpModal.classList.add("hidden"));
el.helpModalBackdrop.addEventListener("click", () => el.helpModal.classList.add("hidden"));

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    if (!el.videoModal.classList.contains("hidden")) closeVideoModal();
    if (!el.articleModal.classList.contains("hidden")) closeArticleModal();
    if (!el.helpModal.classList.contains("hidden")) el.helpModal.classList.add("hidden");
  }
});

el.closeAudioBar.addEventListener("click", () => {
  el.audioElement.pause();
  el.audioBar.classList.add("hidden");
});

// Theme toggle (standaard Smooth Donker Glas)
const savedTheme = localStorage.getItem("theme");
if (savedTheme === "light") {
  document.documentElement.setAttribute("data-theme", "light");
}
el.themeBtn.addEventListener("click", () => {
  const isLight = document.documentElement.getAttribute("data-theme") === "light";
  const next = isLight ? "dark" : "light";
  if (next === "light") {
    document.documentElement.setAttribute("data-theme", "light");
  } else {
    document.documentElement.removeAttribute("data-theme");
  }
  localStorage.setItem("theme", next);
});

// Initial load & periodieke versiecontrole
loadVersion(false);
fetchNews();
setInterval(() => loadVersion(false), 5 * 60 * 1000);
