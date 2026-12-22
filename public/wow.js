// Background lines, rank movement, term tracing, score rings, relevance rail, match map, keyboard
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const behavior = calm ? "auto" : "smooth";
const go = el => el.scrollIntoView({ behavior, block: "center" });
const cardList = () => $$("article[data-id]");
let lastRanks, marks = [], at = -1, hud, pick = -1, frame, spy;

// 1. animated background
const bg = add("div", "bg");
for (const y of [10, 30, 50, 70, 90]) add("i", "", bg).style.setProperty("--y", y + "%");

// run after every view is drawn; `now` = {q, mode} on a results view
function enhance(now) {
  $$(".rail,.map,.hud,.cursor").forEach(e => e.remove());
  spy?.disconnect();
  marks = []; at = -1; pick = -1; frame = hud = null;
  const cards = cardList();

  // 3. switching model re-ranks on screen: cards glide from their old place
  if (now && cards.length) {
    const tops = cards.map(c => c.offsetTop), ids = cards.map(c => c.dataset.id), old = lastRanks;
    if (old && old.q === now.q && old.mode !== now.mode) cards.forEach((card, i) => {
      const was = old.ids.indexOf(ids[i]), diff = was - i;
      const tag = add("span", "move " + (was < 0 || diff > 0 ? "up" : diff < 0 ? "down" : ""), card.querySelector("h2"));
      tag.textContent = was < 0 ? "جديد" : diff > 0 ? "▲ " + diff : diff < 0 ? "▼ " + -diff : "ثابت";
      card.classList.remove("wait");
      card.querySelectorAll("[data-count]").forEach(count);
      seen.unobserve(card);
      if (!calm) card.animate([{ transform: `translateY(${was < 0 ? 80 : (tops[was] ?? tops[i]) - tops[i]}px)`, opacity: was < 0 ? 0 : 1 }, { transform: "none", opacity: 1 }], { duration: 900, delay: i * 40, easing: "cubic-bezier(.2,.8,.2,1)", fill: "backwards" });
    });
    lastRanks = { ...now, ids };
  }

  // 4 + 5. one colour per term; hover or tap a term to trace it everywhere
  const colors = ["#a34a00", "#2f6fed", "#0f9d74", "#9c36b5", "#c2255c"];
  const chips = $$(".chips b").filter(b => b.dataset.stem);
  const tone = Object.fromEntries(chips.map((b, i) => [b.dataset.stem, colors[i % colors.length]]));
  $$(".stack i").forEach(s => { if (tone[s.title]) s.style.background = tone[s.title]; });
  $$("mark[data-t]").forEach(m => m.style.setProperty("--tc", tone[m.dataset.t] || colors[0]));
  const trace = term => {
    $$("mark[data-t]").forEach(m => m.classList.toggle("lit", m.dataset.t === term));
    $$(".stack i").forEach(s => s.classList.toggle("off", !!term && s.title !== term));
    cards.forEach(c => c.classList.toggle("dim", !!term && !c.querySelector(`mark[data-t="${CSS.escape(term)}"],.stack i[title="${CSS.escape(term)}"]`)));
  };
  chips.forEach(b => {
    b.style.setProperty("--tc", tone[b.dataset.stem]); b.tabIndex = 0;
    b.onpointerenter = b.onfocus = () => trace(b.dataset.stem);
    b.onpointerleave = b.onblur = () => trace("");
  });

  // 10. score ring relative to the best result
  cards.forEach(c => {
    const meter = c.querySelector(".meter i"), sum = c.querySelector("summary");
    if (!meter || !sum) return;
    const ring = document.createElement("span"); ring.className = "ring"; sum.prepend(ring);
    ring.style.setProperty("--p", meter.style.width);
  });

  // 6. relevance rail: the shape of the ranking, click to jump
  if (cards.length > 2) {
    const rail = add("nav", "rail");
    const ticks = cards.map((c, i) => {
      const b = add("button", "", rail);
      b.style.width = 8 + .3 * parseFloat(c.querySelector(".meter i")?.style.width || 60) + "px";
      b.title = c.querySelector("h2 a").textContent; b.setAttribute("aria-label", "النتيجة " + (i + 1));
      b.onclick = () => go(c);
      return b;
    });
    spy = new IntersectionObserver(es => es.forEach(e => ticks[cards.indexOf(e.target)].classList.toggle("on", e.isIntersecting)), { threshold: .6 });
    cards.forEach(c => spy.observe(c));
  }

  // 8. document page: map of every match, N and P to walk through them
  marks = $$(".text mark");
  if (marks.length) {
    hud = add("div", "hud");
    hud.textContent = `${marks.length} مطابقة (اضغط N)`;
    const map = add("div", "map");
    marks.forEach((m, i) => {
      const b = add("button", "", map);
      b.style.top = 100 * (m.getBoundingClientRect().top + scrollY) / document.documentElement.scrollHeight + "%";
      b.setAttribute("aria-label", "المطابقة " + (i + 1)); b.onclick = () => jump(i);
    });
  }
}

function jump(i) {
  marks[at]?.classList.remove("now");
  at = (i + marks.length) % marks.length;
  marks[at].classList.add("now"); go(marks[at]);
  hud.textContent = `المطابقة ${at + 1} من ${marks.length} (N التالية، P السابقة)`;
}

// 2 + 7. keyboard: / to search, J and K move a springy frame, Enter opens
addEventListener("keydown", e => {
  if (e.ctrlKey || e.metaKey || e.altKey || e.target.matches("input,textarea,select")) return;
  const cards = cardList(), input = document.querySelector("input[name=q]");
  if (e.key === "/" && !input.closest("form").hidden) { e.preventDefault(); input.select(); }
  else if (marks.length && (e.code === "KeyN" || e.code === "KeyP")) jump(at + (e.code === "KeyN" ? 1 : at < 0 ? 0 : -1));
  else if (cards.length && (e.code === "KeyJ" || e.code === "KeyK")) {
    pick = Math.max(0, Math.min(cards.length - 1, pick + (e.code === "KeyJ" ? 1 : -1)));
    const c = cards[pick]; c.classList.remove("wait");
    c.querySelectorAll("[data-count]").forEach(count);
    frame ||= add("div", "cursor");
    Object.assign(frame.style, { left: c.offsetLeft - 6 + "px", top: c.offsetTop - 6 + "px", width: c.offsetWidth + 12 + "px", height: c.offsetHeight + 12 + "px" });
    go(c); c.querySelector("h2 a").focus({ preventScroll: true });
  }
});
