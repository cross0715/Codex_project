(function () {
  "use strict";

  const templates = globalThis.FirstHomeTemplates || [];
  const DEFAULT_TEMPLATE_ID = "new-taipei-2r";
  const STORAGE_KEYS = {
    enabled: "enabled",
    userGoal: "userGoal",
    progressEntries: "progressEntries",
    housingTemplates: "housingTemplates",
    coachTone: "coachTone"
  };

  function findTemplate(templateId) {
    return templates.find((template) => template.id === templateId) || templates[0];
  }

  function createDefaultGoal() {
    const template = findTemplate(DEFAULT_TEMPLATE_ID);
    return {
      templateId: template.id,
      city: template.city,
      roomType: template.roomType,
      targetDownPayment: template.targetDownPayment,
      createdAt: new Date().toISOString()
    };
  }

  function normalizeGoal(goal) {
    if (!goal || typeof goal !== "object") {
      return createDefaultGoal();
    }

    const template = findTemplate(goal.templateId) || findTemplate(DEFAULT_TEMPLATE_ID);
    const targetDownPayment = toPositiveInteger(goal.targetDownPayment) || template.targetDownPayment;

    return {
      templateId: template.id,
      city: goal.city || template.city,
      roomType: goal.roomType || template.roomType,
      targetDownPayment,
      createdAt: goal.createdAt || new Date().toISOString()
    };
  }

  function toPositiveInteger(value) {
    const number = Number(value);
    if (!Number.isFinite(number) || number <= 0) {
      return 0;
    }
    return Math.round(number);
  }

  function normalizeEntries(entries) {
    if (!Array.isArray(entries)) {
      return [];
    }

    return entries
      .map((entry) => ({
        amountTwd: toPositiveInteger(entry && entry.amountTwd),
        savedAt: typeof (entry && entry.savedAt) === "string" ? entry.savedAt : ""
      }))
      .filter((entry) => entry.amountTwd > 0 && entry.savedAt);
  }

  function getDefaultState() {
    return {
      enabled: true,
      userGoal: createDefaultGoal(),
      progressEntries: [],
      housingTemplates: templates,
      coachTone: "warm"
    };
  }

  function normalizeState(state) {
    const defaults = getDefaultState();
    return {
      enabled: typeof state.enabled === "boolean" ? state.enabled : defaults.enabled,
      userGoal: normalizeGoal(state.userGoal),
      progressEntries: normalizeEntries(state.progressEntries),
      housingTemplates: Array.isArray(state.housingTemplates) && state.housingTemplates.length
        ? state.housingTemplates
        : templates,
      coachTone: state.coachTone || defaults.coachTone
    };
  }

  function sumEntries(entries) {
    return normalizeEntries(entries).reduce((sum, entry) => sum + entry.amountTwd, 0);
  }

  function sumEntriesThisMonth(entries, now = new Date()) {
    const month = now.getMonth();
    const year = now.getFullYear();
    return normalizeEntries(entries).reduce((sum, entry) => {
      const savedAt = new Date(entry.savedAt);
      if (savedAt.getFullYear() === year && savedAt.getMonth() === month) {
        return sum + entry.amountTwd;
      }
      return sum;
    }, 0);
  }

  function calculateProgress(entries, goal) {
    const normalizedGoal = normalizeGoal(goal);
    const savedTotal = sumEntries(entries);
    const target = normalizedGoal.targetDownPayment || 1;
    const percent = clamp((savedTotal / target) * 100, 0, 100);
    return {
      savedTotal,
      target,
      percent,
      remaining: Math.max(target - savedTotal, 0)
    };
  }

  function priceImpactPercent(amountTwd, goal) {
    const target = normalizeGoal(goal).targetDownPayment || 1;
    return clamp((toPositiveInteger(amountTwd) / target) * 100, 0, 100);
  }

  function clamp(value, min, max) {
    return Math.min(Math.max(value, min), max);
  }

  function formatTwd(value) {
    return new Intl.NumberFormat("zh-TW", {
      style: "currency",
      currency: "TWD",
      maximumFractionDigits: 0
    }).format(toPositiveInteger(value));
  }

  function formatPercent(value) {
    if (value < 0.01 && value > 0) {
      return "0.01%";
    }
    return `${value.toFixed(value >= 10 ? 1 : 2)}%`;
  }

  function parseTwdPrice(text) {
    if (!text || typeof text !== "string") {
      return 0;
    }

    const normalized = text
      .replace(/[０-９]/g, (char) => String.fromCharCode(char.charCodeAt(0) - 0xfee0))
      .replace(/[,，\s]/g, "");

    const candidates = [];
    const currencyPattern = /(?:NT\$|NTD|TWD|\$|＄|元|售價|特價|優惠價|價格)?([0-9]{2,9})(?:元)?/gi;
    let match = currencyPattern.exec(normalized);
    while (match) {
      const value = Number(match[1]);
      if (Number.isFinite(value) && value >= 50 && value <= 99999999) {
        candidates.push(value);
      }
      match = currencyPattern.exec(normalized);
    }

    if (!candidates.length) {
      return 0;
    }
    return Math.max(...candidates);
  }

  function getCoachLine(percent, savedThisMonth) {
    if (savedThisMonth <= 0) {
      return "不用急著一次走很遠，今天看見方向就很好。";
    }
    if (percent >= 80) {
      return "已經很靠近了，接下來每一步都很珍貴。";
    }
    if (percent >= 40) {
      return "你不是少買一樣東西，是替未來的家留了一點位置。";
    }
    return "小屋還在長，今天省下的這筆也算數。";
  }

  function createHouseSvg(percent, size = "small") {
    const safePercent = clamp(Number(percent) || 0, 0, 100);
    const stage = safePercent >= 80 ? 5 : safePercent >= 55 ? 4 : safePercent >= 30 ? 3 : safePercent >= 12 ? 2 : safePercent > 0 ? 1 : 0;
    const className = size === "large" ? "fh-house-svg fh-house-svg-large" : "fh-house-svg";

    return `
      <svg class="${className}" viewBox="0 0 160 140" role="img" aria-label="頭期款小屋進度 ${formatPercent(safePercent)}">
        <rect class="fh-house-ground ${stage >= 1 ? "is-on" : ""}" x="24" y="116" width="112" height="8" rx="4"></rect>
        <path class="fh-house-roof ${stage >= 2 ? "is-on" : ""}" d="M28 72 L80 30 L132 72 Z"></path>
        <rect class="fh-house-body ${stage >= 3 ? "is-on" : ""}" x="42" y="70" width="76" height="48" rx="4"></rect>
        <rect class="fh-house-window ${stage >= 4 ? "is-on" : ""}" x="54" y="82" width="18" height="16" rx="3"></rect>
        <rect class="fh-house-window ${stage >= 4 ? "is-on" : ""}" x="88" y="82" width="18" height="16" rx="3"></rect>
        <rect class="fh-house-door ${stage >= 5 ? "is-on" : ""}" x="74" y="92" width="16" height="26" rx="3"></rect>
        <circle class="fh-house-key ${stage >= 5 ? "is-on" : ""}" cx="86" cy="105" r="2"></circle>
      </svg>
    `;
  }

  globalThis.FirstHomeCommon = {
    DEFAULT_TEMPLATE_ID,
    STORAGE_KEYS,
    calculateProgress,
    createDefaultGoal,
    createHouseSvg,
    findTemplate,
    formatPercent,
    formatTwd,
    getCoachLine,
    getDefaultState,
    normalizeEntries,
    normalizeGoal,
    normalizeState,
    parseTwdPrice,
    priceImpactPercent,
    sumEntries,
    sumEntriesThisMonth,
    toPositiveInteger
  };
})();
