// Project map: projects as tiles, the links between them as lines. The layout is settled before
// anything is drawn, and again when the canvas changes size; otherwise a tile moves only while it's
// dragged.
// Hover or focus a project to light up its links; click (or Enter) to read about it in the panel.
// The chosen project lives in the URL hash (map.html#morsor) and nowhere else.
// Without this script the page shows the same content as a list.
(function () {
  var root = document.querySelector(".map");
  var dataEl = document.getElementById("map-data");
  if (!root || !dataEl || !window.SVGElement) return;
  var data = JSON.parse(dataEl.textContent);
  var svg = root.querySelector(".map-svg");
  var stage = root.querySelector(".map-stage");
  var panel = root.querySelector(".map-panel");
  var emptyPanel = panel.innerHTML;
  var NS = "http://www.w3.org/2000/svg";

  root.hidden = false;
  var tip = document.createElement("div");                  // hover tooltip: the project's tagline
  tip.className = "map-tip";
  tip.hidden = true;
  tip.setAttribute("aria-hidden", "true");
  stage.appendChild(tip);
  document.querySelector(".map-list").hidden = true;

  function el(name, attrs, parent) {
    var e = document.createElementNS(NS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function nameHtml(n) {
    if (n.dot && n.name.slice(-1) === ".") {
      return esc(n.name.slice(0, -1)) + '<span style="color: ' + esc(n.dot) + '">.</span>';
    }
    return esc(n.name);
  }

  // --- Model -------------------------------------------------------------------------------
  var bySlug = {};
  var nodes = data.nodes.map(function (n) {
    var m = { d: n, x: 0, y: 0 };
    bySlug[n.slug] = m;
    return m;
  });
  var links = data.links.map(function (l) {
    return { d: l, a: bySlug[l.from], b: bySlug[l.to] };
  });
  function neighbours(m) {
    var out = {};
    out[m.d.slug] = true;
    links.forEach(function (l) {
      if (l.a === m) out[l.b.d.slug] = true;
      if (l.b === m) out[l.a.d.slug] = true;
    });
    return out;
  }

  // --- Drawing ------------------------------------------------------------------------------
  // A tile: the project's image (1200x750, so 8:5) with its name beneath. TW, TH: the whole tile.
  var TW, TH, PAD = 5, LABEL = 28;
  function tileSize(w) {
    TW = w;
    TH = PAD + TW / 1.6 + LABEL;
  }
  tileSize(160);

  var gLinks = el("g", { class: "map-links" }, svg);
  var gNodes = el("g", { class: "map-nodes" }, svg);
  var gLabels = el("g", { class: "map-labels", "aria-hidden": "true" }, svg);   // over the tiles, to stay readable

  links.forEach(function (l) {
    l.path = el("path", { class: "map-link" + (l.d.planned ? " planned" : "") + (l.d.weak ? " weak" : "") }, gLinks);
    l.text = el("text", { class: "map-link-label", "text-anchor": "middle" }, gLabels);
    l.text.textContent = l.d.label;
  });
  nodes.forEach(function (m) {
    var n = m.d;
    var g = el("g", { class: "map-node" + (n.ready ? "" : " soon"), tabindex: "0", role: "button",
      "aria-label": n.name + (n.ready ? "" : " (not quite ready)") }, gNodes);
    if (n.color) { g.classList.add("tinted"); g.style.setProperty("--tile", n.color); }
    m.tile = el("rect", { class: "map-tile", rx: 8 }, g);
    m.img = n.image ? el("image", { href: n.image, preserveAspectRatio: "xMinYMin slice" }, g) : null;
    m.label = el("text", { class: "map-name", "text-anchor": "middle" }, g);
    m.label.textContent = n.name;
    if (!n.ready) {
      m.pill = el("text", { class: "map-pill", "text-anchor": "end" }, g);
      m.pill.textContent = "stay tuned";
    }
    m.g = g;
  });
  function sizeTiles() {
    nodes.forEach(function (m) {
      var iw = TW - 2 * PAD;
      m.tile.setAttribute("x", -TW / 2); m.tile.setAttribute("y", -TH / 2);
      m.tile.setAttribute("width", TW); m.tile.setAttribute("height", TH);
      if (m.img) {
        m.img.setAttribute("x", -iw / 2); m.img.setAttribute("y", -TH / 2 + PAD);
        m.img.setAttribute("width", iw); m.img.setAttribute("height", iw / 1.6);
      }
      m.label.setAttribute("y", TH / 2 - LABEL / 2 + 5);
      if (m.pill) { m.pill.setAttribute("x", TW / 2); m.pill.setAttribute("y", -TH / 2 - 6); }
    });
  }

  function draw() {
    links.forEach(function (l) {
      var ax = l.a.x, ay = l.a.y, bx = l.b.x, by = l.b.y;
      var dx = bx - ax, dy = by - ay;
      // A gentle curve: control point off the midpoint, perpendicular to the line.
      var cx = (ax + bx) / 2 - dy * 0.12, cy = (ay + by) / 2 + dx * 0.12;
      l.path.setAttribute("d", "M" + ax + "," + ay + " Q" + cx + "," + cy + " " + bx + "," + by);
      // Label at the curve's midpoint (t = .5 of a quadratic Bézier).
      l.text.setAttribute("x", (ax + 2 * cx + bx) / 4);
      l.text.setAttribute("y", (ay + 2 * cy + by) / 4 - 6);
    });
    nodes.forEach(function (m) {
      m.g.setAttribute("transform", "translate(" + m.x.toFixed(1) + "," + m.y.toFixed(1) + ")");
    });
  }

  // --- Layout: map.yaml's positions, when they fit -----------------------------------------
  // Each tile's `at` is a fraction of the way across and down the canvas. The tiles shrink a little
  // if that's what it takes to keep them apart; if even that isn't enough (a phone), they start
  // from there and get nudged apart.
  var placed = nodes.every(function (m) { return m.d.at; });
  function place() {
    nodes.forEach(function (m) {
      m.x = TW / 2 + 8 + m.d.at[0] * (W - TW - 16);
      m.y = TH / 2 + 18 + m.d.at[1] * (H - TH - 26);
    });
    return nodes.every(function (a, i) {
      return nodes.slice(i + 1).every(function (b) {
        return Math.abs(a.x - b.x) >= TW + 12 || Math.abs(a.y - b.y) >= TH + 16;
      });
    });
  }
  function placeToFit() {
    if (!placed) return false;
    for (var w = 160; w >= 104; w -= 4) {
      tileSize(w);
      if (place()) return true;
    }
    tileSize(W < 560 ? 96 : 104);
    place();
    spread();
    return true;
  }
  function spread() {
    var gapX = TW + 6, gapY = TH + 14;
    for (var step = 0, moved = true; moved && step < 2000; step++) {
      moved = false;
      nodes.forEach(function (a, i) {
        nodes.slice(i + 1).forEach(function (b) {
          var dx = b.x - a.x, dy = b.y - a.y;
          var ox = gapX - Math.abs(dx), oy = gapY - Math.abs(dy);
          if (ox < 0.5 || oy < 0.5) return;
          moved = true;
          // Part along the shorter way; now and then the other, so a tile at the edge isn't stuck.
          if ((ox < oy) !== (step % 7 === 6)) { ox *= dx < 0 ? -0.25 : 0.25; a.x -= ox; b.x += ox; }
          else { oy *= dy < 0 ? -0.25 : 0.25; a.y -= oy; b.y += oy; }
          clamp(a); clamp(b);
        });
      });
    }
  }

  // --- Layout: otherwise, worked out off screen, for each canvas size ----------------------
  // Tiles push apart and never overlap; links pull toward a length; everything drifts to the
  // middle. Run to rest from fixed starting points, so the same data always gives the same map.
  var W = 0, H = 0;
  function clamp(m) {
    m.x = Math.max(TW / 2 + 8, Math.min(W - TW / 2 - 8, m.x));
    m.y = Math.max(TH / 2 + 18, Math.min(H - TH / 2 - 8, m.y));
  }
  function layout() {
    nodes.forEach(function (m, i) {
      var a = (i / nodes.length) * Math.PI * 2;
      m.x = W / 2 + Math.cos(a) * W * 0.3; m.y = H / 2 + Math.sin(a) * H * 0.3;
      m.vx = m.vy = 0;
    });
    var gapX = TW + 40, gapY = TH + 40;
    var scale = Math.max(1, Math.min(W / 900, H / 600));     // a bigger canvas spreads things out
    for (var step = 0, alpha = 1; step < 400; step++, alpha *= 0.99) {
      var i, j, a, b, dx, dy, d, f;
      for (i = 0; i < nodes.length; i++) {
        a = nodes[i];
        for (j = i + 1; j < nodes.length; j++) {
          b = nodes[j];
          dx = b.x - a.x; dy = b.y - a.y; d = Math.sqrt(dx * dx + dy * dy) || 1;
          f = 30000 * scale * scale / (d * d);
          a.vx -= dx / d * f * alpha; a.vy -= dy / d * f * alpha;
          b.vx += dx / d * f * alpha; b.vy += dy / d * f * alpha;
          var ox = gapX - Math.abs(dx), oy = gapY - Math.abs(dy);
          if (ox > 0 && oy > 0) {                             // overlapping: part along the shorter way
            if (ox / gapX < oy / gapY) { f = ox / 2 * (dx < 0 ? -1 : 1); a.x -= f; b.x += f; }
            else { f = oy / 2 * (dy < 0 ? -1 : 1); a.y -= f; b.y += f; }
          }
        }
      }
      links.forEach(function (l) {
        var len = (l.d.weak ? 300 : 220) * scale, k = l.d.weak ? 0.004 : 0.03;
        dx = l.b.x - l.a.x; dy = l.b.y - l.a.y; d = Math.sqrt(dx * dx + dy * dy) || 1;
        f = (d - len) * k * alpha;
        l.a.vx += dx / d * f; l.a.vy += dy / d * f; l.b.vx -= dx / d * f; l.b.vy -= dy / d * f;
      });
      nodes.forEach(function (m) {
        m.vx += (W / 2 - m.x) * 0.01 * alpha; m.vy += (H / 2 - m.y) * 0.02 * alpha;
        m.vx *= 0.8; m.vy *= 0.8;
        m.x += m.vx; m.y += m.vy;
        clamp(m);
      });
    }
  }

  function resize() {
    var w = stage.clientWidth, h = stage.clientHeight;
    if (!w || !h) return;
    if (w === W && h === H) return;
    // A new size (a resized window, or zooming in or out) gets a fresh layout to fit it, so
    // nobody has to drag tiles apart. Tiles dragged earlier go back into the layout.
    W = w; H = h;
    if (!placeToFit()) {
      tileSize(W < 560 ? 112 : 160);
      layout();
    }
    sizeTiles();
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    draw();
  }

  // --- Highlighting and selection ----------------------------------------------------------
  var selected = null, hovered = null;
  function light() {
    var focus = hovered || selected;
    var near = focus ? neighbours(focus) : null;
    svg.classList.toggle("has-focus", !!focus);
    nodes.forEach(function (m) {
      m.g.classList.toggle("lit", !!near && !!near[m.d.slug]);
      m.g.classList.toggle("selected", m === selected);
    });
    links.forEach(function (l) {
      var on = !!focus && (l.a === focus || l.b === focus);
      l.path.classList.toggle("lit", on);
      l.text.classList.toggle("lit", on);
    });
  }

  function relations(m) {
    var out = [];
    links.forEach(function (l) {
      if (l.a === m) out.push({ text: l.d.label, other: l.b, planned: l.d.planned });
      if (l.b === m) out.push({ text: l.d.inverse, other: l.a, planned: l.d.planned });
    });
    return out;
  }

  // GitHub mark: Simple Icons (CC0)
  var GITHUB = '<svg class="btn-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/></svg>Source';

  function showPanel(m) {
    if (!m) { panel.innerHTML = emptyPanel; return; }
    var n = m.d, h = "";
    h += '<button type="button" class="map-close" aria-label="Close">×</button>';
    if (n.image) h += '<img class="map-panel-img" src="' + esc(n.image) + '" alt="">';
    h += "<h2>" + nameHtml(n) + "</h2>";
    h += '<p class="card-tagline">' + n.tagline + "</p>";
    if (!n.ready) h += '<p class="map-soon">Not quite ready; stay tuned!</p>';
    h += n.summary;  // already paragraphs
    if (n.stack.length) {
      h += '<ul class="tags" aria-label="Built with">' + n.stack.map(function (t) {
        return "<li>" + esc(t) + "</li>";
      }).join("") + "</ul>";
    }
    if (n.ready) {
      h += '<div class="card-links">';
      n.links.forEach(function (l, i) {
        var gh = l.href.indexOf("https://github.com/") === 0;
        h += '<a class="btn' + (gh ? " btn-repo" : "") + (i === 0 ? " btn-primary" : "") + '" href="' + esc(l.href) +
          '" target="_blank" rel="noopener">' + (gh ? GITHUB : esc(l.text)) + "</a>";
      });
      h += '<a class="btn" href="index.html#' + esc(n.anchor) + '">More in the portfolio</a></div>';
    }
    var rel = relations(m);
    if (rel.length) {
      h += '<h3>Connections</h3><ul class="map-rel">' + rel.map(function (r) {
        return "<li>" + esc(r.text.charAt(0).toUpperCase() + r.text.slice(1)) +
          ' <button type="button" class="map-go" data-go="' + esc(r.other.d.slug) + '">' +
          nameHtml(r.other.d) + "</button>" + (r.planned ? ' <span class="map-later">(planned)</span>' : "") + "</li>";
      }).join("") + "</ul>";
    }
    panel.innerHTML = h;
  }

  function select(m, fromHash) {
    selected = m;
    light();
    showPanel(m);
    if (!fromHash) {
      history.replaceState(null, "", m ? "#" + m.d.slug : location.pathname + location.search);
    }
    if (m && !fromHash && window.innerWidth < 900) panel.scrollIntoView({ block: "nearest" });
  }
  function fromHash() {
    select(bySlug[decodeURIComponent(location.hash.slice(1))] || null, true);
  }

  panel.addEventListener("click", function (e) {
    var go = e.target.closest("[data-go]");
    if (go) { var m = bySlug[go.getAttribute("data-go")]; select(m); m.g.focus(); return; }
    if (e.target.closest(".map-close")) select(null);
  });

  // --- Tooltip -----------------------------------------------------------------------------
  function showTip(m) {
    tip.innerHTML = m.d.tagline;
    tip.hidden = false;
    var t = m.tile.getBoundingClientRect(), s = stage.getBoundingClientRect();
    var x = t.left + t.width / 2 - s.left, y = t.top - s.top;
    var half = tip.offsetWidth / 2;
    tip.style.left = Math.max(half + 4, Math.min(s.width - half - 4, x)) + "px";
    tip.style.top = y + "px";
    tip.classList.toggle("below", y - tip.offsetHeight - 10 < 0);
    if (tip.classList.contains("below")) tip.style.top = (t.bottom - s.top) + "px";
  }
  function hideTip() { tip.hidden = true; }

  // --- Pointer and keyboard ----------------------------------------------------------------
  function svgPoint(e) {
    var p = svg.createSVGPoint();
    p.x = e.clientX; p.y = e.clientY;
    return p.matrixTransform(svg.getScreenCTM().inverse());
  }
  var drag = null;
  nodes.forEach(function (m) {
    m.g.addEventListener("pointerenter", function () { hovered = m; light(); if (!drag) showTip(m); });
    m.g.addEventListener("pointerleave", function () { if (hovered === m) { hovered = null; light(); hideTip(); } });
    m.g.addEventListener("focus", function () { hovered = m; light(); showTip(m); });
    m.g.addEventListener("blur", function () { if (hovered === m) { hovered = null; light(); hideTip(); } });
    m.g.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(selected === m ? null : m); }
    });
    m.g.addEventListener("pointerdown", function (e) {
      var p = svgPoint(e);
      drag = { m: m, dx: m.x - p.x, dy: m.y - p.y, sx: e.clientX, sy: e.clientY, moved: false };
      gNodes.appendChild(m.g);                              // the dragged tile on top
      m.g.setPointerCapture(e.pointerId);                   // so the click lands on the tile too
      e.preventDefault();
    });
  });
  gNodes.addEventListener("pointermove", function (e) {
    if (!drag) return;
    if (!drag.moved && Math.abs(e.clientX - drag.sx) + Math.abs(e.clientY - drag.sy) < 5) return;
    drag.moved = true;
    svg.classList.add("dragging");
    hideTip();
    var p = svgPoint(e);
    drag.m.x = p.x + drag.dx; drag.m.y = p.y + drag.dy;
    clamp(drag.m);
    draw();
  });
  function endDrag(e) {
    if (!drag) return;
    var m = drag.m, moved = drag.moved;
    drag = null;
    svg.classList.remove("dragging");
    if (m.g.hasPointerCapture && m.g.hasPointerCapture(e.pointerId)) m.g.releasePointerCapture(e.pointerId);
    if (!moved) select(selected === m ? null : m);
    else if (hovered === m) showTip(m);
  }
  gNodes.addEventListener("pointerup", endDrag);
  gNodes.addEventListener("pointercancel", endDrag);
  svg.addEventListener("click", function (e) {
    if (e.target === svg) select(null);                     // a click on empty space clears
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && selected) select(null);
  });
  window.addEventListener("hashchange", fromHash);

  if (window.ResizeObserver) new ResizeObserver(resize).observe(stage);
  else window.addEventListener("resize", resize);
  resize();
  fromHash();
})();
