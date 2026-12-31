/**
 * English Vocab Filter — Immersive Typing & Scaffolded Recall Engine (v2.5.0)
 * - Standard mode: L1 Guided Copy -> L2 Progressive Mask -> L4 Dictation
 * - Irregular Verbs mode: 3-Form Horizontal Track (Base -> Past -> Past Participle)
 *   with tense-linked bilingual examples, tense signal cue highlighting,
 *   L2/L4 base-anchor focusing on Past & P.P., and US/UK dual-form tolerant grading
 * - Balanced group partitioning, full keyboard summary shortcuts, KeySeki CDN audio
 */

import { pickSenseForFilter, resolveIrrForms, splitIrrVariants } from "./core.js?v=2.6.4";
import { isEn } from "./i18n.js?v=2.6.4";

const PRAC_PREF_KEY = "evf_practice_prefs_v1";
const AUDIO_CDN_BASE = "https://audio.keyseki.com/v3";
const dictCache = new Map();
const audioCache = new Map();
const missingCdnKeys = new Set();
let currentAudio = null;
let audioCtx = null;
let ttsActive = false;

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
        wordBold: p.wordBold !== false,
      };
    }
  } catch {}
  return { mode: "auto", accent: "us", showEnDef: true, soundFx: true, groupSize: 10, wordBold: true };
}

function savePrefs(prefs) {
  try {
    localStorage.setItem(PRAC_PREF_KEY, JSON.stringify(prefs));
  } catch {}
}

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

function buildKeysekiAudioUrl(text, accent = "us", customSlug = "") {
  const locale = accent === "uk" ? "en-GB" : "en-US";
  const slug = customSlug
    ? customSlug.trim().toLowerCase()
    : (text || "").trim().toLowerCase().replace(/\s+/g, "_");
  return `${AUDIO_CDN_BASE}/${locale}/${encodeURIComponent(slug)}.mp3`;
}

function isAmbiguousHeteronymFallback(clean, customSlug, fallbackText) {
  if (!customSlug || !customSlug.includes("__")) return false;
  const fb = (fallbackText || clean).trim().toLowerCase();
  return !fb || fb === clean.toLowerCase();
}

function preloadWordAudio(text, accent = "us", opts = {}) {
  const clean = (text || "").trim();
  const slug = (opts?.audioSlug || "").trim().toLowerCase();
  if (!slug && (!clean || clean.split(/\s+/).length > 4)) return;
  const key = `ks:${accent}:${slug || clean.toLowerCase()}`;
  if (missingCdnKeys.has(key) || audioCache.has(key)) return;
  try {
    const audio = new Audio(buildKeysekiAudioUrl(clean, accent, slug));
    audio.preload = "auto";
    audio.addEventListener("error", () => {
      missingCdnKeys.add(key);
      audioCache.delete(key);
      if (slug && !isAmbiguousHeteronymFallback(clean, slug, opts?.fallbackText)) {
        const fb = (opts?.fallbackText || clean).trim();
        if (fb) preloadWordAudio(fb, accent);
      }
    }, { once: true });
    audioCache.set(key, audio);
  } catch {}
}

export function speakText(text, accent = "us", opts = {}) {
  const clean = (text || "").trim();
  const customSlug = (opts?.audioSlug || "").trim().toLowerCase();
  const fallbackText = (opts?.fallbackText || clean).trim();
  if (!clean && !customSlug) return;

  if (currentAudio) {
    try {
      currentAudio.pause();
      currentAudio.currentTime = 0;
    } catch {}
    currentAudio = null;
  }
  if (ttsActive) {
    ttsActive = false;
    try {
      if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    } catch {}
  }

  const contextEx = (opts?.contextEx || "").trim();
  const speakWord = fallbackText || clean;
  const ambiguousFallback = isAmbiguousHeteronymFallback(clean, customSlug, fallbackText);

  const fallbackTTS = (overrideText = "") => {
    const ttsText = (overrideText || speakWord).trim();
    if (!ttsText) return;
    try {
      if (!("speechSynthesis" in window)) return;
      ttsActive = true;
      const u = new SpeechSynthesisUtterance(ttsText);
      u.lang = accent === "uk" ? "en-GB" : "en-US";
      const voice = pickPreferredVoice(accent);
      if (voice) u.voice = voice;
      u.rate = 0.96;
      u.onend = () => { ttsActive = false; };
      u.onerror = () => { ttsActive = false; };
      window.speechSynthesis.speak(u);
    } catch {
      ttsActive = false;
    }
  };

  if (!customSlug && speakWord.split(/\s+/).length > 4) {
    fallbackTTS();
    return;
  }

  const playYoudaoFallback = () => {
    const type = accent === "uk" ? 1 : 2;
    const yKey = `yd:${type}:${speakWord.toLowerCase()}`;
    try {
      let yAudio = audioCache.get(yKey);
      if (!yAudio) {
        yAudio = new Audio(`https://dict.youdao.com/dictvoice?audio=${encodeURIComponent(speakWord)}&type=${type}`);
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

  const playCdnBySlug = (slugOrWord, isCustom, onMiss) => {
    const ksKey = `ks:${accent}:${slugOrWord.toLowerCase()}`;
    if (missingCdnKeys.has(ksKey)) {
      onMiss();
      return;
    }
    try {
      let audio = audioCache.get(ksKey);
      if (!audio) {
        audio = new Audio(buildKeysekiAudioUrl(slugOrWord, accent, isCustom ? slugOrWord : ""));
        audio.preload = "auto";
        audioCache.set(ksKey, audio);
      }
      const onErr = () => {
        missingCdnKeys.add(ksKey);
        audioCache.delete(ksKey);
        if (currentAudio === audio) onMiss();
      };
      audio.onerror = onErr;
      currentAudio = audio;
      audio.currentTime = 0;
      const p = audio.play();
      if (p && typeof p.catch === "function") {
        p.catch(() => onErr());
      }
    } catch {
      onMiss();
    }
  };

  if (customSlug) {
    // 1. Try sense-specific heteronym slug first (e.g. bass__n1.mp3, record__v.mp3, read__past.mp3)
    // 2. If fallbackText is explicitly disambiguated (e.g. "red" for read__past), allow CDN -> Youdao -> TTS
    // 3. Otherwise NEVER fall back to the ambiguous bare headword (e.g. "bass"), which risks the wrong reading;
    //    only speak the sense's own context example sentence via TTS when available.
    playCdnBySlug(customSlug, true, () => {
      if (!ambiguousFallback) {
        playCdnBySlug(speakWord, false, playYoudaoFallback);
      } else if (contextEx) {
        fallbackTTS(contextEx);
      } else if (typeof opts?.onMissingAudio === "function") {
        opts.onMissingAudio(customSlug);
      }
    });
  } else {
    playCdnBySlug(speakWord, false, playYoudaoFallback);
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

function buildExampleHtml(example, targetWords, shouldMask, cueText = "") {
  if (!example) return "";
  const targets = (Array.isArray(targetWords) ? targetWords : [targetWords]).filter(Boolean);
  let html = escapeHtml(example);

  // Highlight tense signal cue first (if it doesn't collide with the target word)
  const cue = (cueText || "").trim();
  const cueLower = cue.toLowerCase();
  const targetsLower = targets.map((t) => t.toLowerCase());
  if (cue && !targetsLower.includes(cueLower)) {
    const escCue = escapeHtml(cue).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const cueRe = new RegExp(`\\b(${escCue})\\b`, "i");
    html = html.replace(cueRe, '<span class="prac-cue-mark">$1</span>');
  }

  if (!targets.length) return html;
  const patterns = [];
  for (const w of targets) {
    const esc = escapeHtml(w.trim()).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    if (!esc) continue;
    const stem = w.length > 4 && /[ey]$/i.test(w) ? esc.slice(0, -1) : esc;
    patterns.push(`${esc}(?:s|es|ed|ing|d)?`, `${stem}(?:ies|ied|ing|ed|es|er|est)`);
  }
  if (!patterns.length) return html;
  const re = new RegExp(`\\b(${patterns.join("|")})\\b`, "gi");
  // Avoid replacing inside HTML tags
  return html.replace(/(<[^>]+>)|([^<]+)/g, (m, tag, text) => {
    if (tag) return tag;
    return text.replace(re, (wMatch) => (
      shouldMask
        ? '<span class="prac-cloze" aria-label="blank">______</span>'
        : `<mark class="prac-ex-mark">${wMatch}</mark>`
    ));
  });
}

function shuffleArray(arr) {
  const copy = [...arr];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

// Bilingual usage distinction notes for the 24 dual-form irregular verbs
// Keyed by "<base>:<alt_variant>" so switching US/UK accent or typing either variant
// always explains the other form accurately.
const IRR_ALT_NOTES = {
  // 1. US vs UK preference (12 verbs)
  "burn:burnt": { zh: "英常用", en: "UK pref." },
  "burn:burned": { zh: "美常用", en: "US pref." },
  "dive:dove": { zh: "美常用", en: "US pref." },
  "dive:dived": { zh: "英常用", en: "UK pref." },
  "dream:dreamt": { zh: "英常用", en: "UK pref." },
  "dream:dreamed": { zh: "美常用", en: "US pref." },
  "get:got": { zh: "英常用", en: "UK pref." },
  "get:gotten": { zh: "美常用", en: "US pref." },
  "lean:leant": { zh: "英常用", en: "UK pref." },
  "lean:leaned": { zh: "美常用", en: "US pref." },
  "leap:leapt": { zh: "英常用", en: "UK pref." },
  "leap:leaped": { zh: "美常用", en: "US pref." },
  "learn:learnt": { zh: "英常用", en: "UK pref." },
  "learn:learned": { zh: "美常用", en: "US pref." },
  "prove:proved": { zh: "英/动词常用", en: "UK / verb" },
  "prove:proven": { zh: "美/定语常用", en: "US / adj." },
  "saw:sawn": { zh: "英/被动定语常用，如 sawn wood", en: "UK / passive & adj." },
  "saw:sawed": { zh: "美常用", en: "US pref." },
  "smell:smelt": { zh: "英常用", en: "UK pref." },
  "smell:smelled": { zh: "美常用", en: "US pref." },
  "spell:spelt": { zh: "英常用", en: "UK pref." },
  "spell:spelled": { zh: "美常用", en: "US pref." },
  "spoil:spoilt": { zh: "英常用", en: "UK pref." },
  "spoil:spoiled": { zh: "美常用", en: "US pref." },

  // 2. Semantic / grammatical distinction (4 verbs)
  "bear:borne": { zh: "承担/忍受；born 表出生", en: "carried; born = birth" },
  "bear:born": { zh: "仅用于被动表出生 (be born)", en: "only passive for birth (be born)" },
  "clothe:clad": { zh: "文学/复合定语，如 snow-clad", en: "literary / adj." },
  "clothe:clothed": { zh: "日常穿衣常用", en: "everyday verb" },
  "light:lighted": { zh: "多作前置定语，如 a lighted candle", en: "attributive adj." },
  "light:lit": { zh: "日常点燃/照亮常用", en: "everyday verb" },
  "speed:speeded": { zh: "常用于 speed up / 超速", en: "speed up / speeding" },
  "speed:sped": { zh: "疾驰/飞速行驶常用", en: "moved fast" },

  // 3. Frequency / adjectival nuance (8 verbs)
  "dwell:dwelled": { zh: "规则形，美式亦用", en: "regular / US alt." },
  "dwell:dwelt": { zh: "较常用", en: "more common" },
  "kneel:kneeled": { zh: "规则形，美式亦用", en: "regular / US alt." },
  "kneel:knelt": { zh: "较常用", en: "more common" },
  "knit:knit": { zh: "引申/紧锁常用，如 knit brows", en: "figurative / tight-knit" },
  "knit:knitted": { zh: "编织衣物常用", en: "for knitting clothes" },
  "mow:mown": { zh: "多作被动/定语，如 freshly mown", en: "passive / adj." },
  "mow:mowed": { zh: "完成时动词常用", en: "active verb" },
  "sew:sewed": { zh: "规则形", en: "regular alt." },
  "sew:sewn": { zh: "被动/定语常用", en: "passive / adj." },
  "sow:sowed": { zh: "规则形", en: "regular alt." },
  "sow:sown": { zh: "被动/定语常用", en: "passive / adj." },
  "swell:swelled": { zh: "多指数量增长", en: "increased in number" },
  "swell:swollen": { zh: "肿胀/定语常用", en: "puffed up / adj." },
  "wet:wetted": { zh: "刻意弄湿/书面", en: "deliberate / formal" },
  "wet:wet": { zh: "日常最常用", en: "most common" },
};

function formatIrrAltNote(baseWord, altForms, en) {
  if (!altForms || !altForms.length) return "";
  const baseL = (baseWord || "").toLowerCase();
  const parts = altForms.map((v) => {
    const info = IRR_ALT_NOTES[`${baseL}:${v.toLowerCase()}`];
    if (!info) return v;
    const desc = en ? info.en : info.zh;
    return en ? `${v} (${desc})` : `${v}（${desc}）`;
  });
  return en ? `or ${parts.join(" / ")}` : `另作 ${parts.join(" / ")}`;
}

function computeDisplayedPattern(steps) {
  if (!steps || steps.length < 2) return "";
  if (steps.length === 2) return "Modal";
  const b = (steps[0].target || "").toLowerCase();
  // For `be` (4 slots: be / was / were / been), pattern is ABC
  if (steps.length >= 4) return "ABC";
  const p = (steps[1].target || "").toLowerCase();
  const pp = (steps[2].target || "").toLowerCase();
  if (b === p && p === pp) return "AAA";
  if (b === p && p !== pp) return "AAB";
  if (b !== p && p === pp) return "ABB";
  if (b === pp && b !== p) return "ABA";
  return "ABC";
}

function buildIrrSteps(rec, accent = "us") {
  if ((rec.word || "").toLowerCase() === "be") {
    return [
      { key: "base", target: "be", variants: ["be"], altNote: "", hintZh: "现在时 am/is/are", hintEn: "am / is / are" },
      { key: "past_sg", target: "was", variants: ["was"], altNote: "", hintZh: "对应 am / is", hintEn: "← am / is" },
      { key: "past_pl", target: "were", variants: ["were"], altNote: "", hintZh: "对应 are", hintEn: "← are" },
      { key: "pp", target: "been", variants: ["been"], altNote: "" },
    ];
  }
  const resolved = resolveIrrForms(rec, accent);
  const allPast = splitIrrVariants(rec.irr_past);
  const allPp = splitIrrVariants(rec.irr_pp);

  const pastPrimary = splitIrrVariants(resolved.past)[0] || allPast[0] || "";
  const ppPrimary = splitIrrVariants(resolved.pp)[0] || allPp[0] || "";

  const steps = [
    { key: "base", target: rec.word, variants: [rec.word], altNote: "" },
  ];
  if (pastPrimary) {
    const variants = [pastPrimary, ...allPast.filter((v) => v.toLowerCase() !== pastPrimary.toLowerCase())];
    steps.push({
      key: "past",
      target: pastPrimary,
      variants,
      altNote: variants.length > 1 ? variants.slice(1).join(" / ") : "",
    });
  }
  if (ppPrimary) {
    const variants = [ppPrimary, ...allPp.filter((v) => v.toLowerCase() !== ppPrimary.toLowerCase())];
    steps.push({
      key: "pp",
      target: ppPrimary,
      variants,
      altNote: variants.length > 1 ? variants.slice(1).join(" / ") : "",
    });
  }
  return steps;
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
  let activeFilterPos = []; // POS filter context passed from workbench (e.g. ["prep."])
  let passes = [];
  let passIdx = 0;
  let queue = [];
  let qIdx = 0;
  let irrSteps = [];       // Non-empty when practicing irregular_verbs deck
  let irrStepIdx = 0;      // Active form index in irrSteps (0=base, 1=past, 2=pp)
  let previewTenseKey = ""; // Optional manual tense example preview override
  let cursor = 0;
  let currentHidden = new Set();
  let peeking = false;
  let peekTimer = null;
  let advanceTimer = null;
  let speakTimer = null;
  let activeSlotChars = [];
  let lastWordWeight = "";
  let lastToolbarLang = "";
  let cardHadError = false;
  let sessionStartMs = 0;
  let totalKeystrokes = 0;
  let correctKeystrokes = 0;
  let streak = 0;
  let mistakeMap = new Map();
  let isSummary = false;

  const $ = (id) => document.getElementById(id);

  function isIrrMode() {
    return Boolean(deckMeta?.isIrregularDeck);
  }

  function getActiveTargetWord() {
    if (isIrrMode() && irrSteps[irrStepIdx]) {
      return irrSteps[irrStepIdx].target;
    }
    return queue[qIdx]?.rec?.word || "";
  }

  function getAudioSpecForStep(rec, stepObj, senseIdx = 0) {
    if (!rec) return { text: "", opts: {} };
    const dictEntry = dictData[rec.word.toLowerCase()] || {};
    if (!isIrrMode() || !stepObj) {
      const senses = Array.isArray(dictEntry.senses) ? dictEntry.senses : [];
      const activeSense = senses.length ? senses[senseIdx % senses.length] : null;
      const audioSlug = activeSense?.audio || "";
      const fallbackText = activeSense?.audioFallback || rec.word;
      const contextEx = activeSense?.ex || "";
      return {
        text: rec.word,
        opts: audioSlug ? { audioSlug, fallbackText, contextEx } : {},
      };
    }
    const formObj = dictEntry.forms?.[stepObj.key];
    const tl = (stepObj.target || "").toLowerCase();
    const audioSlug = formObj?.audioMap?.[tl] || formObj?.audio || "";
    const fallbackText = formObj?.audioFallback || stepObj.target;
    return {
      text: stepObj.target,
      opts: audioSlug ? { audioSlug, fallbackText } : {},
    };
  }

  function speakActiveTarget() {
    const item = queue[qIdx];
    if (!item) return;
    const spec = getAudioSpecForStep(item.rec, irrSteps[irrStepIdx], item.senseIdx || 0);
    if (!spec.text) return;
    clearTimeout(speakTimer);
    speakTimer = setTimeout(() => {
      if (!overlay.hidden) speakText(spec.text, prefs.accent, spec.opts);
    }, 0);
  }

  function stageLabel(stage) {
    const en = isEn();
    if (isIrrMode()) {
      if (stage === "L1") return en ? "L1 · 3-Form Guided" : "L1 · 三态显词连打";
      if (stage === "L2") return en ? "L2 · Past & P.P. Mask" : "L2 · 后两态遮蔽";
      return en ? "L4 · Past & P.P. Dictation" : "L4 · 后两态语境默写";
    }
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

  function clearTimers() {
    clearTimeout(peekTimer);
    clearTimeout(advanceTimer);
    clearTimeout(speakTimer);
    advanceTimer = null;
  }

  function startRound(wordsSlice) {
    clearTimers();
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

  function pickInitialSense(word, filterPos) {
    const dictEntry = dictData[(word || "").toLowerCase()] || {};
    const picked = pickSenseForFilter(dictEntry, filterPos);
    return { senseIdx: picked.senseIdx, missingPos: picked.missingPos };
  }

  function startPass(idx) {
    clearTimers();
    passIdx = idx;
    const baseList = idx === 0 ? groupWords : shuffleArray(groupWords);
    queue = baseList.map((rec) => {
      const picked = isIrrMode() ? { senseIdx: 0, missingPos: "" } : pickInitialSense(rec.word, activeFilterPos);
      return {
        rec,
        senseIdx: picked.senseIdx,
        missingPos: picked.missingPos,
        requeued: false,
      };
    });
    qIdx = 0;
    loadCurrentCard(true);
  }

  function loadCurrentCard(autoSpeak = true) {
    clearTimers();
    peeking = false;
    cursor = 0;
    cardHadError = false;
    previewTenseKey = "";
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
    if (isIrrMode()) {
      irrSteps = buildIrrSteps(item.rec, prefs.accent);
      // In L2/L4, Base (index 0) serves as the prompt anchor; start typing directly on Past (index 1)!
      irrStepIdx = (stage !== "L1" && irrSteps.length > 1) ? 1 : 0;
      currentHidden = buildHiddenSet(irrSteps[irrStepIdx].target, stage);
    } else {
      irrSteps = [];
      irrStepIdx = 0;
      currentHidden = buildHiddenSet(item.rec.word, stage);
    }

    renderStage();
    if (autoSpeak) {
      speakActiveTarget();
    }

    // Preload next form or next word audio
    if (isIrrMode()) {
      irrSteps.slice(irrStepIdx + 1).forEach((st) => {
        const spec = getAudioSpecForStep(item.rec, st);
        preloadWordAudio(spec.text, prefs.accent, spec.opts);
      });
    }
    const nextItem = queue[qIdx + 1];
    if (nextItem) {
      if (isIrrMode()) {
        const nextSteps = buildIrrSteps(nextItem.rec, prefs.accent);
        const firstIdx = (stage !== "L1" && nextSteps.length > 1) ? 1 : 0;
        const spec = getAudioSpecForStep(nextItem.rec, nextSteps[firstIdx]);
        preloadWordAudio(spec.text, prefs.accent, spec.opts);
      } else {
        preloadWordAudio(nextItem.rec.word, prefs.accent);
      }
    }
  }

  function triggerPeek() {
    const stage = passes[passIdx];
    if (stage === "L1") return;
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

    const nextWeight = prefs.wordBold ? "700" : "500";
    if (lastWordWeight !== nextWeight) {
      overlay.style.setProperty("--prac-word-weight", nextWeight);
      lastWordWeight = nextWeight;
    }

    const boldBtn = $("pracBoldBtn");
    if (boldBtn) {
      boldBtn.classList.toggle("active", prefs.wordBold);
      boldBtn.setAttribute("aria-pressed", prefs.wordBold ? "true" : "false");
      boldBtn.title = en
        ? (prefs.wordBold ? "Bold ON (700)" : "Bold OFF (500)")
        : (prefs.wordBold ? "粗体：开 (700)" : "粗体：关 (500)");
    }

    const langKey = en ? "en" : "zh";
    if (lastToolbarLang !== langKey) {
      const modeMap = en
        ? { auto: "Auto (L1→L4)", copy: "Copy", mask: "Mask", dictate: "Dictate" }
        : { auto: "自动递进", copy: "跟打", mask: "遮蔽", dictate: "默写" };
      overlay.querySelectorAll("[data-prac-mode]").forEach((b) => {
        b.textContent = modeMap[b.dataset.pracMode] || b.dataset.pracMode;
      });
      const exitLbl = $("pracExitLabel");
      if (exitLbl) exitLbl.textContent = en ? "Back to Filter" : "返回筛选";
      lastToolbarLang = langKey;
    }
  }

  function getLenTier(maxWordLen, isIrr) {
    if (isIrr) {
      if (maxWordLen >= 11) return "xl";
      if (maxWordLen >= 9) return "lg";
      if (maxWordLen >= 7) return "md";
      return "sm";
    }
    if (maxWordLen >= 16) return "xl";
    if (maxWordLen >= 13) return "lg";
    if (maxWordLen >= 10) return "md";
    return "sm";
  }

  function renderLetterChars(targetStr, curIdx, hiddenSet, forceVisible = false, allDone = false, collect = null) {
    const frag = document.createDocumentFragment();
    const hasSpaces = targetStr.includes(" ");
    let currentGroup = null;
    const ensureGroup = () => {
      if (!hasSpaces) return frag;
      if (!currentGroup) {
        currentGroup = document.createElement("span");
        currentGroup.className = "prac-word-group";
        frag.appendChild(currentGroup);
      }
      return currentGroup;
    };

    for (let i = 0; i < targetStr.length; i++) {
      const ch = targetStr[i];
      const sp = document.createElement("span");
      sp.className = "prac-char";
      if (ch === " ") {
        currentGroup = null;
        sp.classList.add("is-space");
        sp.textContent = "␣";
        frag.appendChild(sp);
      } else {
        if (allDone || i < curIdx) {
          sp.classList.add("is-done");
          sp.textContent = ch;
        } else if (i === curIdx) {
          sp.classList.add("is-active");
          const masked = !forceVisible && hiddenSet.has(i) && !peeking;
          if (masked) {
            sp.classList.add("is-masked");
            sp.textContent = "_";
          } else {
            sp.textContent = ch;
          }
        } else {
          const masked = !forceVisible && hiddenSet.has(i) && !peeking;
          if (masked) {
            sp.classList.add("is-masked");
            sp.textContent = "_";
          } else {
            sp.textContent = ch;
          }
        }
        ensureGroup().appendChild(sp);
      }
      if (collect) collect.push(sp);
    }
    return frag;
  }

  /** Fast O(1) cursor update on normal keystrokes — touches only 2 DOM spans, zero layout/style thrash */
  function updateCursorDOM(prevIdx, nextIdx) {
    const targetWord = getActiveTargetWord();
    const prevEl = activeSlotChars[prevIdx];
    if (prevEl) {
      prevEl.classList.remove("is-active", "is-masked", "is-wrong");
      const ch = targetWord[prevIdx];
      if (ch === " ") {
        prevEl.classList.add("is-space");
        prevEl.textContent = "␣";
      } else {
        prevEl.classList.add("is-done");
        prevEl.textContent = ch ?? "";
      }
    }
    const nextEl = activeSlotChars[nextIdx];
    if (nextEl) {
      nextEl.classList.remove("is-wrong");
      nextEl.classList.add("is-active");
      const masked = currentHidden.has(nextIdx) && !peeking && targetWord[nextIdx] !== " ";
      if (masked) {
        nextEl.classList.add("is-masked");
        nextEl.textContent = "_";
      } else {
        nextEl.classList.remove("is-masked");
        nextEl.textContent = targetWord[nextIdx] === " " ? "␣" : (targetWord[nextIdx] ?? "");
      }
    }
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
    const irrMode = isIrrMode();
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

    // Main word display: standard single word OR Irregular 3-Form Horizontal Track
    const stageWrap = $("pracStageWrap");
    stageWrap.classList.toggle("is-irr", irrMode);
    const wordEl = $("pracWordSlots");
    const trackEl = $("pracIrrTrack");
    activeSlotChars = [];
    if (irrMode) {
      wordEl.hidden = true;
      trackEl.hidden = false;
      const maxIrrLen = Math.max(1, ...irrSteps.map((s) => (s.target || "").length));
      trackEl.dataset.lenTier = getLenTier(maxIrrLen, true);
      trackEl.style.setProperty("--irr-cols", String(Math.max(1, irrSteps.length)));
      const tFrag = document.createDocumentFragment();
      const labels = en
        ? { base: "Base", past: "Past Simple", past_sg: "Past (sg.)", past_pl: "Past (pl.)", pp: "Past Participle" }
        : { base: "原形", past: "过去式", past_sg: "过去式·单数", past_pl: "过去式·复数", pp: "过去分词" };
      irrSteps.forEach((st, idx) => {
        const box = document.createElement("div");
        box.className = "prac-irr-box";
        const isAnchor = stage !== "L1" && idx === 0;
        const isDone = !isAnchor && idx < irrStepIdx;
        const isActive = idx === irrStepIdx;
        if (isAnchor) box.classList.add("is-anchor");
        else if (isDone) box.classList.add("is-done");
        else if (isActive) box.classList.add("is-active");
        else box.classList.add("is-pending");

        const lbl = document.createElement("div");
        lbl.className = "prac-irr-box-label";
        lbl.textContent = `${isDone ? "✓ " : ""}${labels[st.key] || st.key}`;
        box.appendChild(lbl);

        const wDiv = document.createElement("div");
        wDiv.className = "prac-irr-box-word";
        if (isAnchor) {
          wDiv.appendChild(renderLetterChars(st.target, st.target.length, new Set(), true, false));
        } else if (isDone) {
          wDiv.appendChild(renderLetterChars(st.target, st.target.length, new Set(), true, true));
        } else if (isActive) {
          wDiv.appendChild(renderLetterChars(st.target, cursor, currentHidden, false, false, activeSlotChars));
        } else {
          const futureHidden = buildHiddenSet(st.target, stage);
          wDiv.appendChild(renderLetterChars(st.target, -1, futureHidden, false, false));
        }
        box.appendChild(wDiv);

        if (st.hintZh || st.hintEn) {
          const hint = document.createElement("span");
          hint.className = "prac-irr-alt-note";
          hint.textContent = en ? (st.hintEn || st.hintZh) : (st.hintZh || st.hintEn);
          box.appendChild(hint);
        } else if (st.variants && st.variants.length > 1 && (stage === "L1" || isDone || peeking)) {
          const others = st.variants.filter((v) => v.toLowerCase() !== (st.target || "").toLowerCase());
          const noteText = formatIrrAltNote(rec.word, others, en);
          if (noteText) {
            const alt = document.createElement("span");
            alt.className = "prac-irr-alt-note";
            alt.textContent = noteText;
            box.appendChild(alt);
          }
        }
        tFrag.appendChild(box);
      });
      trackEl.replaceChildren(tFrag);
    } else {
      wordEl.hidden = false;
      trackEl.hidden = true;
      const maxSegLen = Math.max(1, ...word.split(/\s+/).map((seg) => seg.length));
      wordEl.dataset.lenTier = getLenTier(maxSegLen, false);
      wordEl.replaceChildren(renderLetterChars(word, cursor, currentHidden, false, false, activeSlotChars));
    }

    // Phonetic + Speak + Context-aware Peek (dynamically switches per tense/variant in Irregular mode!)
    let ipa = "";
    if (irrMode && irrSteps[irrStepIdx] && dictEntry.forms) {
      const curStep = irrSteps[irrStepIdx];
      const fObj = dictEntry.forms[curStep.key];
      const tl = (curStep.target || "").toLowerCase();
      const varIpa = fObj?.ipa?.[tl];
      if (varIpa) {
        ipa = (prefs.accent === "uk" ? (varIpa.uk || varIpa.us) : (varIpa.us || varIpa.uk)) || "";
      } else if (fObj) {
        ipa = (prefs.accent === "uk" ? (fObj.uk || fObj.us) : (fObj.us || fObj.uk)) || "";
      }
    }
    if (!ipa) {
      ipa = (prefs.accent === "uk" ? (activeSense.uk || dictEntry.uk) : (activeSense.us || dictEntry.us))
        || dictEntry.us || dictEntry.uk || "";
    }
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
      const showCue = stage === "L1" || peeking;
      if (irrMode && showCue) {
        irrCue.hidden = false;
        if (rec.irr_pattern === "Modal") {
          irrCue.textContent = en ? "Modal verb (no P.P.)" : "情态动词（无过去分词）";
        } else {
          const shownPat = computeDisplayedPattern(irrSteps) || rec.irr_pattern;
          if (shownPat !== rec.irr_pattern) {
            const altPatLabel = rec.irr_pattern;
            irrCue.textContent = en
              ? `Shown ${shownPat} · Classic irregular: ${altPatLabel}`
              : `当前 ${shownPat} · 经典不规则形为 ${altPatLabel}`;
          } else {
            irrCue.textContent = en ? `Pattern ${shownPat}` : `${shownPat} 变形规律`;
          }
        }
      } else if (!irrMode && rec.is_irregular && rec.irr_past && showCue) {
        irrCue.hidden = false;
        irrCue.textContent = `${rec.irr_pattern}: ${rec.word} → ${rec.irr_past} → ${rec.irr_pp}`;
      } else {
        irrCue.hidden = true;
      }
    }

    // Explicit notice when filtered POS has no dedicated sense yet in the dictionary
    const posNoticeEl = $("pracPosNotice");
    if (posNoticeEl) {
      if (!irrMode && item.missingPos) {
        posNoticeEl.hidden = false;
        posNoticeEl.textContent = en
          ? `No dedicated "${item.missingPos}" sense in dictionary yet — showing another common sense.`
          : `当前词典暂无「${item.missingPos}」独立释义，暂展示其他常用义项。`;
      } else {
        posNoticeEl.hidden = true;
        posNoticeEl.textContent = "";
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
      // Strictly keep definition bound to the active sense (no cross-sense fallback)
      const enDef = activeSense.en || "";
      enRow.hidden = !enDef;
      enEl.textContent = enDef;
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
    if (!irrMode && senses.length > 1) {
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
          item.missingPos = "";
          renderStage();
          if (dictEntry.heteronym) speakActiveTarget();
        };
        sFrag.appendChild(b);
      });
      senseBar.replaceChildren(sFrag);
    } else {
      senseBar.hidden = true;
    }

    // Heteronym contrast bar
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

    // Example sentence (in Irregular mode: linked to active tense with tense badge + cue highlight!)
    const exBox = $("pracExampleBox");
    const tenseBar = $("pracTenseBar");
    if (irrMode && dictEntry.forms) {
      const activeKey = previewTenseKey || irrSteps[irrStepIdx]?.key || "base";
      const formObj = dictEntry.forms[activeKey] || dictEntry.forms.base;
      const activeStepObj = irrSteps.find((s) => s.key === activeKey) || irrSteps[irrStepIdx];
      const tenseBadgeMap = en
        ? {
            base: "Base · Present",
            past: "Past Simple",
            past_sg: "Past Simple · Singular (I / he / she / it)",
            past_pl: "Past Simple · Plural (you / we / they)",
            pp: "Past Participle · Perfect/Passive",
          }
        : {
            base: "原形 · 一般现在",
            past: "过去式 · 一般过去",
            past_sg: "过去式·单数 (I / he / she / it)",
            past_pl: "过去式·复数 (you / we / they)",
            pp: "过去分词 · 完成/被动",
          };
      const tabShortMap = en
        ? { base: "Base", past: "Past", past_sg: "was", past_pl: "were", pp: "P.P." }
        : { base: "原形", past: "过去", past_sg: "过去·单", past_pl: "过去·复", pp: "分词" };

      tenseBar.hidden = false;
      $("pracTenseBadge").textContent = tenseBadgeMap[activeKey] || activeKey;
      const tabsEl = $("pracTenseTabs");
      const tabFrag = document.createDocumentFragment();
      irrSteps.forEach((st) => {
        const tb = document.createElement("button");
        tb.type = "button";
        tb.className = "prac-tense-tab" + (st.key === activeKey ? " active" : "");
        tb.textContent = tabShortMap[st.key] || st.key;
        tb.onclick = () => {
          previewTenseKey = st.key;
          renderStage();
        };
        tabFrag.appendChild(tb);
      });
      tabsEl.replaceChildren(tabFrag);

      if (formObj?.ex) {
        exBox.hidden = false;
        const shouldMask = stage !== "L1" && !peeking && activeKey !== "base";
        const targets = activeStepObj ? activeStepObj.variants : [word];
        $("pracExampleEn").innerHTML = buildExampleHtml(formObj.ex, targets, shouldMask, formObj.cue || "");
        const exZhEl = $("pracExampleZh");
        if (!en && formObj.ex_zh) {
          exZhEl.hidden = false;
          exZhEl.textContent = formObj.ex_zh;
        } else {
          exZhEl.hidden = true;
        }
      } else {
        exBox.hidden = true;
      }
    } else {
      tenseBar.hidden = true;
      // Strictly bind example and its Chinese translation to the active sense (never borrow another sense's example)
      const exText = activeSense.ex || "";
      const exZh = exText ? (activeSense.ex_zh || "") : "";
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
    }

    const peekHint = stage === "L1" ? "" : (en ? " · Tab: Peek" : " · Tab 偷看提示");
    const extraHint = irrMode ? "" : (en ? " · ↓: Switch sense" : " · ↓ 切换多义项");
    $("pracShortcutHint").textContent = en
      ? `Type directly${peekHint} · Ctrl / ': Replay audio${extraHint} · Esc: Exit`
      : `直接敲击键盘输入${peekHint} · Ctrl / ' 重播发音${extraHint} · Esc 返回筛选`;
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
        const sPicked = isIrrMode() ? null : pickSenseForFilter(d, activeFilterPos).sense;
        const def = isIrrMode()
          ? `${rec.irr_past} → ${rec.irr_pp}`
          : (en ? (sPicked?.en || "") : (sPicked?.zh || sPicked?.en || ""));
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
    // Guard against background inputs retaining focus while Practice is open
    const activeEl = document.activeElement;
    if (
      activeEl &&
      !overlay.contains(activeEl) &&
      (activeEl.tagName === "INPUT" || activeEl.tagName === "TEXTAREA" || activeEl.tagName === "SELECT")
    ) {
      activeEl.blur();
    }
    if (e.key === "Escape") {
      e.preventDefault();
      close();
      return;
    }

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

    if (e.key === "'" || (e.key === "Control" && !e.shiftKey && !e.altKey && !e.metaKey)) {
      speakActiveTarget();
      if (e.key === "'") e.preventDefault();
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;

    const item = queue[qIdx];
    if (!item) return;

    if (e.key === "Tab") {
      e.preventDefault();
      triggerPeek();
      return;
    }

    if (e.key === "ArrowDown" && !isIrrMode()) {
      e.preventDefault();
      item.senseIdx += 1;
      item.missingPos = "";
      renderStage();
      const dEntry = dictData[item.rec.word.toLowerCase()];
      if (dEntry?.heteronym) speakActiveTarget();
      return;
    }

    if (e.key.length !== 1) return;
    e.preventDefault();

    let targetWord = getActiveTargetWord();
    const expected = targetWord[cursor];
    if (expected === undefined) return;

    totalKeystrokes += 1;
    const norm = (ch) => ch.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    const normKey = norm(e.key);
    let matched = normKey === norm(expected);

    // Dual-form tolerance for irregular verbs (e.g. accept both burned & burnt, was & were, got & gotten)
    let switchedVariant = false;
    if (!matched && isIrrMode() && irrSteps[irrStepIdx] && irrSteps[irrStepIdx].variants.length > 1) {
      const step = irrSteps[irrStepIdx];
      const typedPrefix = targetWord.slice(0, cursor).toLowerCase() + normKey;
      const altMatch = step.variants.find((v) => v.toLowerCase().startsWith(typedPrefix));
      if (altMatch) {
        step.target = altMatch;
        targetWord = altMatch;
        currentHidden = buildHiddenSet(altMatch, passes[passIdx]);
        matched = true;
        switchedVariant = true;
      }
    }

    if (matched) {
      const prevCursor = cursor;
      correctKeystrokes += 1;
      cursor += 1;
      if (prefs.soundFx) playBeep("key");

      if (cursor >= targetWord.length) {
        // In Irregular mode, advance across Base -> Past -> P.P. before moving to next verb
        if (isIrrMode() && irrStepIdx + 1 < irrSteps.length) {
          irrStepIdx += 1;
          cursor = 0;
          previewTenseKey = "";
          currentHidden = buildHiddenSet(irrSteps[irrStepIdx].target, passes[passIdx]);
          renderStage();
          speakActiveTarget();
          return;
        }

        if (cardHadError) {
          streak = 0;
          const prev = mistakeMap.get(item.rec.word) || { rec: item.rec, count: 0 };
          prev.count += 1;
          mistakeMap.set(item.rec.word, prev);
          if (!item.requeued) {
            queue.push({ rec: item.rec, senseIdx: item.senseIdx, missingPos: item.missingPos || "", requeued: true });
          }
        } else {
          streak += 1;
        }
        // Instantly mark the final character as done without rebuilding the entire stage
        if (switchedVariant) renderStage();
        else updateCursorDOM(prevCursor, targetWord.length);
        if (prefs.soundFx) playBeep("done");
        clearTimeout(advanceTimer);
        advanceTimer = setTimeout(() => {
          advanceTimer = null;
          qIdx += 1;
          loadCurrentCard(true);
        }, 110);
      } else {
        // Hot path: only update the 2 affected character spans (or full render if irregular variant switched)
        if (switchedVariant) renderStage();
        else updateCursorDOM(prevCursor, cursor);
      }
    } else {
      cardHadError = true;
      streak = 0;
      if (prefs.soundFx) playBeep("error");
      const activeSlot = activeSlotChars[cursor];
      if (activeSlot) {
        activeSlot.classList.remove("is-wrong");
        requestAnimationFrame(() => {
          if (activeSlot.isConnected) activeSlot.classList.add("is-wrong");
        });
      }
    }
  }

  document.addEventListener("keydown", handleKeyDown);
  overlay.addEventListener("pointerdown", () => {
    const activeEl = document.activeElement;
    if (
      activeEl &&
      !overlay.contains(activeEl) &&
      (activeEl.tagName === "INPUT" || activeEl.tagName === "TEXTAREA" || activeEl.tagName === "SELECT")
    ) {
      activeEl.blur();
    }
  });

  $("pracExitBtn").onclick = close;
  $("pracBackDoneBtn").onclick = close;
  $("pracSpeakBtn").onclick = () => {
    speakActiveTarget();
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
      if (isIrrMode() && queue[qIdx]) {
        const prevStep = irrStepIdx;
        irrSteps = buildIrrSteps(queue[qIdx].rec, prefs.accent);
        irrStepIdx = Math.min(prevStep, irrSteps.length - 1);
        cursor = 0;
        currentHidden = buildHiddenSet(irrSteps[irrStepIdx].target, passes[passIdx]);
      }
      renderStage();
      speakActiveTarget();
    };
  });

  $("pracRetryMistakesBtn").onclick = () => {
    const mWords = Array.from(mistakeMap.values()).map((x) => x.rec);
    if (mWords.length) startRound(mWords);
  };
  $("pracRestartBtn").onclick = () => startRound(groupWords);
  $("pracNextGroupBtn").onclick = goNextGroup;

  async function open(words, meta, opts = {}) {
    if (!words || !words.length) return;
    if (document.activeElement && typeof document.activeElement.blur === "function") {
      document.activeElement.blur();
    }
    clearTimers();
    const en = isEn();
    deckMeta = meta;
    activeFilterPos = Array.isArray(opts?.filterPos) ? [...opts.filterPos] : [];
    groups = buildBalancedGroups(words, prefs.groupSize);
    groupIdx = 0;

    // Immediately sync toolbar language, deck name, and clear stale placeholders BEFORE showing overlay
    lastToolbarLang = "";
    lastWordWeight = "";
    syncToolbarUI();
    $("pracProgressFill").style.width = "0%";
    $("pracStageBadge").textContent = en ? "Loading…" : "加载中…";
    $("pracCounter").textContent = "";
    $("pracPhonetic").textContent = "";
    $("pracPosBadge").hidden = true;
    $("pracPosBadge").textContent = "";
    $("pracZhDef").hidden = true;
    $("pracZhDef").textContent = "";
    $("pracEnDefRow").hidden = true;
    $("pracEnDef").textContent = "";
    $("pracEnToggleBtn").hidden = true;
    const posNoticeInit = $("pracPosNotice");
    if (posNoticeInit) {
      posNoticeInit.hidden = true;
      posNoticeInit.textContent = "";
    }
    $("pracSenseBar").hidden = true;
    $("pracHetContrast").hidden = true;
    $("pracHetBadge").hidden = true;
    $("pracIrrCue").hidden = true;
    $("pracExampleBox").hidden = true;
    $("pracTenseBar").hidden = true;
    $("pracShortcutHint").textContent = "";
    $("pracStageWrap").hidden = false;
    $("pracStageWrap").classList.toggle("is-irr", Boolean(meta?.isIrregularDeck));
    $("pracSummaryWrap").hidden = true;
    $("pracWordSlots").hidden = false;
    $("pracIrrTrack").hidden = true;
    $("pracWordSlots").innerHTML = `<span class="prac-loading">${en ? "Loading dictionary & examples…" : "正在加载词典与例句…"}</span>`;

    overlay.hidden = false;
    document.body.classList.add("is-practicing");
    if (!overlay.hasAttribute("tabindex")) overlay.setAttribute("tabindex", "-1");
    overlay.focus({ preventScroll: true });

    dictData = await loadDeckDict(meta?.id || "cet46", getDataVersion());
    if (overlay.hidden || deckMeta !== meta) return;
    startRound(groups[0]);
  }

  function close() {
    clearTimers();
    if (currentAudio) {
      try { currentAudio.pause(); } catch {}
      currentAudio = null;
    }
    if (ttsActive) {
      ttsActive = false;
      try { if ("speechSynthesis" in window) window.speechSynthesis.cancel(); } catch {}
    }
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
