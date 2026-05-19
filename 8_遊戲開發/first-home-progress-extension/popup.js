(function () {
  "use strict";

  const Common = globalThis.FirstHomeCommon;
  const templates = globalThis.FirstHomeTemplates || [];

  const elements = {
    enabledToggle: document.getElementById("enabledToggle"),
    houseStage: document.getElementById("houseStage"),
    progressPercent: document.getElementById("progressPercent"),
    monthSaved: document.getElementById("monthSaved"),
    totalSaved: document.getElementById("totalSaved"),
    coachLine: document.getElementById("coachLine"),
    templateSelect: document.getElementById("templateSelect"),
    targetInput: document.getElementById("targetInput"),
    sourceNote: document.getElementById("sourceNote"),
    saveGoalButton: document.getElementById("saveGoalButton"),
    resetButton: document.getElementById("resetButton")
  };

  let state = Common.getDefaultState();

  init();

  async function init() {
    renderTemplateOptions();
    state = await requestState();
    render();
    bindEvents();
  }

  function bindEvents() {
    elements.enabledToggle.addEventListener("change", async () => {
      const response = await chrome.runtime.sendMessage({
        type: "SET_ENABLED",
        enabled: elements.enabledToggle.checked
      });
      if (response && response.ok) {
        state = Common.normalizeState(response.state);
        render();
      }
    });

    elements.templateSelect.addEventListener("change", () => {
      const template = Common.findTemplate(elements.templateSelect.value);
      if (template) {
        elements.targetInput.value = template.targetDownPayment;
        renderSourceNote(template);
      }
    });

    elements.saveGoalButton.addEventListener("click", async () => {
      const template = Common.findTemplate(elements.templateSelect.value);
      const targetDownPayment = Common.toPositiveInteger(elements.targetInput.value);
      const response = await chrome.runtime.sendMessage({
        type: "UPDATE_GOAL",
        userGoal: {
          templateId: template.id,
          city: template.city,
          roomType: template.roomType,
          targetDownPayment,
          createdAt: state.userGoal.createdAt
        }
      });
      if (response && response.ok) {
        state = Common.normalizeState(response.state);
        render();
      }
    });

    elements.resetButton.addEventListener("click", async () => {
      const confirmed = window.confirm("要清空目前累積的頭期款進度嗎？");
      if (!confirmed) {
        return;
      }
      const response = await chrome.runtime.sendMessage({ type: "RESET_PROGRESS" });
      if (response && response.ok) {
        state = Common.normalizeState(response.state);
        render();
      }
    });
  }

  async function requestState() {
    const response = await chrome.runtime.sendMessage({ type: "GET_APP_STATE" });
    if (response && response.ok) {
      return Common.normalizeState(response.state);
    }
    return Common.getDefaultState();
  }

  function renderTemplateOptions() {
    elements.templateSelect.innerHTML = templates.map((template) => (
      `<option value="${template.id}">${template.city} ${template.roomType}</option>`
    )).join("");
  }

  function render() {
    const progress = Common.calculateProgress(state.progressEntries, state.userGoal);
    const monthSaved = Common.sumEntriesThisMonth(state.progressEntries);
    const template = Common.findTemplate(state.userGoal.templateId);

    elements.enabledToggle.checked = state.enabled;
    elements.houseStage.innerHTML = Common.createHouseSvg(progress.percent, "large");
    elements.progressPercent.textContent = Common.formatPercent(progress.percent);
    elements.monthSaved.textContent = Common.formatTwd(monthSaved);
    elements.totalSaved.textContent = Common.formatTwd(progress.savedTotal);
    elements.coachLine.textContent = Common.getCoachLine(progress.percent, monthSaved);
    elements.templateSelect.value = state.userGoal.templateId;
    elements.targetInput.value = state.userGoal.targetDownPayment;
    renderSourceNote(template);
  }

  function renderSourceNote(template) {
    if (!template) {
      elements.sourceNote.textContent = "";
      return;
    }

    elements.sourceNote.textContent = [
      `估算總價 ${Common.formatTwd(template.medianTotalPrice)}，頭期款率 ${(template.downPaymentRate * 100).toFixed(0)}%。`,
      `樣本 ${template.sampleCount.toLocaleString("zh-TW")} 筆；${template.periodLabel}。`
    ].join(" ");
  }
})();
