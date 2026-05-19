(function () {
  "use strict";

  const Common = globalThis.FirstHomeCommon;
  const MAX_BADGES_PER_PAGE = 30;
  const SCAN_THROTTLE_MS = 800;
  const BADGE_ATTR = "data-first-home-progress-badge";

  const ADAPTERS = [
    {
      name: "momo",
      hostPattern: /momoshop\.com\.tw$/i,
      selectors: [
        ".prdPrice",
        ".goodsPrice",
        ".productPrice",
        ".price",
        "[class*='Price']",
        "[class*='price']"
      ]
    },
    {
      name: "pchome",
      hostPattern: /(^|\.)pchome\.com\.tw$/i,
      selectors: [
        ".prod_price",
        ".price",
        ".price_box",
        "[class*='price']",
        "[class*='Price']"
      ]
    },
    {
      name: "shopee",
      hostPattern: /(^|\.)shopee\.tw$/i,
      selectors: [
        "[class*='price']",
        "[class*='Price']",
        "section [aria-label*='price']"
      ]
    },
    {
      name: "yahoo",
      hostPattern: /(^|\.)yahoo\.com\.tw$/i,
      selectors: [
        "[data-testid*='price']",
        ".price",
        "[class*='price']",
        "[class*='Price']"
      ]
    },
    {
      name: "books",
      hostPattern: /(^|\.)books\.com\.tw$/i,
      selectors: [
        ".price",
        ".price01",
        ".sell",
        ".mod_b.type02_m012 .price",
        "[class*='price']"
      ]
    }
  ];

  const NEGATIVE_CONTEXT_PATTERN = /(origin|original|list|strike|delete|coupon|discount|promo|shipping|delivery|freight|運費|折扣|折價|優惠券|原價|市價|定價)/i;

  let state = null;
  let activePopover = null;
  let scanTimer = 0;

  init();

  async function init() {
    const adapter = getAdapter();
    if (!adapter) {
      return;
    }

    state = await requestState();
    if (!state.enabled) {
      return;
    }

    scan(adapter);
    observePage(adapter);
    chrome.storage.onChanged.addListener((changes, areaName) => {
      if (areaName !== "local") {
        return;
      }
      if (changes.enabled || changes.userGoal || changes.progressEntries) {
        refreshStateAndScan(adapter);
      }
    });
  }

  function getAdapter() {
    return ADAPTERS.find((adapter) => adapter.hostPattern.test(location.hostname));
  }

  async function requestState() {
    try {
      const response = await chrome.runtime.sendMessage({ type: "GET_APP_STATE" });
      if (response && response.ok) {
        return Common.normalizeState(response.state || {});
      }
    } catch (error) {
      // Content scripts can be unloaded while Chrome refreshes the extension.
    }
    return Common.getDefaultState();
  }

  async function refreshStateAndScan(adapter) {
    state = await requestState();
    document.querySelectorAll(".fhp-badge").forEach((badge) => badge.remove());
    document.querySelectorAll(`[${BADGE_ATTR}]`).forEach((node) => node.removeAttribute(BADGE_ATTR));
    if (activePopover) {
      activePopover.remove();
      activePopover = null;
    }
    if (state.enabled) {
      scan(adapter);
    }
  }

  function observePage(adapter) {
    const observer = new MutationObserver(() => {
      clearTimeout(scanTimer);
      scanTimer = window.setTimeout(() => scan(adapter), SCAN_THROTTLE_MS);
    });
    observer.observe(document.body, { childList: true, subtree: true });
  }

  function scan(adapter) {
    if (!state || !state.enabled) {
      return;
    }

    const elements = collectPriceElements(adapter);
    let count = 0;
    for (const element of elements) {
      if (count >= MAX_BADGES_PER_PAGE) {
        break;
      }
      const amountTwd = Common.parseTwdPrice(element.textContent || "");
      if (!amountTwd || !isLikelyProductPrice(element, amountTwd)) {
        continue;
      }
      attachBadge(element, amountTwd);
      count += 1;
    }
  }

  function collectPriceElements(adapter) {
    const seen = new Set();
    const elements = [];
    adapter.selectors.forEach((selector) => {
      try {
        document.querySelectorAll(selector).forEach((element) => {
          if (!seen.has(element) && !element.closest(".fhp-popover") && !element.closest(".fhp-badge")) {
            seen.add(element);
            elements.push(element);
          }
        });
      } catch (error) {
        // Ignore invalid third-party selector changes.
      }
    });
    return elements;
  }

  function isLikelyProductPrice(element, amountTwd) {
    if (element.hasAttribute(BADGE_ATTR)) {
      return false;
    }
    if (amountTwd < 50 || amountTwd > 99999999) {
      return false;
    }
    if (isHidden(element)) {
      return false;
    }
    if (hasNegativeContext(element)) {
      return false;
    }
    const text = (element.textContent || "").trim();
    if (!/[0-9０-９]/.test(text)) {
      return false;
    }
    if (text.length > 80) {
      return false;
    }
    return true;
  }

  function isHidden(element) {
    const style = window.getComputedStyle(element);
    const rect = element.getBoundingClientRect();
    return style.display === "none" || style.visibility === "hidden" || rect.width === 0 || rect.height === 0;
  }

  function hasNegativeContext(element) {
    let current = element;
    let depth = 0;
    while (current && depth < 4) {
      const ownText = current === element ? current.textContent || "" : "";
      const label = `${current.className || ""} ${current.id || ""} ${current.getAttribute("aria-label") || ""} ${ownText}`;
      if (NEGATIVE_CONTEXT_PATTERN.test(label)) {
        return true;
      }
      current = current.parentElement;
      depth += 1;
    }
    return false;
  }

  function attachBadge(element, amountTwd) {
    element.setAttribute(BADGE_ATTR, "true");

    const badge = document.createElement("button");
    badge.className = "fhp-badge";
    badge.type = "button";
    const dot = document.createElement("span");
    dot.className = "fhp-badge-dot";
    dot.setAttribute("aria-hidden", "true");
    const label = document.createElement("span");
    label.textContent = badgeText(amountTwd);
    badge.append(dot, label);
    badge.setAttribute("aria-label", "查看這筆消費對頭期款的影響");
    badge.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      showPopover(badge, amountTwd);
    });

    element.insertAdjacentElement("afterend", badge);
  }

  function badgeText(amountTwd) {
    const impact = Common.priceImpactPercent(amountTwd, state.userGoal);
    return `先不買 +${Common.formatPercent(impact)}`;
  }

  function showPopover(anchor, amountTwd) {
    if (activePopover) {
      activePopover.remove();
      activePopover = null;
    }

    const progress = Common.calculateProgress(state.progressEntries, state.userGoal);
    const impact = Common.priceImpactPercent(amountTwd, state.userGoal);
    const afterPercent = Math.min(progress.percent + impact, 100);
    const popover = document.createElement("div");
    popover.className = "fhp-popover";
    popover.innerHTML = `
      <div class="fhp-progress-row">
        ${Common.createHouseSvg(afterPercent)}
        <div class="fhp-progress-main">
          <p class="fhp-popover-title">離第一間家更近一點</p>
          <p class="fhp-popover-text">先不買這筆 ${Common.formatTwd(amountTwd)}，頭期款會前進 ${Common.formatPercent(impact)}。</p>
        </div>
      </div>
      <div class="fhp-progress-main">
        <div class="fhp-progress-label">
          <span>${state.userGoal.city} ${state.userGoal.roomType}</span>
          <strong>${Common.formatPercent(progress.percent)}</strong>
        </div>
        <div class="fhp-progress-track">
          <div class="fhp-progress-fill" style="width: ${Math.max(progress.percent, 1)}%"></div>
        </div>
      </div>
      <div class="fhp-action">
        <button class="fhp-button" type="button">先不買，記到小屋</button>
        <button class="fhp-secondary" type="button">關閉</button>
      </div>
    `;

    document.body.appendChild(popover);
    positionPopover(popover, anchor);

    popover.querySelector(".fhp-button").addEventListener("click", async () => {
      const response = await chrome.runtime.sendMessage({ type: "SAVE_PROGRESS", amountTwd });
      if (response && response.ok) {
        state = Common.normalizeState(response.state || state);
        popover.querySelector(".fhp-action").remove();
        const saved = document.createElement("div");
        saved.className = "fhp-saved";
        saved.textContent = "已記下來。今天的小屋又多了一塊磚。";
        popover.appendChild(saved);
        refreshBadges();
      }
    });
    popover.querySelector(".fhp-secondary").addEventListener("click", () => {
      popover.remove();
      activePopover = null;
    });
    document.addEventListener("keydown", handleEscape, { once: true });
    activePopover = popover;
  }

  function refreshBadges() {
    document.querySelectorAll(".fhp-badge").forEach((badge) => {
      const previous = badge.previousElementSibling;
      const amountTwd = previous ? Common.parseTwdPrice(previous.textContent || "") : 0;
      if (amountTwd) {
        const label = badge.querySelector("span:last-child");
        if (label) {
          label.textContent = badgeText(amountTwd);
        }
      }
    });
  }

  function positionPopover(popover, anchor) {
    const rect = anchor.getBoundingClientRect();
    const width = popover.offsetWidth || 320;
    const left = Math.min(Math.max(rect.left, 12), window.innerWidth - width - 12);
    const top = rect.bottom + 10 < window.innerHeight - 160 ? rect.bottom + 10 : Math.max(12, rect.top - popover.offsetHeight - 10);
    popover.style.left = `${left}px`;
    popover.style.top = `${top}px`;
  }

  function handleEscape(event) {
    if (event.key === "Escape" && activePopover) {
      activePopover.remove();
      activePopover = null;
    }
  }
})();
