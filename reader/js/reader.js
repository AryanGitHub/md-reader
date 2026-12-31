(function () {
  var STORAGE_KEY = "reader-hide-nav";
  var LEGACY_STORAGE_KEY = "cheatsheets-hide-nav";
  var FONT_SCALE_KEY = "reader-font-scale";
  var LEGACY_FONT_SCALE_KEY = "cheatsheets-font-scale";
  var WIDE_KEY = "reader-wide-mode";
  var LEGACY_WIDE_KEY = "cheatsheets-wide-mode";
  var WIDE_CLASS = "reading-wide";
  var FONT_SCALES = [0.85, 0.92, 1, 1.1, 1.2, 1.3];
  var DEFAULT_SCALE_IDX = 2;
  var fontScaleIdx = DEFAULT_SCALE_IDX;
  var CLASS_NAME = "sidebar-hidden";
  var BTN_ID = "sidebar-toggle-btn";
  var SECTION_ID = "header-section-topic";
  var TOC_ACTIONS_ID = "toc-actions-bar";
  var TOC_FONT_BAR_ID = "toc-font-bar";
  var TOC_WIDTH_BAR_ID = "toc-width-bar";
  var TOC_DRAWER_CLASS = "toc-drawer-open";
  var TOC_FAB_ID = "toc-fab-btn";
  var TOC_BACKDROP_ID = "toc-backdrop";
  var TOC_CLOSE_ID = "toc-close-btn";
  var PROGRESS_ID = "reading-progress";
  var DESKTOP_MQL = window.matchMedia
    ? window.matchMedia("(min-width: 76.25em)")
    : null;
  var TOC_SIDEBAR_MQL = window.matchMedia
    ? window.matchMedia("(min-width: 60em)")
    : null;
  var scrollBound = false;
  var drawerGlobalBound = false;
  var tableResizeBound = false;
  var rafPending = false;
  var cachedHeadings = [];

  var ICON_SVG =
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true">' +
    '<rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke="currentColor" stroke-width="2"/>' +
    '<line x1="9" y1="4" x2="9" y2="20" stroke="currentColor" stroke-width="2"/>' +
    "</svg>";

  var PRINT_SVG =
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true">' +
    '<path d="M6 9V3h12v6M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>' +
    '<rect x="6" y="14" width="12" height="7" fill="none" stroke="currentColor" stroke-width="2"/>' +
    "</svg>";

  var TOC_SVG =
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" aria-hidden="true">' +
    '<path d="M4 6h16M4 12h11M4 18h14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>' +
    "</svg>";

  function isHidden() {
    return document.documentElement.classList.contains(CLASS_NAME);
  }

  function syncSidebar() {
    var hidden = isHidden();
    var isDesktop = !DESKTOP_MQL || DESKTOP_MQL.matches;
    var sidebar = document.querySelector(".md-sidebar--primary");
    if (sidebar) {
      sidebar.hidden = Boolean(hidden && isDesktop);
    }
    var btn = document.getElementById(BTN_ID);
    if (btn) {
      var label = hidden ? "Show menu" : "Hide menu";
      btn.setAttribute("aria-label", label);
      btn.setAttribute("title", label);
      btn.setAttribute("aria-pressed", hidden ? "true" : "false");
      var text = btn.querySelector(".sidebar-toggle-label");
      if (text) text.textContent = label;
    }
  }

  function applyFontScale(idx, save) {
    fontScaleIdx = Math.max(0, Math.min(FONT_SCALES.length - 1, idx));
    var scale = FONT_SCALES[fontScaleIdx];
    document.documentElement.style.setProperty("--cs-font-scale", String(scale));
    if (save) {
      try {
        localStorage.setItem(FONT_SCALE_KEY, String(scale));
      } catch (_) {}
    }
    var bar = document.getElementById(TOC_FONT_BAR_ID);
    if (bar) {
      var dec = bar.querySelector("[data-font-action=\"dec\"]");
      var reset = bar.querySelector("[data-font-action=\"reset\"]");
      var inc = bar.querySelector("[data-font-action=\"inc\"]");
      if (dec) dec.disabled = fontScaleIdx === 0;
      if (inc) inc.disabled = fontScaleIdx === FONT_SCALES.length - 1;
      if (reset) reset.textContent = Math.round(scale * 100) + "%";
    }
  }

  function applyWideMode(isWide, save) {
    document.documentElement.classList.toggle(WIDE_CLASS, Boolean(isWide));
    if (save) {
      try {
        localStorage.setItem(WIDE_KEY, isWide ? "1" : "0");
      } catch (_) {}
    }
    var bar = document.getElementById(TOC_WIDTH_BAR_ID);
    if (bar) {
      var compactBtn = bar.querySelector("[data-width-mode=\"compact\"]");
      var wideBtn = bar.querySelector("[data-width-mode=\"wide\"]");
      if (compactBtn) compactBtn.setAttribute("aria-pressed", isWide ? "false" : "true");
      if (wideBtn) wideBtn.setAttribute("aria-pressed", isWide ? "true" : "false");
    }
  }

  function readSetting(key, legacyKey) {
    try {
      var val = localStorage.getItem(key);
      if (val !== null) return val;
      if (legacyKey) return localStorage.getItem(legacyKey);
    } catch (_) {}
    return null;
  }

  function restoreState() {
    try {
      if (readSetting(STORAGE_KEY, LEGACY_STORAGE_KEY) === "1") {
        document.documentElement.classList.add(CLASS_NAME);
      }
      if (readSetting(WIDE_KEY, LEGACY_WIDE_KEY) === "1") {
        document.documentElement.classList.add(WIDE_CLASS);
      }
      var savedScale = parseFloat(readSetting(FONT_SCALE_KEY, LEGACY_FONT_SCALE_KEY));
      if (!isNaN(savedScale)) {
        var found = FONT_SCALES.indexOf(savedScale);
        if (found !== -1) fontScaleIdx = found;
      }
    } catch (_) {}
    applyFontScale(fontScaleIdx, false);
    applyWideMode(document.documentElement.classList.contains(WIDE_CLASS), false);
    syncSidebar();
  }

  function getCleanHeadingText(el) {
    var clone = el.cloneNode(true);
    var links = clone.querySelectorAll(".headerlink");
    for (var i = 0; i < links.length; i++) {
      links[i].remove();
    }
    return (clone.textContent || "").replace(/\s+/g, " ").trim();
  }

  function ensureSectionCrumb() {
    var ellipsis = document.querySelector(".md-header__title > .md-header__ellipsis");
    if (!ellipsis) return null;
    var el = document.getElementById(SECTION_ID);
    if (!el) {
      el = document.createElement("div");
      el.id = SECTION_ID;
      el.className = "md-header__topic md-header__topic--section";
      el.hidden = true;
      var span = document.createElement("span");
      span.className = "md-ellipsis";
      el.appendChild(span);
      ellipsis.appendChild(el);
    }
    return el;
  }

  function ensureProgressBar() {
    if (!document.body) return null;
    var wrap = document.getElementById(PROGRESS_ID);
    if (!wrap) {
      wrap = document.createElement("div");
      wrap.id = PROGRESS_ID;
      wrap.className = "reading-progress";
      wrap.setAttribute("aria-hidden", "true");
      var bar = document.createElement("div");
      bar.className = "reading-progress__bar";
      wrap.appendChild(bar);
      document.body.appendChild(wrap);
    }
    return wrap.firstElementChild;
  }

  function updateReadingProgress() {
    var bar = ensureProgressBar();
    if (!bar) return;
    var scrollTop =
      window.scrollY ||
      window.pageYOffset ||
      document.documentElement.scrollTop ||
      (document.body ? document.body.scrollTop : 0) ||
      0;
    var docHeight = Math.max(
      document.documentElement.scrollHeight,
      document.body ? document.body.scrollHeight : 0
    );
    var scrollable = docHeight - window.innerHeight;
    var pct = scrollable > 0
      ? Math.min(100, Math.max(0, (scrollTop / scrollable) * 100))
      : 0;
    bar.style.width = pct.toFixed(2) + "%";
  }

  function updateSectionCrumb() {
    rafPending = false;
    updateReadingProgress();
    var el = ensureSectionCrumb();
    if (!el) return;
    var span = el.querySelector(".md-ellipsis");
    if (!span) return;

    if (!cachedHeadings.length) {
      el.hidden = true;
      span.textContent = "";
      return;
    }

    var header = document.querySelector(".md-header");
    var threshold = (header ? header.getBoundingClientRect().height : 48) + 40;
    var active = "";
    for (var i = 0; i < cachedHeadings.length; i++) {
      if (cachedHeadings[i].getBoundingClientRect().top <= threshold) {
        active = getCleanHeadingText(cachedHeadings[i]);
      } else {
        break;
      }
    }

    if (active) {
      span.textContent = active;
      el.hidden = false;
    } else {
      span.textContent = "";
      el.hidden = true;
    }
  }

  function scheduleSectionUpdate() {
    if (rafPending) return;
    rafPending = true;
    if (window.requestAnimationFrame) {
      window.requestAnimationFrame(updateSectionCrumb);
    } else {
      updateSectionCrumb();
    }
  }

  function refreshHeadings() {
    cachedHeadings = Array.prototype.slice.call(
      document.querySelectorAll(".md-content__inner h2")
    );
    ensureSectionCrumb();
    updateSectionCrumb();
    if (!scrollBound) {
      scrollBound = true;
      window.addEventListener("scroll", scheduleSectionUpdate, { passive: true });
      document.addEventListener("scroll", scheduleSectionUpdate, {
        passive: true,
        capture: true
      });
      window.addEventListener("resize", scheduleSectionUpdate, { passive: true });
    }
  }

  function closeTocDrawer() {
    document.documentElement.classList.remove(TOC_DRAWER_CLASS);
    var fab = document.getElementById(TOC_FAB_ID);
    if (fab) fab.setAttribute("aria-expanded", "false");
    var sidebar = document.querySelector(".md-sidebar--secondary");
    if (sidebar) {
      sidebar.style.transition = "";
      sidebar.style.transform = "";
    }
    var backdrop = document.getElementById(TOC_BACKDROP_ID);
    if (backdrop) {
      backdrop.style.transition = "";
      backdrop.style.opacity = "";
    }
  }

  function openTocDrawer() {
    // Close Material's left drawer if open so drawers never stack
    var leftToggle = document.getElementById("__drawer");
    if (leftToggle && leftToggle.checked) leftToggle.checked = false;
    document.documentElement.classList.add(TOC_DRAWER_CLASS);
    var fab = document.getElementById(TOC_FAB_ID);
    if (fab) fab.setAttribute("aria-expanded", "true");
  }

  function bindSwipeToClose(sidebar) {
    if (sidebar.dataset.tocSwipeBound === "1") return;
    sidebar.dataset.tocSwipeBound = "1";

    var startX = 0;
    var startY = 0;
    var lastDx = 0;
    var dragging = false;
    var lockedAxis = "";

    sidebar.addEventListener(
      "touchstart",
      function (e) {
        if (
          !document.documentElement.classList.contains(TOC_DRAWER_CLASS) ||
          (TOC_SIDEBAR_MQL && TOC_SIDEBAR_MQL.matches) ||
          !e.touches ||
          e.touches.length !== 1
        ) {
          return;
        }
        startX = e.touches[0].clientX;
        startY = e.touches[0].clientY;
        lastDx = 0;
        dragging = true;
        lockedAxis = "";
      },
      { passive: true }
    );

    sidebar.addEventListener(
      "touchmove",
      function (e) {
        if (!dragging || !e.touches || e.touches.length !== 1) return;
        var dx = e.touches[0].clientX - startX;
        var dy = e.touches[0].clientY - startY;

        if (!lockedAxis) {
          if (Math.abs(dx) < 10 && Math.abs(dy) < 10) return;
          lockedAxis = Math.abs(dx) > Math.abs(dy) * 1.2 ? "x" : "y";
        }
        if (lockedAxis !== "x") return;

        lastDx = Math.max(0, dx);
        sidebar.style.transition = "none";
        sidebar.style.transform = "translateX(" + lastDx + "px)";

        var backdrop = document.getElementById(TOC_BACKDROP_ID);
        if (backdrop) {
          var width = sidebar.getBoundingClientRect().width || 280;
          var ratio = Math.max(0, 1 - lastDx / width);
          backdrop.style.transition = "none";
          backdrop.style.opacity = String(ratio);
        }
      },
      { passive: true }
    );

    function finishDrag() {
      if (!dragging) return;
      dragging = false;
      var shouldClose = lockedAxis === "x" && lastDx > 65;
      sidebar.style.transition = "";
      sidebar.style.transform = "";
      var backdrop = document.getElementById(TOC_BACKDROP_ID);
      if (backdrop) {
        backdrop.style.transition = "";
        backdrop.style.opacity = "";
      }
      if (shouldClose) {
        closeTocDrawer();
      }
    }

    sidebar.addEventListener("touchend", finishDrag, { passive: true });
    sidebar.addEventListener("touchcancel", finishDrag, { passive: true });

    // Close drawer cleanly when tapping any heading link inside it
    sidebar.addEventListener("click", function (e) {
      if (
        document.documentElement.classList.contains(TOC_DRAWER_CLASS) &&
        e.target &&
        e.target.closest &&
        e.target.closest(".md-nav__link[href]")
      ) {
        closeTocDrawer();
      }
    });
  }

  function mountMobileTocDrawer() {
    if (!document.body) return;
    var sidebar = document.querySelector(".md-sidebar--secondary");
    var tocList = document.querySelector(".md-sidebar--secondary [data-md-component=\"toc\"]");
    var hasToc = Boolean(sidebar && tocList && tocList.children.length);

    var fab = document.getElementById(TOC_FAB_ID);
    if (!fab) {
      fab = document.createElement("button");
      fab.id = TOC_FAB_ID;
      fab.type = "button";
      fab.className = "toc-fab";
      fab.innerHTML = TOC_SVG + "<span>TOC</span>";
      fab.setAttribute("aria-label", "Open table of contents");
      fab.setAttribute("aria-expanded", "false");
      fab.addEventListener("click", openTocDrawer);
      document.body.appendChild(fab);
    }
    fab.hidden = !hasToc;

    var backdrop = document.getElementById(TOC_BACKDROP_ID);
    if (!backdrop) {
      backdrop = document.createElement("div");
      backdrop.id = TOC_BACKDROP_ID;
      backdrop.className = "toc-backdrop";
      backdrop.setAttribute("aria-hidden", "true");
      backdrop.addEventListener("click", closeTocDrawer);
      document.body.appendChild(backdrop);
    }

    if (hasToc) {
      var title = sidebar.querySelector('.md-nav__title[for="__toc"]');
      if (title && !document.getElementById(TOC_CLOSE_ID)) {
        var closeBtn = document.createElement("button");
        closeBtn.id = TOC_CLOSE_ID;
        closeBtn.type = "button";
        closeBtn.className = "toc-close-btn";
        closeBtn.setAttribute("aria-label", "Close table of contents");
        closeBtn.innerHTML = "&times;";
        closeBtn.addEventListener("click", function (e) {
          e.preventDefault();
          e.stopPropagation();
          closeTocDrawer();
        });
        title.appendChild(closeBtn);
      }
      bindSwipeToClose(sidebar);
    }

    if (!drawerGlobalBound) {
      drawerGlobalBound = true;
      document.addEventListener("keydown", function (e) {
        if (e.key === "Escape") closeTocDrawer();
      });
      var leftToggle = document.getElementById("__drawer");
      if (leftToggle) {
        leftToggle.addEventListener("change", function () {
          if (leftToggle.checked) closeTocDrawer();
        });
      }
      if (TOC_SIDEBAR_MQL) {
        var onBreakpoint = function (ev) {
          if (ev.matches) closeTocDrawer();
        };
        if (TOC_SIDEBAR_MQL.addEventListener) {
          TOC_SIDEBAR_MQL.addEventListener("change", onBreakpoint);
        } else if (TOC_SIDEBAR_MQL.addListener) {
          TOC_SIDEBAR_MQL.addListener(onBreakpoint);
        }
      }
    }

    // Ensure drawer resets when navigating between pages
    closeTocDrawer();
  }

  function mountTocActions() {
    var inner = document.querySelector(".md-sidebar--secondary .md-sidebar__inner");
    var tocList = document.querySelector(".md-sidebar--secondary [data-md-component=\"toc\"]");
    if (!inner || !tocList || !tocList.children.length) return;

    if (!document.getElementById(TOC_FONT_BAR_ID)) {
      var fontBar = document.createElement("div");
      fontBar.id = TOC_FONT_BAR_ID;
      fontBar.className = "toc-font-bar";
      fontBar.setAttribute("role", "group");
      fontBar.setAttribute("aria-label", "Reading font size");

      var decBtn = document.createElement("button");
      decBtn.type = "button";
      decBtn.className = "toc-font-btn";
      decBtn.dataset.fontAction = "dec";
      decBtn.textContent = "A−";
      decBtn.title = "Decrease font size";
      decBtn.addEventListener("click", function () {
        applyFontScale(fontScaleIdx - 1, true);
        refreshTableScrollCues();
        updateReadingProgress();
      });

      var resetBtn = document.createElement("button");
      resetBtn.type = "button";
      resetBtn.className = "toc-font-btn toc-font-btn--reset";
      resetBtn.dataset.fontAction = "reset";
      resetBtn.title = "Reset font size to 100%";
      resetBtn.addEventListener("click", function () {
        applyFontScale(DEFAULT_SCALE_IDX, true);
        refreshTableScrollCues();
        updateReadingProgress();
      });

      var incBtn = document.createElement("button");
      incBtn.type = "button";
      incBtn.className = "toc-font-btn";
      incBtn.dataset.fontAction = "inc";
      incBtn.textContent = "A+";
      incBtn.title = "Increase font size";
      incBtn.addEventListener("click", function () {
        applyFontScale(fontScaleIdx + 1, true);
        refreshTableScrollCues();
        updateReadingProgress();
      });

      fontBar.appendChild(decBtn);
      fontBar.appendChild(resetBtn);
      fontBar.appendChild(incBtn);
      inner.appendChild(fontBar);
      applyFontScale(fontScaleIdx, false);
    }

    if (!document.getElementById(TOC_WIDTH_BAR_ID)) {
      var widthBar = document.createElement("div");
      widthBar.id = TOC_WIDTH_BAR_ID;
      widthBar.className = "toc-width-bar";
      widthBar.setAttribute("role", "group");
      widthBar.setAttribute("aria-label", "Reading width");

      var compactBtn = document.createElement("button");
      compactBtn.type = "button";
      compactBtn.className = "toc-width-btn";
      compactBtn.dataset.widthMode = "compact";
      compactBtn.textContent = "Compact";
      compactBtn.title = "Narrow centered column (52rem)";
      compactBtn.addEventListener("click", function () {
        applyWideMode(false, true);
        refreshTableScrollCues();
        updateReadingProgress();
      });

      var wideBtn = document.createElement("button");
      wideBtn.type = "button";
      wideBtn.className = "toc-width-btn";
      wideBtn.dataset.widthMode = "wide";
      wideBtn.textContent = "Wide";
      wideBtn.title = "Expand to full available width";
      wideBtn.addEventListener("click", function () {
        applyWideMode(true, true);
        refreshTableScrollCues();
        updateReadingProgress();
      });

      widthBar.appendChild(compactBtn);
      widthBar.appendChild(wideBtn);
      inner.appendChild(widthBar);
      applyWideMode(document.documentElement.classList.contains(WIDE_CLASS), false);
    }

    if (document.getElementById(TOC_ACTIONS_ID)) return;

    var bar = document.createElement("div");
    bar.id = TOC_ACTIONS_ID;
    bar.className = "toc-actions";

    var topBtn = document.createElement("button");
    topBtn.type = "button";
    topBtn.className = "toc-action-btn";
    topBtn.textContent = "↑ Top";
    topBtn.title = "Scroll to top";
    topBtn.addEventListener("click", function () {
      closeTocDrawer();
      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    var printBtn = document.createElement("button");
    printBtn.type = "button";
    printBtn.className = "toc-action-btn";
    printBtn.innerHTML = PRINT_SVG + "<span>Print</span>";
    printBtn.title = "Print this page (A4 / Legal)";
    printBtn.addEventListener("click", function () {
      closeTocDrawer();
      window.print();
    });

    bar.appendChild(topBtn);
    bar.appendChild(printBtn);
    inner.appendChild(bar);
  }

  function updateTableCue(wrap) {
    var overflow = wrap.scrollWidth > wrap.clientWidth + 2;
    var left = overflow && wrap.scrollLeft > 2;
    var right = overflow && wrap.scrollLeft + wrap.clientWidth < wrap.scrollWidth - 2;
    wrap.dataset.scrollLeft = left ? "1" : "0";
    wrap.dataset.scrollRight = right ? "1" : "0";

    var hint = wrap.previousElementSibling;
    if (!hint || !hint.classList || !hint.classList.contains("table-scroll-hint")) {
      hint = document.createElement("div");
      hint.className = "table-scroll-hint";
      hint.textContent = "Swipe table →";
      hint.setAttribute("aria-hidden", "true");
      wrap.parentNode.insertBefore(hint, wrap);
    }
    hint.hidden = !overflow;
  }

  function refreshTableScrollCues() {
    var wraps = document.querySelectorAll(".md-content .md-typeset__scrollwrap");
    for (var i = 0; i < wraps.length; i++) {
      (function (wrap) {
        if (wrap.dataset.scrollCueBound !== "1") {
          wrap.dataset.scrollCueBound = "1";
          wrap.addEventListener(
            "scroll",
            function () {
              updateTableCue(wrap);
            },
            { passive: true }
          );
        }
        updateTableCue(wrap);
      })(wraps[i]);
    }
    if (!tableResizeBound) {
      tableResizeBound = true;
      window.addEventListener("resize", refreshTableScrollCues, { passive: true });
    }
  }

  function mountUI() {
    var header = document.querySelector(".md-header__inner");
    var title = document.querySelector(".md-header__title");
    if (header && title && !document.getElementById(BTN_ID)) {
      var btn = document.createElement("button");
      btn.id = BTN_ID;
      btn.type = "button";
      btn.className = "md-header__button md-icon sidebar-toggle-btn";
      btn.innerHTML =
        ICON_SVG + '<span class="sidebar-toggle-label">Hide menu</span>';

      btn.addEventListener("click", function () {
        var hidden = document.documentElement.classList.toggle(CLASS_NAME);
        try {
          localStorage.setItem(STORAGE_KEY, hidden ? "1" : "0");
        } catch (_) {}
        syncSidebar();
      });

      header.insertBefore(btn, title);
    }

    syncSidebar();
    refreshHeadings();
    mountTocActions();
    mountMobileTocDrawer();
    refreshTableScrollCues();
    // Retry shortly in case Material finishes wrapping <table> elements after DOM swap
    window.setTimeout(refreshTableScrollCues, 120);
  }

  restoreState();

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountUI);
  } else {
    mountUI();
  }

  // Re-sync after Material for MkDocs instant navigation swaps page DOM
  if (typeof document$ !== "undefined" && document$.subscribe) {
    document$.subscribe(mountUI);
  }

  // Re-sync if viewport crosses mobile/desktop breakpoint
  if (DESKTOP_MQL) {
    if (DESKTOP_MQL.addEventListener) {
      DESKTOP_MQL.addEventListener("change", syncSidebar);
    } else if (DESKTOP_MQL.addListener) {
      DESKTOP_MQL.addListener(syncSidebar);
    }
  }
})();
