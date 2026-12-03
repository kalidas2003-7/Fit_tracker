(function () {
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // theme toggle
  var themeBtn = document.getElementById("theme");
  if (themeBtn) themeBtn.addEventListener("click", function () {
    var root = document.documentElement;
    var cur = root.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    var next = cur === "dark" ? "light" : "dark";
    root.dataset.theme = next;
    try { localStorage.setItem("wt_theme", next); } catch (e) {}
  });

  // steppers
  document.querySelectorAll(".step").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var input = document.getElementById(btn.dataset.target);
      var v = (parseFloat(input.value) || 0) + parseFloat(btn.dataset.d);
      input.value = Math.max(parseFloat(input.min || 0), Math.round(v * 10) / 10);
    });
  });

  // count-up
  if (!reduce) document.querySelectorAll("[data-count]").forEach(function (el) {
    var end = parseInt(el.dataset.count, 10) || 0;
    if (end < 2) return;
    var t0 = null;
    el.textContent = "0";
    requestAnimationFrame(function tick(t) {
      if (!t0) t0 = t;
      var p = Math.min((t - t0) / 900, 1);
      el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3))).toLocaleString();
      if (p < 1) requestAnimationFrame(tick);
    });
  });

  // toasts
  document.querySelectorAll(".toast").forEach(function (t) {
    setTimeout(function () { t.classList.add("hide"); setTimeout(function () { t.remove(); }, 400); }, 3200);
  });

  // search filter
  var search = document.getElementById("search");
  if (search) search.addEventListener("input", function () {
    var q = search.value.trim().toLowerCase(), any = false;
    document.querySelectorAll("[data-day]").forEach(function (day) {
      var shown = 0;
      day.querySelectorAll(".row").forEach(function (r) {
        var ok = !q || r.dataset.name.indexOf(q) !== -1;
        r.hidden = !ok; if (ok) shown++;
      });
      day.hidden = shown === 0; if (shown) any = true;
    });
    var nm = document.getElementById("no-match");
    if (nm) nm.hidden = any || !document.querySelector("[data-day]");
  });

  // add / edit sheet
  var sheet = document.getElementById("sheet");
  if (sheet && sheet.showModal) {
    var editing = sheet.dataset.open === "1";
    function openSheet() { sheet.showModal(); setTimeout(function () { document.getElementById("ex").focus(); }, 60); }
    function closeSheet() { if (editing) { window.location = sheet.dataset.home; } else { sheet.close(); } }
    ["add-btn", "fab"].forEach(function (id) { var b = document.getElementById(id); if (b) b.addEventListener("click", openSheet); });
    document.querySelectorAll("[data-open-sheet]").forEach(function (b) { b.addEventListener("click", openSheet); });
    document.getElementById("sheet-close").addEventListener("click", closeSheet);
    document.getElementById("sheet-cancel").addEventListener("click", closeSheet);
    sheet.addEventListener("cancel", function (e) { if (editing) { e.preventDefault(); closeSheet(); } });
    sheet.addEventListener("mousedown", function (e) { if (e.target === sheet) closeSheet(); });
    if (editing) openSheet();
  }

  // delete confirmation
  var dlg = document.getElementById("confirm"), pending = null;
  if (dlg && dlg.showModal) {
    document.querySelectorAll(".del-form").forEach(function (f) {
      f.addEventListener("submit", function (e) {
        e.preventDefault(); pending = f;
        document.getElementById("confirm-text").textContent = "“" + f.dataset.name + "” will be removed permanently.";
        dlg.showModal();
      });
    });
    dlg.addEventListener("close", function () {
      if (dlg.returnValue === "ok" && pending) pending.submit();
      pending = null; dlg.returnValue = "";
    });
  }
})();
