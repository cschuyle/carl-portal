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
