// Nav toggle (phones) and print button. No storage; state lives in the page or URL.
(function () {
  var toggle = document.querySelector(".nav-toggle");
  var links = document.getElementById("nav-links");
  if (toggle && links) {
    toggle.addEventListener("click", function () {
      var open = links.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }
  // Esc closes an open dropdown (e.g. Elsewhere); focus goes back to its toggle if it was inside.
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    document.querySelectorAll(".nav-more details[open]").forEach(function (d) {
      var hadFocus = d.contains(document.activeElement);
      d.open = false;
      if (hadFocus) d.querySelector("summary").focus();
    });
  });
  // A click outside an open dropdown closes it.
  document.addEventListener("click", function (e) {
    document.querySelectorAll(".nav-more details[open]").forEach(function (d) {
      if (!d.contains(e.target)) d.open = false;
    });
  });
  document.querySelectorAll("[data-print]").forEach(function (b) {
    b.addEventListener("click", function () { window.print(); });
  });
})();

// CV focus: chips choose which facets of the CV show. By default every chip is pressed except the
// opt-in ones (e.g. aspirations), and the whole CV shows apart from their items; unpressing a chip
// hides what's only on its facet. The choice lives in the URL (?focus=backend,ai; none when it's
// the default) and nowhere else. Without JS the chips stay hidden and the CV shows whole.
(function () {
  var box = document.querySelector(".cv-focus");
  if (!box) return;
  var cv = document.querySelector(".cv");
  var chips = Array.prototype.slice.call(box.querySelectorAll(".chip"));
  var status = box.querySelector(".cv-focus-status");
  var items = Array.prototype.slice.call(cv.querySelectorAll("[data-facets]"));
  var facetsOf = function (el) { return el.getAttribute("data-facets").split(" ").filter(Boolean); };

  // Only chips with something on this page (the abbreviated CV leaves some roles out).
  var present = {};
  items.forEach(function (el) { facetsOf(el).forEach(function (f) { present[f] = true; }); });
  chips.forEach(function (c) { if (!present[c.dataset.facet]) c.hidden = true; });
  var shown = chips.filter(function (c) { return !c.hidden; });
  var known = shown.map(function (c) { return c.dataset.facet; });
  // Opt-in facets: their items show only while their chip is pressed, which adds them to the rest.
  var optIn = shown.filter(function (c) { return c.hasAttribute("data-opt-in"); })
    .map(function (c) { return c.dataset.facet; });
  var isOptIn = function (f) { return optIn.indexOf(f) >= 0; };
  var regular = known.filter(function (f) { return !isOptIn(f); });
  var has = function (list, f) { return list.indexOf(f) >= 0; };
  var same = function (a, b) {
    return a.length === b.length && a.every(function (f) { return has(b, f); });
  };

  function fromUrl() {
    var raw = new URLSearchParams(location.search).get("focus");
    if (raw === null) return regular.slice();  // the default
    return raw.split(",").filter(function (f) { return has(known, f); });
  }

  function apply(focus) {
    var narrowing = focus.filter(function (f) { return !isOptIn(f); });
    var all = same(narrowing, regular);  // every regular chip pressed: nothing narrowed
    chips.forEach(function (c) { c.setAttribute("aria-pressed", has(focus, c.dataset.facet) ? "true" : "false"); });
    items.forEach(function (el) {
      var fs = facetsOf(el);
      var match = fs.length && fs.every(isOptIn)
        ? fs.some(function (f) { return has(focus, f); })
        : all || fs.some(function (f) { return has(narrowing, f); });
      el.classList.toggle("focus-out", !match);
    });
    // A list with nothing left goes; a role with nothing left shrinks to its heading line.
    cv.querySelectorAll("ul").forEach(function (ul) {
      if (!ul.querySelector("li[data-facets]")) return;
      ul.classList.toggle("focus-out", !ul.querySelector("li[data-facets]:not(.focus-out)"));
    });
    // A section with nothing left goes, heading and all.
    cv.querySelectorAll(".cv-section").forEach(function (sec) {
      sec.classList.toggle("focus-out", !sec.querySelector("[data-facets]:not(.focus-out)"));
    });
    cv.querySelectorAll(".role").forEach(function (r) {
      r.classList.toggle("focus-collapsed", !all && !r.querySelector("[data-facets]:not(.focus-out)"));
    });
    var isDefault = same(focus, regular);
    status.innerHTML = "";
    if (!isDefault) {
      var reset = document.createElement("button");
      reset.type = "button";
      reset.className = "linklike";
      reset.textContent = "Reset";
      reset.addEventListener("click", function () { set(regular.slice()); });
      status.appendChild(reset);
    }
    document.dispatchEvent(new Event("cv:changed"));  // pagination redoes the pages
  }

  function set(focus) {
    var url = new URL(location.href);
    if (same(focus, regular)) url.searchParams.delete("focus");
    else url.searchParams.set("focus", focus.join(","));
    history.replaceState(null, "", url.pathname + url.search.replace(/%2C/g, ",") + url.hash);
    apply(focus);
  }

  chips.forEach(function (c) {
    c.addEventListener("click", function () {
      var focus = fromUrl();
      var i = focus.indexOf(c.dataset.facet);
      if (i >= 0) focus.splice(i, 1); else focus.push(c.dataset.facet);
      set(focus);
    });
  });

  box.hidden = false;
  apply(fromUrl());
})();

// CV pagination on screen: the CV's content laid out on letter-size sheets (8.5 x 11), like a
// printed document. Whole blocks move to the next sheet (a role, a paragraph, a list); a heading
// goes with what follows it. Redone when the focus or the window width changes. On narrow screens,
// and in print (the browser paginates there), it's one continuous sheet.
(function () {
  var box = document.querySelector("[data-paginate]");
  if (!box) return;
  var first = box.querySelector(".sheet");
  var nodes = Array.prototype.slice.call(first.children);
  var RATIO = 11 / 8.5;
  var narrow = window.matchMedia("(max-width: 720px)");

  function sheet() {
    var s = document.createElement("article");
    s.className = first.className;
    return s;
  }

  function single() {
    box.querySelectorAll(".page-number").forEach(function (n) { n.remove(); });
    box.querySelectorAll(".sheet").forEach(function (s) { if (s !== first) s.remove(); });
    nodes.forEach(function (n) { first.appendChild(n); });
    first.style.height = "";
    box.classList.remove("paged");
  }

  function paginate() {
    single();
    if (narrow.matches) return;
    box.classList.add("paged");
    var height = Math.round(first.getBoundingClientRect().width * RATIO);
    var cs = getComputedStyle(first);
    var room = height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    var page = first, pages = [first];
    nodes.forEach(function (n) { n.remove(); });  // then back in one at a time, measuring
    nodes.forEach(function (n) {
      page.appendChild(n);
      if (page.scrollHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom) <= room
          || page.children.length === 1) return;
      // Doesn't fit: start a new sheet with it, taking along headings it follows.
      var moving = [n];
      var prev = n.previousElementSibling;
      while (prev && /^H[1-6]$/.test(prev.tagName) && prev.previousElementSibling) {
        moving.unshift(prev);
        prev = prev.previousElementSibling;
      }
      page = sheet();
      box.appendChild(page);
      pages.push(page);
      moving.forEach(function (m) { page.appendChild(m); });
    });
    pages.forEach(function (p, i) {
      p.style.height = height + "px";
      var num = document.createElement("p");
      num.className = "page-number";
      num.textContent = "Page " + (i + 1) + " of " + pages.length;
      p.appendChild(num);
    });
  }

  var timer;
  function later() { clearTimeout(timer); timer = setTimeout(paginate, 100); }
  document.addEventListener("cv:changed", paginate);
  window.addEventListener("resize", later);
  window.addEventListener("beforeprint", single);
  window.addEventListener("afterprint", paginate);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(paginate);
  paginate();
})();
