/**
 * English Vocab Filter — Phase 1 Immersive Typing & Scaffolded Recall Engine (v2.4.1)
 * - Balanced group partitioning (no 1-word trailing groups)
 * - Full keyboard navigation in summary (Enter / M / R / Esc)
 * - Top-anchored zero-CLS stage layout
 * - Context-aware peek button (hidden in L1 where word is already visible)
 * - Unified non-overlapping audio playback with consistent TTS voice fallback
 */

import { isEn } from "./i18n.js?v=2.4.7";

const PRAC_PREF_KEY = "evf_practice_prefs_v1";
const AUDIO_CDN_BASE = "https://audio.keyseki.com/v3";
const PRAC_FONT_STACKS = {
  sans: '"Noto Sans", "Noto Sans SC", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  roboto_mono: '"Roboto Mono", "RobotoMono Nerd Font", "RobotoMono NF", monospace',
  noto_mono: '"Noto Sans Mono", "NotoSansMono Nerd Font", monospace',
  jetbrains_mono: '"JetBrains Mono", "JetBrains Mono NL", "JetBrainsMono Nerd Font", "JetBrainsMono Nerd Font Mono", "JetBrainsMono NF", "JetBrainsMono NFM", monospace',
};
const dictCache = new Map();
const audioCache = new Map();
const missingCdnKeys = new Set();
let currentAudio = null;
let audioCtx = null;

function loadPrefs() {
  try {
    const raw = localStorage.getItem(PRAC_PREF_KEY);
    if (raw) {
      const p = JSON.parse(raw);
      return {
        mode: ["auto", "copy", "mask", "dictate"].includes(p.mode) ? p.mode : "auto",
        accent: p.accent === "uk" ? "uk" : "us",
        showEnDef: p.showEnDef !== false,
        soundFx: p.soundFx !== false,
        groupSize: [10, 15, 20].includes(Number(p.groupSize)) ? Number(p.groupSize) : 10,
        fontPreset: ["sans", "roboto_mono", "noto_mono", "jetbrains_mono", "custom"].includes(p.fontPreset) ? p.fontPreset : "sans",
        customFont: typeof p.customFont === "string" ? p.customFont.trim().slice(0, 64) : "",
        wordBold: p.wordBold !== false,
      };
    }
  } catch {}
  return { mode: "auto", accent: "us", showEnDef: true, soundFx: true, groupSize: 10, fontPreset: "sans", customFont: "", wordBold: true };
}

function savePrefs(prefs) {
  try {
    localStorage.setItem(PRAC_PREF_KEY, JSON.stringify(prefs));
  } catch {}
}

/**
 * Partition `words` into balanced groups around `targetSize`
 * so the last group never ends up with 1 lonely word (e.g. 11 -> 6 + 5, 22 -> 8 + 7 + 7).
 */
function buildBalancedGroups(words, targetSize = 10) {
  const n = words.length;
  if (n === 0) return [];
  const numGroups = Math.max(1, Math.ceil(n / targetSize));
  const baseSize = Math.floor(n / numGroups);
  const remainder = n % numGroups;
  const groups = [];
  let idx = 0;
  for (let g = 0; g < numGroups; g++) {
    const sz = baseSize + (g < remainder ? 1 : 0);
    groups.push(words.slice(idx, idx + sz));
    idx += sz;
  }
  return groups;
}

function playBeep(kind = "key") {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    if (!audioCtx) audioCtx = new Ctx();
    if (audioCtx.state === "suspended") audioCtx.resume();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    const now = audioCtx.currentTime;
    if (kind === "error") {
      osc.type = "triangle";
      osc.frequency.setValueAtTime(190, now);
      gain.gain.setValueAtTime(0.08, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.11);
      osc.start(now);
      osc.stop(now + 0.12);
    } else if (kind === "done") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(660, now);
      osc.frequency.setValueAtTime(880, now + 0.06);
      gain.gain.setValueAtTime(0.06, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.18);
      osc.start(now);
      osc.stop(now + 0.19);
    } else {
      osc.type = "sine";
      osc.frequency.setValueAtTime(480, now);
      gain.gain.setValueAtTime(0.025, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.035);
      osc.start(now);
      osc.stop(now + 0.04);
    }
  } catch {}
}

function pickPreferredVoice(accent) {
  try {
    const voices = window.speechSynthesis?.getVoices?.() || [];
    if (!voices.length) return null;
    const targetLang = accent === "uk" ? "en-GB" : "en-US";
    const exact = voices.filter((v) => v.lang && v.lang.toLowerCase() === targetLang.toLowerCase());
    const pool = exact.length ? exact : voices.filter((v) => v.lang && v.lang.toLowerCase().startsWith("en"));
    // Prefer consistent natural neural/system voices
    const preferredNames = accent === "uk"
      ? ["Google UK English Female", "Google UK English Male", "Daniel", "Serena", "Microsoft Libby", "Microsoft Sonia"]
      : ["Google US English", "Samantha", "Alex", "Microsoft Aria", "Microsoft Jenny", "Microsoft Guy"];
    for (const name of preferredNames) {
      const hit = pool.find((v) => v.name && v.name.includes(name));
      if (hit) return hit;
    }
    return pool[0] || null;
  } catch {
    return null;
  }
}

function buildKeysekiAudioUrl(text, accent = "us") {
  const locale = accent === "uk" ? "en-GB" : "en-US";
  const slug = (text || "")
    .trim()
    .toLowerCase()
    .replace(/\s+/g, "_");
  return `${AUDIO_CDN_BASE}/${locale}/${encodeURIComponent(slug)}.mp3`;
}

function preloadWordAudio(text, accent = "us") {
  const clean = (text || "").trim();
  if (!clean || clean.split(/\s+/).length > 4) return;
  const key = `ks:${accent}:${clean.toLowerCase()}`;
  if (missingCdnKeys.has(key) || audioCache.has(key)) return;
  try {
    const audio = new Audio(buildKeysekiAudioUrl(clean, accent));
    audio.preload = "auto";
    audio.addEventListener("error", () => {
      missingCdnKeys.add(key);
      audioCache.delete(key);
    }, { once: true });
    audioCache.set(key, audio);
  } catch {}
}

export function speakText(text, accent = "us") {
  const clean = (text || "").trim();
  if (!clean) return;

  // Stop any previous audio cleanly to prevent overlapping voices
  if (currentAudio) {
    try {
      currentAudio.pause();
      currentAudio.currentTime = 0;
    } catch {}
    currentAudio = null;
  }
  try {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  } catch {}

  const fallbackTTS = () => {
    try {
      if (!("speechSynthesis" in window)) return;
      const u = new SpeechSynthesisUtterance(clean);
      u.lang = accent === "uk" ? "en-GB" : "en-US";
      const voice = pickPreferredVoice(accent);
      if (voice) u.voice = voice;
      u.rate = 0.96;
      window.speechSynthesis.speak(u);
    } catch {}
  };

  // Full example sentences (>4 words) go straight to consistent TTS
  if (clean.split(/\s+/).length > 4) {
    fallbackTTS();
    return;
  }

  const playYoudaoFallback = () => {
    const type = accent === "uk" ? 1 : 2;
    const yKey = `yd:${type}:${clean.toLowerCase()}`;
    try {
      let yAudio = audioCache.get(yKey);
      if (!yAudio) {
        yAudio = new Audio(`https://dict.youdao.com/dictvoice?audio=${encodeURIComponent(clean)}&type=${type}`);
        yAudio.preload = "auto";
        audioCache.set(yKey, yAudio);
      }
      currentAudio = yAudio;
      yAudio.currentTime = 0;
      const p = yAudio.play();
      if (p && typeof p.catch === "function") p.catch(() => fallbackTTS());
    } catch {
      fallbackTTS();
    }
  };

  // Primary: unified KeySeki audio CDN (https://audio.keyseki.com/v3/en-US|en-GB/<word>.mp3)
  const ksKey = `ks:${accent}:${clean.toLowerCase()}`;
  if (missingCdnKeys.has(ksKey)) {
    playYoudaoFallback();
    return;
  }

  try {
    let audio = audioCache.get(ksKey);
    if (!audio) {
      audio = new Audio(buildKeysekiAudioUrl(clean, accent));
      audio.preload = "auto";
      audioCache.set(ksKey, audio);
    }
    const onErr = () => {
      missingCdnKeys.add(ksKey);
      audioCache.delete(ksKey);
      if (currentAudio === audio) playYoudaoFallback();
    };
    audio.addEventListener("error", onErr, { once: true });
    currentAudio = audio;
    audio.currentTime = 0;
    const p = audio.play();
    if (p && typeof p.catch === "function") {
      p.catch(() => onErr());
    }
  } catch {
    playYoudaoFallback();
  }
}

export async function loadDeckDict(deckId, dataVersion) {
  if (dictCache.has(deckId)) return dictCache.get(deckId);
  try {
    const res = await fetch(`./vocab/dict_${deckId}.json?v=${dataVersion}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    dictCache.set(deckId, data);
    return data;
  } catch {
    dictCache.set(deckId, {});
    return {};
  }
}

function buildHiddenSet(word, stage) {
  const hidden = new Set();
  if (stage === "L1") return hidden;
  for (let i = 0; i < word.length; i++) {
    const ch = word[i];
    if (!/[a-zA-Z]/.test(ch)) continue;
    if (stage === "L4") {
      hidden.add(i);
    } else if (stage === "L2") {
      if (i === 0) continue;
      if (word.length <= 3) {
        if (i === word.length - 1) hidden.add(i);
        continue;
      }
      const isVowel = /[aeiou]/i.test(ch);
      if (isVowel || i % 2 === 1) hidden.add(i);
    }
  }
  if (stage === "L2" && hidden.size === 0 && word.length > 1) {
    hidden.add(word.length - 1);
  }
  return hidden;
}

function escapeHtml(s) {
  return String(s || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function buildExampleHtml(example, targetWord, shouldMask) {
  if (!example) return "";
  const w = (targetWord || "").trim();
  if (!w) return escapeHtml(example);
  const esc = w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const stem = w.length > 4 && /[ey]$/i.test(w) ? esc.slice(0, -1) : esc;
  const re = new RegExp(`\\b(${esc}(?:s|es|ed|ing|d)?|${stem}(?:ies|ied|ing|ed|es|er|est))\\b`, "gi");
  let matched = false;
  const out = escapeHtml(example).replace(re, (m) => {
    matched = true;
    if (shouldMask) {
      return '<span class="prac-cloze" aria-label="blank">______</span>';
    }
    return `<mark class="prac-ex-mark">${m}</mark>`;
  });
  return matched ? out : escapeHtml(example);
}

function shuffleArray(arr) {
  const copy = [...arr];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

export function createPracticeController({ getDataVersion, onClose }) {
  const overlay = document.getElementById("practiceOverlay");
  if (!overlay) return { open() {}, close() {}, refreshLang() {} };

  const prefs = loadPrefs();
  let deckMeta = null;
  let dictData = {};
  let groups = [];
  let groupIdx = 0;

  // Session state
  let groupWords = [];
  let passes = [];
  let passIdx = 0;
  let queue = [];
  let qIdx = 0;
  let cursor = 0;
  let currentHidden = new Set();
  let peeking = false;
  let peekTimer = null;
  let cardHadError = false;
  let sessionStartMs = 0;
  let totalKeystrokes = 0;
  let correctKeystrokes = 0;
  let streak = 0;
  let mistakeMap = new Map();
  let isSummary = false;

  const $ = (id) => document.getElementById(id);

  function stageLabel(stage) {
    const en = isEn();
    if (stage === "L1") return en ? "L1 · Guided Copy" : "L1 · 显词跟打";
    if (stage === "L2") return en ? "L2 · Progressive Mask" : "L2 · 渐进遮蔽";
    return en ? "L4 · Dictation" : "L4 · 听音默写";
  }

  function buildPassesForMode(mode) {
    if (mode === "copy") return ["L1"];
    if (mode === "mask") return ["L2"];
    if (mode === "dictate") return ["L4"];
    return ["L1", "L2", "L4"];
  }

  function startRound(wordsSlice) {
    groupWords = wordsSlice;
    passes = buildPassesForMode(prefs.mode);
    passIdx = 0;
    sessionStartMs = Date.now();
    totalKeystrokes = 0;
    correctKeystrokes = 0;
    streak = 0;
    mistakeMap = new Map();
    isSummary = false;
    startPass(0);
  }

  function startPass(idx) {
    passIdx = idx;
    const baseList = idx === 0 ? groupWords : shuffleArray(groupWords);
    queue = baseList.map((rec) => ({
      rec,
      senseIdx: 0,
      requeued: false,
    }));
    qIdx = 0;
    loadCurrentCard(true);
  }

  function loadCurrentCard(autoSpeak = true) {
    clearTimeout(peekTimer);
    peeking = false;
    cursor = 0;
    cardHadError = false;
    const item = queue[qIdx];
    if (!item) {
      if (passIdx + 1 < passes.length) {
        startPass(passIdx + 1);
      } else {
        showSummary();
      }
      return;
    }
    const stage = passes[passIdx];
    currentHidden = buildHiddenSet(item.rec.word, stage);
    renderStage();
    if (autoSpeak) {
      speakText(item.rec.word, prefs.accent);
    }
    // Preload next word's KeySeki audio for zero-latency playback
    const nextItem = queue[qIdx + 1];
    if (nextItem) {
      preloadWordAudio(nextItem.rec.word, prefs.accent);
    }
  }

  function triggerPeek() {
    const stage = passes[passIdx];
    if (stage === "L1") return; // Already fully visible
    peeking = !peeking;
    if (peeking) {
      cardHadError = true;
      streak = 0;
      clearTimeout(peekTimer);
      peekTimer = setTimeout(() => {
        peeking = false;
        renderStage();
      }, 1400);
    } else {
      clearTimeout(peekTimer);
    }
    renderStage();
  }

  function syncToolbarUI() {
    const en = isEn();
    const deckEl = $("pracDeckName");
    if (deckEl) deckEl.textContent = deckMeta?.shortName || "Vocab";

    overlay.querySelectorAll("[data-prac-mode]").forEach((b) => {
      const on = b.dataset.pracMode === prefs.mode;
      b.classList.toggle("active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
    overlay.querySelectorAll("[data-prac-accent]").forEach((b) => {
      const on = b.dataset.pracAccent === prefs.accent;
      b.classList.toggle("active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });

    const soundBtn = $("pracSoundFxBtn");
    if (soundBtn) {
      soundBtn.setAttribute("aria-pressed", prefs.soundFx ? "true" : "false");
      soundBtn.classList.toggle("active", prefs.soundFx);
      soundBtn.title = en
        ? (prefs.soundFx ? "Key sound ON" : "Key sound OFF")
        : (prefs.soundFx ? "按键音效：开" : "按键音效：关");
    }

    // Apply practice word font & bold preference
    const wordSlots = $("pracWordSlots");
    let fontStack = PRAC_FONT_STACKS[prefs.fontPreset] || PRAC_FONT_STACKS.sans;
    if (prefs.fontPreset === "custom" && prefs.customFont) {
      const safeName = prefs.customFont.replace(/["\\;]/g, "");
      fontStack = `"${safeName}", ${PRAC_FONT_STACKS.sans}`;
    }
    overlay.style.setProperty("--prac-word-font", fontStack);
    overlay.style.setProperty("--prac-word-weight", prefs.wordBold ? "700" : "500");
    if (wordSlots) {
      const isMono = prefs.fontPreset === "roboto_mono" || prefs.fontPreset === "noto_mono" || prefs.fontPreset === "jetbrains_mono"
        || (prefs.fontPreset === "custom" && /mono|code|consolas|courier/i.test(prefs.customFont));
      wordSlots.setAttribute("data-prac-mono", isMono ? "true" : "false");
    }

    const fontSel = $("pracFontSelect");
    if (fontSel) {
      const customOpt = fontSel.querySelector('option[value="custom"]');
      if (customOpt) {
        customOpt.textContent = prefs.customFont
          ? (en ? `Custom (${prefs.customFont})…` : `自定义 (${prefs.customFont})…`)
          : (en ? "Custom local font…" : "自定义本机字体…");
      }
      fontSel.value = prefs.fontPreset;
    }

    const boldBtn = $("pracBoldBtn");
    if (boldBtn) {
      boldBtn.classList.toggle("active", prefs.wordBold);
      boldBtn.setAttribute("aria-pressed", prefs.wordBold ? "true" : "false");
      boldBtn.title = en
        ? (prefs.wordBold ? "Bold ON (700)" : "Bold OFF (500)")
        : (prefs.wordBold ? "粗体：开 (700)" : "粗体：关 (500)");
    }

    const modeMap = en
      ? { auto: "Auto (L1→L4)", copy: "Copy", mask: "Mask", dictate: "Dictate" }
      : { auto: "自动递进", copy: "跟打", mask: "遮蔽", dictate: "默写" };
    overlay.querySelectorAll("[data-prac-mode]").forEach((b) => {
      b.textContent = modeMap[b.dataset.pracMode] || b.dataset.pracMode;
    });
    const exitLbl = $("pracExitLabel");
    if (exitLbl) exitLbl.textContent = en ? "Back to Filter" : "返回筛选";
  }

  function renderStage() {
    syncToolbarUI();
    $("pracStageWrap").hidden = false;
    $("pracSummaryWrap").hidden = true;

    const en = isEn();
    const item = queue[qIdx];
    const rec = item.rec;
    const word = rec.word;
    const stage = passes[passIdx];
    const dictEntry = dictData[word.toLowerCase()] || {};
    const senses = Array.isArray(dictEntry.senses) && dictEntry.senses.length
      ? dictEntry.senses
      : [{ pos: (rec.pos && rec.pos[0]) || "", zh: "", en: "" }];
    const activeSense = senses[item.senseIdx % senses.length];

    // Progress bar & header badges
    const totalSteps = passes.length * groupWords.length;
    const doneSteps = passIdx * groupWords.length + Math.min(qIdx, groupWords.length);
    const pct = Math.min(100, Math.round((doneSteps / Math.max(1, totalSteps)) * 100));
    $("pracProgressFill").style.width = `${pct}%`;
    $("pracStageBadge").textContent = stageLabel(stage);

    const groupPart = groups.length > 1
      ? (en ? `Group ${groupIdx + 1}/${groups.length} · ` : `第 ${groupIdx + 1}/${groups.length} 组 · `)
      : "";
    const streakPart = streak >= 3 ? (en ? ` · 🔥 ${streak} streak` : ` · 🔥 连对 ${streak}`) : "";
    $("pracCounter").textContent = en
      ? `${groupPart}Pass ${passIdx + 1}/${passes.length} · Word ${qIdx + 1}/${queue.length}${streakPart}`
      : `${groupPart}阶段 ${passIdx + 1}/${passes.length} · 第 ${qIdx + 1}/${queue.length} 词${streakPart}`;

    // Word letter slots
    const wordEl = $("pracWordSlots");
    const frag = document.createDocumentFragment();
    for (let i = 0; i < word.length; i++) {
      const ch = word[i];
      const sp = document.createElement("span");
      sp.className = "prac-char";
      if (ch === " ") {
        sp.classList.add("is-space");
        sp.textContent = "␣";
      } else if (i < cursor) {
        sp.classList.add("is-done");
        sp.textContent = ch;
      } else if (i === cursor) {
        sp.classList.add("is-active");
        const masked = currentHidden.has(i) && !peeking;
        if (masked) {
          sp.classList.add("is-masked");
          sp.textContent = "_";
        } else {
          sp.textContent = ch;
        }
      } else {
        const masked = currentHidden.has(i) && !peeking;
        if (masked) {
          sp.classList.add("is-masked");
          sp.textContent = "_";
        } else {
          sp.textContent = ch;
        }
      }
      frag.appendChild(sp);
    }
    wordEl.replaceChildren(frag);

    // Phonetic + Speak + Context-aware Peek button (hidden in L1 where word is already visible!)
    const ipa = (prefs.accent === "uk" ? (activeSense.uk || dictEntry.uk) : (activeSense.us || dictEntry.us))
      || dictEntry.us || dictEntry.uk || "";
    $("pracPhonetic").textContent = ipa;
    $("pracSpeakBtn").title = en ? "Replay audio (Ctrl / ')" : "重播发音 (Ctrl / ')";

    const peekBtn = $("pracPeekBtn");
    if (peekBtn) {
      const canPeek = stage !== "L1";
      peekBtn.hidden = !canPeek;
      peekBtn.classList.toggle("is-active", peeking);
      peekBtn.setAttribute("aria-pressed", peeking ? "true" : "false");
      peekBtn.title = en
        ? (peeking ? "Hide spelling (Tab)" : "Peek spelling for 1.4s (Tab)")
        : (peeking ? "隐藏拼写 (Tab)" : "临时偷看拼写 1.4 秒 (Tab)");
    }

    const hetBadge = $("pracHetBadge");
    if (hetBadge) {
      hetBadge.hidden = !dictEntry.heteronym;
      hetBadge.textContent = en ? "Heteronym" : "多音词";
    }

    const irrCue = $("pracIrrCue");
    if (irrCue) {
      if (rec.is_irregular && rec.irr_past) {
        irrCue.hidden = false;
        irrCue.textContent = `${rec.irr_pattern}: ${rec.word} → ${rec.irr_past} → ${rec.irr_pp}`;
      } else {
        irrCue.hidden = true;
      }
    }

    // Definition block
    const posEl = $("pracPosBadge");
    posEl.textContent = activeSense.pos || (rec.pos || []).join(" / ") || "";
    posEl.hidden = !posEl.textContent;

    const zhEl = $("pracZhDef");
    const enRow = $("pracEnDefRow");
    const enEl = $("pracEnDef");
    const enToggleBtn = $("pracEnToggleBtn");

    if (en) {
      zhEl.hidden = true;
      enToggleBtn.hidden = true;
      enRow.hidden = !activeSense.en;
      enEl.textContent = activeSense.en || activeSense.zh || "";
    } else {
      zhEl.hidden = false;
      zhEl.textContent = activeSense.zh || activeSense.en || "（暂无释义）";
      if (activeSense.en) {
        enToggleBtn.hidden = false;
        enToggleBtn.textContent = prefs.showEnDef ? "隐藏英文释义 ▴" : "展开英文释义 ▾";
        enRow.hidden = !prefs.showEnDef;
        enEl.textContent = activeSense.en;
      } else {
        enToggleBtn.hidden = true;
        enRow.hidden = true;
      }
    }

    // Polysemy sense switcher
    const senseBar = $("pracSenseBar");
    if (senses.length > 1) {
      senseBar.hidden = false;
      const sFrag = document.createDocumentFragment();
      const sLbl = document.createElement("span");
      sLbl.className = "prac-sense-lbl";
      sLbl.textContent = en ? "Senses:" : "多义项：";
      sFrag.appendChild(sLbl);
      senses.forEach((sn, i) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "prac-sense-pill" + (i === (item.senseIdx % senses.length) ? " active" : "");
        const shortDef = en ? (sn.en || sn.pos) : (sn.zh || sn.en || sn.pos);
        b.textContent = `${sn.pos || i + 1} ${shortDef.slice(0, 14)}${shortDef.length > 14 ? "…" : ""}`;
        b.onclick = () => {
          item.senseIdx = i;
          renderStage();
        };
        sFrag.appendChild(b);
      });
      senseBar.replaceChildren(sFrag);
    } else {
      senseBar.hidden = true;
    }

    // Heteronym contrast reading bar (with clickable sentence playback!)
    const hetContrast = $("pracHetContrast");
    if (dictEntry.heteronym && senses.length > 1) {
      const other = senses.find((s, i) => i !== (item.senseIdx % senses.length) && (s.us !== activeSense.us || s.uk !== activeSense.uk));
      if (other) {
        hetContrast.hidden = false;
        const otherIpa = prefs.accent === "uk" ? (other.uk || other.us) : (other.us || other.uk);
        const otherMeaning = en ? other.en : other.zh;
        hetContrast.innerHTML = `<span class="prac-het-lbl">${en ? "Alt reading:" : "另读对照："}</span><strong>${escapeHtml(other.pos)}</strong> <code>${escapeHtml(otherIpa)}</code> <span>${escapeHtml(otherMeaning)}</span>`;
        if (other.ex) {
          const playAlt = document.createElement("button");
          playAlt.type = "button";
          playAlt.className = "prac-het-play";
          playAlt.title = en ? "Hear alt reading in context" : "试听另读例句";
          playAlt.textContent = en ? "🔊 Hear" : "🔊 听例句";
          playAlt.onclick = () => speakText(other.ex, prefs.accent);
          hetContrast.appendChild(playAlt);
        }
      } else {
        hetContrast.hidden = true;
      }
    } else {
      hetContrast.hidden = true;
    }

    // Example sentence
    const exBox = $("pracExampleBox");
    const exText = activeSense.ex || senses.find((s) => s.ex)?.ex || "";
    const exZh = activeSense.ex_zh || "";
    if (exText) {
      exBox.hidden = false;
      const shouldMask = stage !== "L1" && !peeking;
      $("pracExampleEn").innerHTML = buildExampleHtml(exText, word, shouldMask);
      const exZhEl = $("pracExampleZh");
      if (!en && exZh) {
        exZhEl.hidden = false;
        exZhEl.textContent = exZh;
      } else {
        exZhEl.hidden = true;
      }
    } else {
      exBox.hidden = true;
    }

    const peekHint = stage === "L1" ? "" : (en ? " · Tab: Peek" : " · Tab 偷看提示");
    $("pracShortcutHint").textContent = en
      ? `Type directly${peekHint} · Ctrl / ': Replay audio · ↓: Switch sense · Esc: Exit`
      : `直接敲击键盘输入${peekHint} · Ctrl / ' 重播发音 · ↓ 切换多义项 · Esc 返回筛选`;
  }

  function showSummary() {
    isSummary = true;
    $("pracStageWrap").hidden = true;
    $("pracSummaryWrap").hidden = false;
    $("pracProgressFill").style.width = "100%";

    const en = isEn();
    const elapsedSec = Math.max(1, Math.round((Date.now() - sessionStartMs) / 1000));
    const minutes = elapsedSec / 60;
    const wpm = Math.round((correctKeystrokes / 5) / Math.max(0.05, minutes));
    const acc = totalKeystrokes > 0 ? Math.round((correctKeystrokes / totalKeystrokes) * 100) : 100;

    const grpBadge = groups.length > 1
      ? (en ? ` (Group ${groupIdx + 1}/${groups.length})` : `（第 ${groupIdx + 1} / ${groups.length} 组）`)
      : "";
    $("pracSumTitle").textContent = (en ? "Round Complete!" : "本轮练习完成！") + grpBadge;
    $("pracSumWpm").textContent = String(wpm);
    $("pracSumAcc").textContent = `${acc}%`;
    $("pracSumTime").textContent = elapsedSec >= 60 ? `${Math.floor(elapsedSec / 60)}m ${elapsedSec % 60}s` : `${elapsedSec}s`;
    $("pracSumCount").textContent = String(groupWords.length);

    const mistakes = Array.from(mistakeMap.values());
    const mBox = $("pracMistakesBox");
    const mList = $("pracMistakesList");
    const retryBtn = $("pracRetryMistakesBtn");
    if (mistakes.length) {
      mBox.hidden = false;
      retryBtn.hidden = false;
      retryBtn.innerHTML = en
        ? `Drill ${mistakes.length} Mistakes <kbd class="prac-kbd">M</kbd>`
        : `只重练错词 (${mistakes.length}) <kbd class="prac-kbd">M</kbd>`;
      $("pracMistakesTitle").textContent = en ? `Words to review (${mistakes.length})` : `本轮易错词（${mistakes.length} 词）`;
      mList.innerHTML = mistakes.map(({ rec, count }) => {
        const d = dictData[rec.word.toLowerCase()];
        const s0 = d?.senses?.[0];
        const def = en ? (s0?.en || "") : (s0?.zh || s0?.en || "");
        return `<div class="prac-mistake-row"><strong>${escapeHtml(rec.word)}</strong><span class="prac-mistake-def">${escapeHtml(def)}</span><span class="prac-mistake-cnt">${count}×</span></div>`;
      }).join("");
    } else {
      mBox.hidden = true;
      retryBtn.hidden = true;
    }

    const nextBtn = $("pracNextGroupBtn");
    const hasNext = groupIdx + 1 < groups.length;
    if (hasNext) {
      nextBtn.hidden = false;
      const nextCount = groups[groupIdx + 1].length;
      nextBtn.innerHTML = en
        ? `Next ${nextCount} Words → <kbd class="prac-kbd prac-kbd-inv">Enter</kbd>`
        : `下一组 ${nextCount} 词 → <kbd class="prac-kbd prac-kbd-inv">Enter</kbd>`;
    } else {
      nextBtn.hidden = true;
    }
    $("pracRestartBtn").innerHTML = en
      ? `Repeat Round <kbd class="prac-kbd">${hasNext ? "R" : "Enter"}</kbd>`
      : `再练本组 <kbd class="prac-kbd">${hasNext ? "R" : "Enter"}</kbd>`;
    $("pracBackDoneBtn").innerHTML = en
      ? `Back to Filter <kbd class="prac-kbd">Esc</kbd>`
      : `返回词库筛选 <kbd class="prac-kbd">Esc</kbd>`;
    if (prefs.soundFx) playBeep("done");
  }

  function goNextGroup() {
    if (groupIdx + 1 < groups.length) {
      groupIdx += 1;
      startRound(groups[groupIdx]);
    } else {
      startRound(groupWords);
    }
  }

  function handleKeyDown(e) {
    if (overlay.hidden) return;
    if (e.key === "Escape") {
      e.preventDefault();
      close();
      return;
    }

    // Full-keyboard summary navigation!
    if (isSummary) {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const k = e.key.toLowerCase();
      if (e.key === "Enter") {
        e.preventDefault();
        goNextGroup();
      } else if (k === "m" && mistakeMap.size > 0) {
        e.preventDefault();
        const mWords = Array.from(mistakeMap.values()).map((x) => x.rec);
        if (mWords.length) startRound(mWords);
      } else if (k === "r") {
        e.preventDefault();
        startRound(groupWords);
      }
      return;
    }

    // Audio replay: Control (single tap) or '
    if (e.key === "'" || (e.key === "Control" && !e.shiftKey && !e.altKey && !e.metaKey)) {
      const item = queue[qIdx];
      if (item) speakText(item.rec.word, prefs.accent);
      if (e.key === "'") e.preventDefault();
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;

    const item = queue[qIdx];
    if (!item) return;

    // Peek spelling on Tab (only effective when letters are masked)
    if (e.key === "Tab") {
      e.preventDefault();
      triggerPeek();
      return;
    }

    // Switch polysemy sense on ArrowDown
    if (e.key === "ArrowDown") {
      e.preventDefault();
      item.senseIdx += 1;
      renderStage();
      return;
    }

    if (e.key.length !== 1) return;
    e.preventDefault();

    const targetWord = item.rec.word;
    const expected = targetWord[cursor];
    if (expected === undefined) return;

    totalKeystrokes += 1;
    const normExp = expected.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    const normKey = e.key.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

    if (normKey === normExp) {
      correctKeystrokes += 1;
      cursor += 1;
      if (prefs.soundFx) playBeep("key");

      if (cursor >= targetWord.length) {
        if (cardHadError) {
          streak = 0;
          const prev = mistakeMap.get(targetWord) || { rec: item.rec, count: 0 };
          prev.count += 1;
          mistakeMap.set(targetWord, prev);
          if (!item.requeued) {
            queue.push({ rec: item.rec, senseIdx: item.senseIdx, requeued: true });
          }
        } else {
          streak += 1;
        }
        renderStage();
        if (prefs.soundFx) playBeep("done");
        setTimeout(() => {
          qIdx += 1;
          loadCurrentCard(true);
        }, 150);
      } else {
        renderStage();
      }
    } else {
      cardHadError = true;
      streak = 0;
      if (prefs.soundFx) playBeep("error");
      const activeSlot = $("pracWordSlots").querySelector(".prac-char.is-active");
      if (activeSlot) {
        activeSlot.classList.remove("is-wrong");
        void activeSlot.offsetWidth;
        activeSlot.classList.add("is-wrong");
      }
    }
  }

  document.addEventListener("keydown", handleKeyDown);

  $("pracExitBtn").onclick = close;
  $("pracBackDoneBtn").onclick = close;
  $("pracSpeakBtn").onclick = () => {
    const item = queue[qIdx];
    if (item) speakText(item.rec.word, prefs.accent);
  };
  $("pracPeekBtn").onclick = triggerPeek;
  $("pracEnToggleBtn").onclick = () => {
    prefs.showEnDef = !prefs.showEnDef;
    savePrefs(prefs);
    renderStage();
  };
  $("pracSoundFxBtn").onclick = () => {
    prefs.soundFx = !prefs.soundFx;
    savePrefs(prefs);
    syncToolbarUI();
  };
  const pracFontSelect = $("pracFontSelect");
  if (pracFontSelect) {
    pracFontSelect.onchange = () => {
      const val = pracFontSelect.value;
      if (val === "custom") {
        const input = window.prompt(
          isEn()
            ? "Enter local font family name (e.g. Fira Code, Cascadia Mono, Inter):"
            : "请输入本机已安装的字体名称（如 Fira Code、Cascadia Mono、Maple Mono、Inter）：",
          prefs.customFont || "Fira Code"
        );
        if (input && input.trim()) {
          prefs.fontPreset = "custom";
          prefs.customFont = input.trim().slice(0, 64);
          savePrefs(prefs);
        }
      } else {
        prefs.fontPreset = val;
        savePrefs(prefs);
      }
      pracFontSelect.blur();
      syncToolbarUI();
    };
  }
  const pracBoldBtn = $("pracBoldBtn");
  if (pracBoldBtn) {
    pracBoldBtn.onclick = () => {
      prefs.wordBold = !prefs.wordBold;
      savePrefs(prefs);
      pracBoldBtn.blur();
      syncToolbarUI();
    };
  }

  overlay.querySelectorAll("[data-prac-mode]").forEach((btn) => {
    btn.onclick = () => {
      prefs.mode = btn.dataset.pracMode;
      savePrefs(prefs);
      btn.blur();
      startRound(groupWords);
    };
  });
  overlay.querySelectorAll("[data-prac-accent]").forEach((btn) => {
    btn.onclick = () => {
      prefs.accent = btn.dataset.pracAccent;
      savePrefs(prefs);
      btn.blur();
      renderStage();
      const item = queue[qIdx];
      if (item) speakText(item.rec.word, prefs.accent);
    };
  });

  $("pracRetryMistakesBtn").onclick = () => {
    const mWords = Array.from(mistakeMap.values()).map((x) => x.rec);
    if (mWords.length) startRound(mWords);
  };
  $("pracRestartBtn").onclick = () => startRound(groupWords);
  $("pracNextGroupBtn").onclick = goNextGroup;

  async function open(words, meta) {
    if (!words || !words.length) return;
    if (document.activeElement && typeof document.activeElement.blur === "function") {
      document.activeElement.blur();
    }
    deckMeta = meta;
    groups = buildBalancedGroups(words, prefs.groupSize);
    groupIdx = 0;
    overlay.hidden = false;
    document.body.classList.add("is-practicing");

    $("pracStageWrap").hidden = false;
    $("pracSummaryWrap").hidden = true;
    $("pracWordSlots").innerHTML = `<span class="prac-loading">${isEn() ? "Loading dictionary & examples…" : "正在加载词典与例句…"}</span>`;

    dictData = await loadDeckDict(meta?.id || "cet46", getDataVersion());
    startRound(groups[0]);
  }

  function close() {
    clearTimeout(peekTimer);
    if (currentAudio) {
      try { currentAudio.pause(); } catch {}
      currentAudio = null;
    }
    try { if ("speechSynthesis" in window) window.speechSynthesis.cancel(); } catch {}
    overlay.hidden = true;
    document.body.classList.remove("is-practicing");
    if (onClose) onClose();
  }

  function refreshLang() {
    if (!overlay.hidden) {
      if (isSummary) showSummary();
      else renderStage();
    }
  }

  return { open, close, refreshLang };
}
