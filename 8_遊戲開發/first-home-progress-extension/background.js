importScripts("data/housing-templates.js", "src/common.js");

const Common = globalThis.FirstHomeCommon;

async function storageGet(keys) {
  return chrome.storage.local.get(keys);
}

async function storageSet(values) {
  return chrome.storage.local.set(values);
}

async function getState() {
  const stored = await storageGet([
    Common.STORAGE_KEYS.enabled,
    Common.STORAGE_KEYS.userGoal,
    Common.STORAGE_KEYS.progressEntries,
    Common.STORAGE_KEYS.housingTemplates,
    Common.STORAGE_KEYS.coachTone
  ]);
  return Common.normalizeState(stored);
}

async function ensureInitialState() {
  const stored = await storageGet([
    Common.STORAGE_KEYS.enabled,
    Common.STORAGE_KEYS.userGoal,
    Common.STORAGE_KEYS.progressEntries,
    Common.STORAGE_KEYS.housingTemplates,
    Common.STORAGE_KEYS.coachTone
  ]);
  const state = Common.normalizeState(stored);
  await storageSet(state);
}

chrome.runtime.onInstalled.addListener(() => {
  ensureInitialState();
});

chrome.runtime.onStartup.addListener(() => {
  ensureInitialState();
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  handleMessage(message, sender)
    .then((response) => sendResponse(response))
    .catch((error) => {
      sendResponse({ ok: false, error: error && error.message ? error.message : "Unknown error" });
    });
  return true;
});

async function handleMessage(message) {
  if (!message || typeof message.type !== "string") {
    return { ok: false, error: "Invalid message" };
  }

  if (message.type === "GET_APP_STATE") {
    return { ok: true, state: await getState() };
  }

  if (message.type === "SAVE_PROGRESS") {
    const amountTwd = Common.toPositiveInteger(message.amountTwd);
    if (!amountTwd) {
      return { ok: false, error: "Invalid amount" };
    }

    const state = await getState();
    const entry = {
      amountTwd,
      savedAt: new Date().toISOString()
    };
    const progressEntries = [...state.progressEntries, entry].slice(-1000);
    await storageSet({ progressEntries });
    return { ok: true, entry, state: await getState() };
  }

  if (message.type === "SET_SELECTED_TEMPLATE") {
    const template = Common.findTemplate(message.templateId);
    if (!template) {
      return { ok: false, error: "Template not found" };
    }
    const userGoal = {
      templateId: template.id,
      city: template.city,
      roomType: template.roomType,
      targetDownPayment: template.targetDownPayment,
      createdAt: new Date().toISOString()
    };
    await storageSet({ userGoal });
    return { ok: true, state: await getState() };
  }

  if (message.type === "UPDATE_GOAL") {
    const current = await getState();
    const userGoal = Common.normalizeGoal({
      ...current.userGoal,
      ...message.userGoal,
      targetDownPayment: Common.toPositiveInteger(message.userGoal && message.userGoal.targetDownPayment)
    });
    await storageSet({ userGoal });
    return { ok: true, state: await getState() };
  }

  if (message.type === "SET_ENABLED") {
    await storageSet({ enabled: Boolean(message.enabled) });
    return { ok: true, state: await getState() };
  }

  if (message.type === "RESET_PROGRESS") {
    await storageSet({ progressEntries: [] });
    return { ok: true, state: await getState() };
  }

  return { ok: false, error: `Unsupported message type: ${message.type}` };
}
