/* The output the user asks for: the format and the name of the file. Loaded after actions.js,
 * which keeps the rest of what the user can do. */
(function () {
  'use strict';

  const { state: S, set } = window.OTG;
  const api = () => window.pywebview.api;

  function setFormat(id) {
    set({ format: id, outName: '', outRenamed: false });
    api().set_option('output_format', id);
    return refreshPlan();
  }

  // ----- the name of the output file -----------------------------------------------------------
  // Typing must not redraw the page, or the field would lose the focus (and a click on the
  // Convert button could be lost when the page is redrawn between pressing and releasing it).

  let planToken = 0;
  let typingTimer = null;

  async function planName() {
    const token = ++planToken;
    const plan = await api().plan(S.format, S.nameTyped ? S.outStem : '');
    if (plan.error || token !== planToken) return null;
    Object.assign(S, { outName: plan.name, outRenamed: plan.renamed, folder: plan.folder });
    return plan;
  }

  /** Remember what is typed and, a moment later, tell whether that file name is free. */
  function typeName(value) {
    S.outStem = value;
    S.nameTyped = value.trim() !== ''; // their own name stays when the first input changes
    planToken++; // a reply for the previous name may arrive during the debounce
    clearTimeout(typingTimer);
    typingTimer = setTimeout(async () => {
      if (await planName()) OTG.views.showNameHint();
    }, 250);
  }

  /** Recompute the plan after the inputs, format or folder change. */
  async function refreshPlan() {
    if (await planName()) set({});
  }

  /** The field was left: show the name as it will be used (no slashes, no typed extension). */
  async function commitName() {
    clearTimeout(typingTimer);
    const plan = await planName();
    if (!plan) return;
    S.outStem = plan.stem;
    const field = document.getElementById('out-name');
    if (field && field.value !== plan.stem) field.value = plan.stem;
    OTG.views.showNameHint();
  }

  Object.assign(window.OTG.act, { setFormat, typeName, commitName, refreshPlan });
})();
