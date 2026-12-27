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

// CV pagination on screen: the CV's content laid out on letter-size sheets (8.5 x 11), like a
// printed document. Whole blocks move to the next sheet (a role, a paragraph, a list); a heading
// goes with what follows it. Redone when the window width changes. On narrow screens,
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
  window.addEventListener("resize", later);
  window.addEventListener("beforeprint", single);
  window.addEventListener("afterprint", paginate);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(paginate);
  paginate();
})();
