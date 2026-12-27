// PropHunter v1.01 (Thorium Cloud) — Gửi về Bridge cục bộ (127.0.0.1:5050).
const HUB_URL = "http://127.0.0.1:5050";
const API_KEY = "prophunter-mat-khau-rieng-2026";
const WORKER_ID = "May_1";

const HEADERS = {
  "Content-Type": "application/json",
  "X-API-Key": API_KEY,
  "X-Worker-Id": WORKER_ID
};

const TARGET_TAB_URLS = [
  "https://www.facebook.com/*",
  "https://web.facebook.com/*",
  "https://www.threads.net/*",
  "https://www.threads.com/*",
  "https://www.instagram.com/*"
];

function fetchWithTimeout(url, opts = {}, ms = 8000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), ms);
  return fetch(url, { ...opts, signal: ctrl.signal }).finally(() => clearTimeout(timer));
}

function injectAndTick(tabId) {
  if (!chrome.scripting) return;
  try {
    chrome.scripting.executeScript({ target: { tabId }, files: ["scanner.js"] }, () => {
      if (chrome.runtime.lastError) return;
      setTimeout(() => {
        chrome.tabs.sendMessage(tabId, { type: "prophunter_tick" }, () => void chrome.runtime.lastError);
      }, 600);
    });
  } catch (e) {}
}

function isManualTabUrl(urlStr) {
  if (!urlStr) return false;
  if (/[#&?]ph_view=1\b/i.test(urlStr)) return true;
  if (/facebook\.com\//i.test(urlStr)) {
    if (/\/(posts|permalink)\//i.test(urlStr)) return true;
    if (/[?&](?:multi_permalinks|story_fbid|comment_id)=/i.test(urlStr)) return true;
    if (/facebook\.com\/profile\.php\b/i.test(urlStr)) return true;
  }
  return false;
}

function nudgeTabs() {
  try {
    chrome.tabs.query({ url: TARGET_TAB_URLS }, (tabs) => {
      if (chrome.runtime.lastError || !tabs) return;
      for (const tab of tabs) {
        if (!tab.id || tab.discarded) continue;
        if (isManualTabUrl(tab.url || "")) continue;
        chrome.tabs.sendMessage(tab.id, { type: "prophunter_tick" }, () => {
          if (chrome.runtime.lastError) {
            // Tab đã mở từ trước khi Reload extension -> tự nạp lại scanner.js không cần F5
            injectAndTick(tab.id);
          }
        });
      }
    });
  } catch (e) {}
}

function setupAlarm() {
  if (!chrome.alarms) return;
  try {
    chrome.alarms.create("prophunter_wake", { periodInMinutes: 0.5 });
  } catch (e) {
    try {
      chrome.alarms.create("prophunter_wake", { periodInMinutes: 1 });
    } catch (e2) {}
  }
}

if (chrome.alarms) {
  chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm && alarm.name === "prophunter_wake") nudgeTabs();
  });
}
if (chrome.runtime.onInstalled) {
  chrome.runtime.onInstalled.addListener(() => {
    setupAlarm();
    nudgeTabs();
  });
}
if (chrome.runtime.onStartup) {
  chrome.runtime.onStartup.addListener(() => {
    setupAlarm();
    nudgeTabs();
  });
}
setupAlarm();
setTimeout(nudgeTabs, 1500);

let cachedKeywords = null;
let cachedKeywordsTs = 0;
let cachedStatus = null;
let cachedStatusTs = 0;

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg && msg.type === "prophunter_keywords") {
    const now = Date.now();
    if (cachedKeywords && now - cachedKeywordsTs < 60000) {
      sendResponse(cachedKeywords);
      return false;
    }
    fetchWithTimeout(HUB_URL + "/api/keywords", { headers: { "X-API-Key": API_KEY } }, 8000)
      .then((r) => r.json())
      .then((data) => {
        if (data && data.keywords) {
          cachedKeywords = data;
          cachedKeywordsTs = Date.now();
        }
        sendResponse(data);
      })
      .catch(() => sendResponse(cachedKeywords));
    return true;
  }
  if (msg && msg.type === "prophunter_status") {
    const now = Date.now();
    if (cachedStatus && now - cachedStatusTs < 10000) {
      sendResponse(cachedStatus);
      return false;
    }
    fetchWithTimeout(HUB_URL + "/api/pause", { headers: { "X-API-Key": API_KEY } }, 8000)
      .then((r) => r.json())
      .then((data) => {
        cachedStatus = data;
        cachedStatusTs = Date.now();
        sendResponse(data);
      })
      .catch(() => sendResponse({ paused: false, offline: true }));
    return true;
  }
  if (msg && msg.type === "prophunter_comment_done") {
    fetchWithTimeout(
      HUB_URL + "/api/auto-comment/done",
      {
        method: "POST",
        headers: HEADERS,
        body: JSON.stringify(msg.payload || {})
      },
      8000
    )
      .then((r) => r.json())
      .then((data) => sendResponse({ ok: true, data }))
      .catch(() => sendResponse({ ok: false }));
    return true;
  }
  if (msg && msg.type === "prophunter_auth_alert") {
    fetchWithTimeout(
      HUB_URL + "/api/auth-alert",
      {
        method: "POST",
        headers: HEADERS,
        body: JSON.stringify(msg.payload || {})
      },
      8000
    )
      .then((r) => r.json())
      .then((data) => sendResponse({ ok: true, data }))
      .catch(() => sendResponse({ ok: false }));
    return true;
  }
  if (!msg || msg.type !== "prophunter_batch") return;
  fetchWithTimeout(
    HUB_URL + "/webhook/batch",
    {
      method: "POST",
      headers: HEADERS,
      body: JSON.stringify(msg.payload)
    },
    10000
  )
    .then((r) => r.json())
    .then((data) => sendResponse({ ok: true, data }))
    .catch((err) => sendResponse({ ok: false, error: String(err) }));
  return true;
});
