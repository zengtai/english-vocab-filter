/**
 * English Vocab Filter — Phase 1 Immersive Typing & Scaffolded Recall Engine
 * Supports:
 * - Interleaved group mastery (L1 Copy -> L2/L3 Progressive Mask -> L4 Dictation)
 * - Polysemous sense switcher + curated Heteronym contrast bar
 * - Context-aware example sentence highlighting & cloze masking
 * - Bilingual definitions (ZH + persistent collapsible EN in zh UI; EN-only in en UI)
 * - US/UK audio pronunciation (cached Audio + Web Speech API fallback) + subtle Web Audio key feedback
 */

import { isEn } from "./i18n.js?v=2.3.26";

const PRAC_PREF_KEY = "evf_practice_prefs_v1";
const dictCache = new Map();
const audioCache = new Map();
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
      };
    }
  } catch {}
  return { mode: "auto", accent: "us", showEnDef: true, soundFx: true, groupSize: 10 };
}

function savePrefs(prefs) {
  try {
    localStorage.setItem(PRAC_PREF_KEY, JSON.stringify(prefs));
  } catch {}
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

export function speakText(text, accent = "us") {
  const clean = (text || "").trim();
  if (!clean) return;
  const type = accent === "uk" ? 1 : 2;
  const cacheKey = `${type}:${clean.toLowerCase()}`;

  const fallbackTTS = () => {
    try {
      if (!("speechSynthesis" in window)) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(clean);
      u.lang = accent === "uk" ? "en-GB" : "en-US";
      u.rate = 0.96;
      window.speechSynthesis.speak(u);
    } catch {}
  };

  // For short words/phrases, use cached dictionary audio; for full sentences use Web Speech API
  if (clean.split(/\s+/).length > 4) {
    fallbackTTS();
    return;
  }

  try {
    let audio = audioCache.get(cacheKey);
    if (!audio) {
      const url = `https://dict.youdao.com/dictvoice?audio=${encodeURIComponent(clean)}&type=${type}`;
      audio = new Audio(url);
      audio.preload = "auto";
      audioCache.set(cacheKey, audio);
    }
    audio.currentTime = 0;
    const p = audio.play();
    if (p && typeof p.catch === "function") {
      p.catch(() => fallbackTTS());
    }
  } catch {
    fallbackTTS();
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

/**
 * Compute masked letter indices for L2/L3 progressive hiding.
 * Keeps first char and non-letter chars visible; hides vowels & interior letters (~45%).
 */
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
  // Ensure at least 1 letter is hidden in L2 for 2+ letter words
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
  // Match exact word or common inflected forms (s/es/ed/ing/d/r)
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
  let allWords = [];
  let deckMeta = null;
  let dictData = {};
  let groupOffset = 0;

  // Session state
  let groupWords = [];
  let passes = []; // e.g. ["L1", "L2", "L4"]
  let passIdx = 0;
  let queue = []; // [{ rec, senseIdx, requeued }]
  let qIdx = 0;
  let cursor = 0;
  let currentHidden = new Set();
  let peeking = false;
  let peekTimer = null;
  let cardHadError = false;
  let sessionStartMs = 0;
  let totalKeystrokes = 0;
  let correctKeystrokes = 0;
  let mistakeMap = new Map(); // word -> { rec, count }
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

    // Labels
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
    $("pracCounter").textContent = en
      ? `Pass ${passIdx + 1}/${passes.length} · Word ${qIdx + 1}/${queue.length}`
      : `阶段 ${passIdx + 1}/${passes.length} · 第 ${qIdx + 1}/${queue.length} 词`;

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

    // Phonetic + Heteronym badge + Irregular verb cue
    const ipa = (prefs.accent === "uk" ? (activeSense.uk || dictEntry.uk) : (activeSense.us || dictEntry.us))
      || dictEntry.us || dictEntry.uk || "";
    $("pracPhonetic").textContent = ipa;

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

    // Definition block (ZH + collapsible EN in zh UI; EN-only in en UI)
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

    // Polysemy sense switcher (when >1 senses)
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

    // Heteronym contrast reading bar
    const hetContrast = $("pracHetContrast");
    if (dictEntry.heteronym && senses.length > 1) {
      const other = senses.find((s, i) => i !== (item.senseIdx % senses.length) && (s.us !== activeSense.us || s.uk !== activeSense.uk));
      if (other) {
        hetContrast.hidden = false;
        const otherIpa = prefs.accent === "uk" ? (other.uk || other.us) : (other.us || other.uk);
        const otherMeaning = en ? other.en : other.zh;
        hetContrast.innerHTML = `<span class="prac-het-lbl">${en ? "Alt reading:" : "另读对照："}</span><strong>${escapeHtml(other.pos)}</strong> <code>${escapeHtml(otherIpa)}</code> <span>${escapeHtml(otherMeaning)}</span>`;
      } else {
        hetContrast.hidden = true;
      }
    } else {
      hetContrast.hidden = true;
    }

    // Example sentence (highlighted in L1, cloze-masked in L2/L4)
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

    // Keyboard shortcut footer hint
    $("pracShortcutHint").textContent = en
      ? "Type directly · Tab: Peek 1s · Ctrl / ': Replay audio · ↓: Switch sense · Esc: Exit"
      : "直接敲击键盘输入 · Tab 偷看提示 · Ctrl / ' 重播发音 · ↓ 切换多义项 · Esc 返回筛选";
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

    $("pracSumTitle").textContent = en ? "Round Complete!" : "本轮练习完成！";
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
      retryBtn.textContent = en ? `Drill ${mistakes.length} Mistakes` : `只重练错词 (${mistakes.length})`;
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
    const nextStart = groupOffset + groupWords.length;
    const remain = allWords.length - nextStart;
    if (remain > 0) {
      nextBtn.hidden = false;
      const nextCount = Math.min(prefs.groupSize, remain);
      nextBtn.textContent = en ? `Next ${nextCount} Words →` : `下一组 ${nextCount} 词 →`;
    } else {
      nextBtn.hidden = true;
    }
    $("pracRestartBtn").textContent = en ? "Repeat Round" : "再练本组";
    $("pracBackDoneBtn").textContent = en ? "Back to Filter" : "返回词库筛选";
    if (prefs.soundFx) playBeep("done");
  }

  function handleKeyDown(e) {
    if (overlay.hidden) return;
    if (e.key === "Escape") {
      e.preventDefault();
      close();
      return;
    }
    if (isSummary) return;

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

    // Peek spelling for 1.1s on Tab
    if (e.key === "Tab") {
      e.preventDefault();
      peeking = true;
      cardHadError = true;
      renderStage();
      clearTimeout(peekTimer);
      peekTimer = setTimeout(() => {
        peeking = false;
        renderStage();
      }, 1100);
      return;
    }

    // Switch polysemy sense on ArrowDown
    if (e.key === "ArrowDown") {
      e.preventDefault();
      item.senseIdx += 1;
      renderStage();
      return;
    }

    // Ignore non-character keys
    if (e.key.length !== 1) return;
    e.preventDefault();

    const targetWord = item.rec.word;
    const expected = targetWord[cursor];
    if (expected === undefined) return;

    totalKeystrokes += 1;
    // Accept case-insensitive match or normalized accent fallback (e.g. e for é)
    const normExp = expected.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    const normKey = e.key.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

    if (normKey === normExp) {
      correctKeystrokes += 1;
      cursor += 1;
      if (prefs.soundFx) playBeep("key");

      if (cursor >= targetWord.length) {
        if (cardHadError) {
          const prev = mistakeMap.get(targetWord) || { rec: item.rec, count: 0 };
          prev.count += 1;
          mistakeMap.set(targetWord, prev);
          if (!item.requeued) {
            queue.push({ rec: item.rec, senseIdx: item.senseIdx, requeued: true });
          }
        }
        renderStage();
        if (prefs.soundFx) playBeep("done");
        setTimeout(() => {
          qIdx += 1;
          loadCurrentCard(true);
        }, 160);
      } else {
        renderStage();
      }
    } else {
      cardHadError = true;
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

  // Wire controls
  $("pracExitBtn").onclick = close;
  $("pracBackDoneBtn").onclick = close;
  $("pracSpeakBtn").onclick = () => {
    const item = queue[qIdx];
    if (item) speakText(item.rec.word, prefs.accent);
  };
  $("pracPeekBtn").onclick = () => {
    peeking = true;
    cardHadError = true;
    renderStage();
    clearTimeout(peekTimer);
    peekTimer = setTimeout(() => {
      peeking = false;
      renderStage();
    }, 1200);
  };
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

  overlay.querySelectorAll("[data-prac-mode]").forEach((btn) => {
    btn.onclick = () => {
      prefs.mode = btn.dataset.pracMode;
      savePrefs(prefs);
      startRound(groupWords);
    };
  });
  overlay.querySelectorAll("[data-prac-accent]").forEach((btn) => {
    btn.onclick = () => {
      prefs.accent = btn.dataset.pracAccent;
      savePrefs(prefs);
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
  $("pracNextGroupBtn").onclick = () => {
    groupOffset += groupWords.length;
    const nextSlice = allWords.slice(groupOffset, groupOffset + prefs.groupSize);
    if (nextSlice.length) startRound(nextSlice);
  };

  async function open(words, meta) {
    if (!words || !words.length) return;
    allWords = words;
    deckMeta = meta;
    groupOffset = 0;
    overlay.hidden = false;
    document.body.classList.add("is-practicing");

    // Show quick loading state while fetching lazy dict JSON
    $("pracStageWrap").hidden = false;
    $("pracSummaryWrap").hidden = true;
    $("pracWordSlots").innerHTML = `<span class="prac-loading">${isEn() ? "Loading dictionary & examples…" : "正在加载词典与例句…"}</span>`;

    dictData = await loadDeckDict(meta?.id || "cet46", getDataVersion());
    startRound(allWords.slice(0, prefs.groupSize));
  }

  function close() {
    clearTimeout(peekTimer);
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
