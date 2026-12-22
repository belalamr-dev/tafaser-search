// Theme, sticky bar, reading progress, typing placeholder, query pipeline and card reveal
const root = document.documentElement;
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const system = matchMedia("(prefers-color-scheme: dark)");
let choice = "default"; try { choice = localStorage.theme || choice; } catch {}
const resolve = () => choice === "default" ? (system.matches ? "dark" : "light") : choice;
root.dataset.theme = resolve();

const add = (tag, cls, parent = document.body) => { const e = document.createElement(tag); e.className = cls; parent.append(e); return e; };

addEventListener("DOMContentLoaded", () => {
  // theme dropdown; a new theme spreads out from it as a circle
  const menu = add("select", "theme");
  menu.setAttribute("aria-label", "المظهر");
  for (const [value, name] of [["default", "تلقائي"], ["dark", "داكن"], ["light", "فاتح"]]) menu.add(new Option(name, value));
  menu.value = choice;
  const apply = () => {
    const next = resolve();
    if (next === root.dataset.theme) return;
    const swap = () => root.dataset.theme = next;
    if (calm || !document.startViewTransition) return swap();
    const r = menu.getBoundingClientRect();
    root.style.setProperty("--cx", r.x + r.width / 2 + "px");
    root.style.setProperty("--cy", r.y + r.height / 2 + "px");
    root.classList.add("theming");
    document.startViewTransition(swap).finished.finally(() => root.classList.remove("theming"));
  };
  menu.onchange = () => { choice = menu.value; try { localStorage.theme = choice; } catch {} apply(); };
  system.addEventListener("change", apply);

  // sticky search bar + reading progress
  const bar = document.querySelector(".bar"), progress = add("div", "progress");
  progress.style.width = 0;
  addEventListener("scroll", () => {
    bar.classList.toggle("stuck", bar.getBoundingClientRect().top <= 10 && scrollY > 40);
    progress.style.width = document.querySelector(".text") ? 100 * scrollY / Math.max(1, root.scrollHeight - innerHeight) + "%" : 0;
  }, { passive: true });

  // typing placeholder on the home page
  const input = document.querySelector("input[name=q]");
  if (!calm) {
    const examples = ["الصيام في رمضان", "بر الوالدين", "آية الكرسي", "أصحاب الكهف"];
    let e = 0, n = 0, step = 1;
    (function type() {
      let wait = step > 0 ? 90 : 40;
      if (document.body.classList.contains("home")) {
        input.placeholder = examples[e].slice(0, n) || " ";
        if (n === examples[e].length && step > 0) { step = -1; wait = 1400; }
        else if (n === 0 && step < 0) { step = 1; e = (e + 1) % examples.length; }
        n += step;
      } else input.placeholder = "ابحث في التفاسير";
      setTimeout(type, wait);
    })();
  }
});

// query pipeline: original word, then its stem or struck out as a stop word
function playPipeline() {
  if (calm) return;
  document.querySelectorAll(".chips b").forEach((chip, i) => {
    const span = chip.querySelector("span"), { word, stem } = chip.dataset;
    span.textContent = word;
    chip.classList.remove("stop");
    setTimeout(() => {
      if (!stem) return chip.classList.add("stop");
      span.textContent = stem;
      chip.classList.add("flip");
    }, 800 + i * 150);
  });
}

// results: rise in on scroll, count the score up, spotlight
const count = el => {
  const end = +el.dataset.count, start = performance.now();
  (function tick(now) {
    const p = Math.min(1, Math.max(0, now - start) / 800);
    el.textContent = (end * p).toFixed(3);
    if (p < 1) requestAnimationFrame(tick);
  })(start);
};
let seen;
function reveal() {
  seen?.disconnect();
  seen = new IntersectionObserver(entries => entries.filter(x => x.isIntersecting).forEach((x, i) => {
    seen.unobserve(x.target);
    setTimeout(() => {
      x.target.classList.remove("wait");
      x.target.querySelectorAll("[data-count]").forEach(count);
    }, i * 90);
  }));
  document.querySelectorAll("article").forEach(card => {
    card.onpointermove = e => {
      const r = card.getBoundingClientRect();
      card.style.setProperty("--x", e.clientX - r.x + "px");
      card.style.setProperty("--y", e.clientY - r.y + "px");
    };
    if (!calm && !card.querySelector(".text")) { card.classList.add("wait"); seen.observe(card); }
  });
}
