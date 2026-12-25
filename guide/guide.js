"use strict";

const pages = {
  overview: ["ภาพรวม", "Overview", "home"],
  cases: ["กรณีใช้งาน", "Use cases", "book"],
  install: ["ติดตั้งแบบ Global", "Global installation", "install"],
  manager: ["Persona Swarm Manager", "Persona Swarm Manager", "desktop"],
  project: ["ประเมินโปรเจกต์จริง", "Your project", "folder"],
  demo: ["ลองเดโม", "Try the demo", "rocket"],
  personas: ["Persona และโจทย์", "Personas and tasks", "users"],
  modes: ["โหมดการประเมิน", "Evaluation modes", "settings"],
  reports: ["อ่านผลประเมิน", "Reading reports", "chart"],
  retest: ["ทดสอบซ้ำ", "Retesting", "refresh"],
  impact: ["วัดผลหลังปรับปรุง", "Measuring impact", "trend"],
  commands: ["คำสั่งทั้งหมด", "Commands", "terminal"],
  help: ["แก้ปัญหา", "Troubleshooting", "help"],
};
const groups = [
  ["เริ่มต้น", "Getting started", ["overview", "cases", "install", "manager", "project", "demo"]],
  ["การประเมิน", "Evaluation", ["personas", "modes", "reports", "retest", "impact"]],
  ["อ้างอิง", "Reference", ["commands", "help"]],
];
const chapters = {
  cases: { th: caseGuide("th"), en: caseGuide("en") },
  manager: { th: managerGuide("th"), en: managerGuide("en") },
  ...startChapters, ...validationChapters, ...referenceChapters
};
const steps = [
  [
    ["ติดตั้งแบบ Global ครั้งเดียว", "Install globally once"],
    ["รันใน Terminal ครั้งเดียวต่อบัญชีผู้ใช้บนเครื่องนี้ โปรเจกต์ถัดไปเริ่มที่ขั้นที่ 2", "Run this in a terminal once per user account on this computer. For each new project, start at step 2."],
    globalInstall, "install"
  ],
  [
    ["ตรวจความพร้อมแล้วตั้งค่าโปรเจกต์", "Check readiness and set up your project"],
    ["เปิดโฟลเดอร์ผลิตภัณฑ์ใน Codex แล้วส่ง `$persona-swarm doctor` ให้ตรวจ Python ก่อน ถ้าขึ้น `ok: true` และ `needs_init` ให้ส่งคำสั่งนี้", "Open your product folder in Codex and send `$persona-swarm doctor` to check Python. When you see `ok: true` and `needs_init`, send this prompt."],
    "$persona-swarm init", "project"
  ],
  [
    ["ดูแผนก่อนประเมินจริง", "Preview your first evaluation"],
    ["เขียนโจทย์ใน `.persona-swarm/product.md` เตรียมหลักฐานที่ลบข้อมูลส่วนตัวแล้ว ส่งคำสั่งนี้ใน Codex แล้วเอา `--preview` ออกเมื่อพร้อม", "Write the task in `.persona-swarm/product.md` and prepare de-identified evidence. Send this prompt to Codex and remove `--preview` when ready."],
    () => quickReview(lang) + " --preview", "project/3"
  ]
];
const paths = {
  desktop: "M5 3h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2ZM12 17v4m-4 0h8",
  book: "M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15",
  folder: "M2 6a2 2 0 0 1 2-2h5l3 3h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2zM2 10h20",
  home: "M3 10 12 2l9 8v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z",
  install: "M12 3v12m-5-5 5 5 5-5M3 15v5a1 1 0 0 0 1 1h16a1 1 0 0 0 1-1v-5",
  rocket: "M7 13c4-8 9-11 15-11 0 6-3 11-11 15l-4-4zm5-7c-5 0-7 2-9 6l5-1m10 1c0 5-2 7-6 9l1-5M6 16c-2 0-3 2-4 6 4-1 6-2 6-4M17.4 7.9a1.45 1.45 0 1 1-2.9 0 1.45 1.45 0 0 1 2.9 0",
  users: "M15 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M12.5 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0m4-4a4 4 0 0 1 0 8m1.5 3a5 5 0 0 1 4 5v2",
  settings: "M2 7h11m6 0h3M2 17h4m6 0h10M19 7a3 3 0 1 1-6 0 3 3 0 0 1 6 0m-7 10a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
  chart: "M4 21v-6m5.3 6V9m5.4 12V5M20 21V2",
  refresh: "M21 4v6h-6M3 20v-6h6m12-4a9.2 9.2 0 0 0-17-3m-1 7a9.2 9.2 0 0 0 17 3",
  trend: "M2 18 9 11l4 4 9-10m-7 0h7v7",
  terminal: "m4 5 7 7-7 7m9 0h8",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0M5 5l4 4m6 6 4 4M5 19l4-4m6-6 4-4",
  search: "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l6 6",
  globe: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M2 12h20M12 2c-6 6-6 14 0 20 6-6 6-14 0-20Z",
  external: "M5 19 19 5m-11 0h11v11",
  right: "M3 12h18m-7-7 7 7-7 7", left: "M21 12H3m7 7-7-7 7-7",
  copy: "M8 10a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2zM15 4a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2",
  menu: "M3 6h18M3 12h18M3 18h18", close: "M5 5l14 14M19 5 5 19",
  check: "M4 12l5 5L20 6", info: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0m-10-1v5m0-9v.2"
};

const $ = selector => document.querySelector(selector);
const icon = key => `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[key]}"/></svg>`;
const escapeHTML = value => value.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
const prose = value => escapeHTML(value).replace(/`([^`]+)`/g, "<code>$1</code>");
const ids = Object.keys(pages);
const nav = $("nav");
const main = $("main");
const finder = $("#finder");
const drawer = $("#drawer");
const query = $("#query");
const mobile = matchMedia("(max-width: 940px)");
const preferenceKey = "persona-swarm:guide-language";

function initialLanguage() {
  const requested = new URL(location.href).searchParams.get("lang");
  if (["en", "th"].includes(requested)) return requested;
  try {
    const saved = localStorage.getItem(preferenceKey);
    if (["en", "th"].includes(saved)) return saved;
  } catch { /* Storage is optional. */ }
  return navigator.language.startsWith("th") ? "th" : "en";
}

let lang = initialLanguage();
const t = (th, en) => lang === "th" ? th : en;
const title = id => t(...pages[id]);

function snippet(text, label = "") {
  const copy = t("คัดลอก", "Copy");
  return `<div class="snippet">${label ? `<div class="label">${escapeHTML(label)}</div>` : ""}
    <div class="code-row"><pre${text.startsWith("npx ") ? ' class="shell"' : ""}><code>${escapeHTML(text)}</code></pre>
    <button class="copy" aria-label="${copy}" title="${copy}">${icon("copy")}</button></div></div>`;
}

function note(label, text) {
  return `<div class="notice">${icon("info")}<div><strong>${prose(label)}</strong><p>${prose(text)}</p></div></div>`;
}

function overview() {
  return `<div class="hero">
    <div class="intro">
      <h1>Persona <span>Swarm</span></h1>
      <p>${t("ใช้ AI จำลองผู้ใช้หลายบทบาทเพื่อประเมินผลิตภัณฑ์ ติดตั้งครั้งเดียว ใช้ได้ทุกโปรเจกต์โดยไม่ต้องดาวน์โหลดซอร์สโค้ดเอง", "Review your product with independent AI personas. Install once and use the skill across projects without cloning the repository.")}</p>
      <div class="actions">
        <a href="#cases">${t("ดูกรณีใช้งาน", "Use cases")} ${icon("right")}</a>
        <a href="#install">${icon("install")} ${t("ติดตั้งสกิล", "Install skill")}</a>
      </div>
    </div>
    <div class="art"><img src="assets/persona-swarm.jpg" width="1774" height="887" alt=""></div>
  </div>
  <div class="routes">${["project", "demo", "retest"].map(id => `<a href="#${id}">${icon(pages[id][2])} ${title(id)}</a>`).join("")}</div>
  <section class="quick"><h2>${t("เริ่มใช้กับโปรเจกต์จริง", "Start with your own project")}</h2>
    <p class="choice">${t("สกิลใช้ Python ตรวจคำตอบและคำนวณคะแนน", "The skill uses Python to validate responses and calculate scores.")} <a href="#manager">${t("ดูทางเลือกและสถานะ Manager", "Compare setup options and see Manager status")} ${icon("right")}</a></p>
    <ol>${steps.map(([heading, text, command, id]) => `<li>
      <h3><a href="#${id}">${t(...heading)} ${icon("right")}</a></h3>
      <p>${prose(t(...text))}</p>${snippet(typeof command === "function" ? command() : command)}</li>`).join("")}</ol>
    <a class="related" href="#commands">${icon("terminal")} ${t("ดูคำสั่งทั้งหมด", "All commands")}</a>
    ${note(t("นำผลไปใช้อย่างไร", "What to do with the results"), t("ใช้ข้อสังเกตของ AI ตั้งสมมติฐาน ตรวจหลักฐานทีละข้อ แล้วทดสอบกับผู้ใช้จริงก่อนสรุปผล", "Use AI observations to form hypotheses. Check the evidence for each finding, then test it with real people before drawing conclusions."))}
  </section>`;
}

function chapter(id) {
  let section = 0;
  return `<article><h1>${title(id)}</h1>` + chapters[id][lang].map(([type, a, b, c]) => {
    switch (type) {
      case "lead": return `<p class="lead">${prose(a)}</p>`;
      case "picker": return `<div class="picker">${useCases.map((item, i) =>
        `<a href="#cases/${i+1}"><span><small>${t(...item.audience)}</small>${t(...item.title)}</span>${icon("right")}</a>`
      ).join("")}</div>`;
      case "facts": return `<dl>${a.map(([label, value]) =>
        `<div><dt>${prose(label)}</dt><dd>${prose(value)}</dd></div>`
      ).join("")}</dl>`;
      case "p": return `<p>${prose(a)}</p>`;
      case "h2": return `<h2 id="${id}/${++section}"><a href="#${id}/${section}">${prose(a)}</a></h2>`;
      case "code": return snippet(b, a);
      case "setup": return `<details><summary>${prose(a)}</summary><p>${prose(c)}</p>${b.map(([label, text]) => snippet(text, label)).join("")}</details>`;
      case "note": return note(a, b);
      case "list": return `<ul>${a.map(item => `<li>${prose(item)}</li>`).join("")}</ul>`;
      case "table": return `<div class="table"><table><thead><tr>${a.map(col => `<th scope="col">${prose(col)}</th>`).join("")}</tr></thead>
        <tbody>${b.map(row => `<tr>${row.map(cell => `<td>${prose(cell)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
      case "commands": return a.map(([cmd, desc]) => `<p>${prose(desc)}</p>${snippet(cmd)}`).join("");
      case "image": return `<figure><a href="assets/${a}" target="_blank" rel="noopener"><img src="assets/${a}" alt="${escapeHTML(b)}"></a><figcaption>${prose(b)}</figcaption></figure>`;
      case "link": {
        const external = b.startsWith("https://");
        return `<a class="related" href="${escapeHTML(b)}"${external ? ' target="_blank" rel="noopener noreferrer"' : ""}>${prose(a)} ${icon(external ? "external" : "right")}</a>`;
      }
      default: throw Error(`Unsupported block ${type}`);
    }
  }).join("") + "</article>";
}

function footer(id) {
  // Optional chapters should never interrupt the standard npx-to-project path.
  const optional = { demo: ["overview", "demo", "reports"], manager: ["install", "manager", "project"] };
  const order = optional[id] || ids.filter(key => !(key in optional));
  const i = order.indexOf(id);
  return `<footer>${i ? `<a href="#${order[i-1]}">${icon("left")} ${title(order[i-1])}</a>` : ""}
    ${i + 1 < order.length ? `<a class="next" href="#${order[i+1]}">${title(order[i+1])} ${icon("right")}</a>` : ""}
    <small>${id === "manager" ? t("Manager · v0.8.0 อยู่ระหว่างพัฒนา", "Manager · v0.8.0 in development") : "Persona Swarm · v0.7.2"}</small></footer>`;
}

function render() {
  if (/^#first-run(\/|$)/.test(location.hash)) {
    history.replaceState(null, "", location.hash.replace("#first-run", "#demo"));
  }
  const [route, section] = location.hash.slice(1).split("/");
  const id = ids.includes(route) ? route : "overview";
  document.documentElement.lang = lang;
  document.title = `${title(id)} · Persona Swarm Docs`;
  $(".skip").textContent = t("ข้ามไปยังเนื้อหา", "Skip to content");
  const search = t("ค้นหาคู่มือ", "Search the guide");
  const shortcut = /Mac|iPhone|iPad/.test(navigator.platform) ? "⌘ K" : "Ctrl K";
  $("#search").innerHTML = `${icon("search")}<span>${search}…</span><kbd>${shortcut}</kbd>`;
  $("#search").setAttribute("aria-label", search);
  $("#finder-title").innerHTML = `${icon("search")}<span class="sr">${search}</span>`;
  query.placeholder = t("ค้นหาหัวข้อหรือคำสั่ง…", "Search topics or commands…");
  $("#menu").setAttribute("aria-label", t("เปิดเมนู", "Open menu"));
  $("#menu").innerHTML = icon("menu");
  for (const button of document.querySelectorAll("[data-close]")) {
    button.innerHTML = icon("close");
    button.setAttribute("aria-label", t("ปิด", "Close"));
  }
  for (const button of document.querySelectorAll("[data-lang]")) {
    button.setAttribute("aria-pressed", String(button.dataset.lang === lang));
  }
  nav.setAttribute("aria-label", t("สารบัญ", "Contents"));
  nav.innerHTML = groups.map(([th, en, members]) => `<div class="group"><strong>${t(th, en)}</strong>
    ${members.map(key => `<a href="#${key}" ${key === id ? 'aria-current="page"' : ""}>${icon(pages[key][2])}${key === "manager" ? `Manager <small>${t("กำลังพัฒนา", "In dev")}</small>` : title(key)}</a>`).join("")}</div>`).join("");
  main.innerHTML = (id === "overview" ? overview() : chapter(id)) + footer(id);
  window.scrollTo(0, 0);
  if (section) document.getElementById(`${id}/${section}`)?.scrollIntoView();
  if (!mobile.matches) {
    const current = nav.querySelector("[aria-current]");
    if (current.offsetTop + current.clientHeight > nav.clientHeight + nav.scrollTop || current.offsetTop < nav.scrollTop) {
      nav.scrollTop = current.offsetTop - nav.clientHeight / 2;
    }
  }
}

function changeLanguage(next) {
  const position = [...main.querySelectorAll("h2[id]")].filter(h => h.getBoundingClientRect().top < 110).pop();
  const url = new URL(location.href);
  lang = next;
  url.searchParams.set("lang", lang);
  try { localStorage.setItem(preferenceKey, lang); } catch { /* Use the URL alone. */ }
  history.replaceState(null, "", url);
  const y = window.scrollY;
  render();
  if (position) document.getElementById(position.id)?.scrollIntoView();
  else window.scrollTo(0, y);
}


// A translated section shares its chapter and heading number with the original.
function searchIndex() {
  const items = [];
  for (const id of ids) {
    const entries = [{ hash: id, labels: {}, words: pages[id].slice(0, 2) }];
    for (const language of ["th", "en"]) {
      let n = 0;
      for (const [kind, ...content] of chapters[id]?.[language] || []) {
        if (kind === "h2") {
          n++;
          entries[n] ??= { hash: `${id}/${n}`, labels: {}, words: [] };
          entries[n].labels[language] = content[0];
        }
        entries[n].words.push(...content.flat(Infinity));
      }
    }
    for (const entry of entries) {
      items.push({ id, ...entry, words: entry.words.join(" ").toLowerCase() });
    }
  }
  return items;
}
const index = searchIndex();

function searchGuide() {
  const key = query.value.toLowerCase().trim();
  const matches = index.filter(item => key ? item.words.includes(key) : item.hash === item.id);
  const rank = item => {
    const labels = item.hash === item.id ? pages[item.id].slice(0, 2) : Object.values(item.labels);
    if (labels.some(label => label.toLowerCase() === key)) return 0;
    return labels.some(label => label.toLowerCase().includes(key)) ? 1 : 2;
  };
  matches.sort((a, b) => rank(a) - rank(b));
  $("#results").innerHTML = matches.map(({ id, labels, hash }) =>
    `<a href="#${hash}">${icon(pages[id][2])}<span>${labels[lang] ? `<small>${title(id)}</small>${prose(labels[lang])}` : title(id)}</span>${icon("right")}</a>`
  ).join("") || `<p>${t("ไม่พบหัวข้อ ลองค้นด้วยคำสั้น ๆ เช่น quick", "No results. Try a shorter term, such as quick.")}</p>`;
  $("#results").scrollTop = 0;
}

function openSearch() {
  drawer.close();
  query.value = "";
  searchGuide();
  finder.showModal();
  query.focus();
}

let toastTimer;
async function copyCode(button) {
  const code = button.parentElement.querySelector("code");
  const toast = $(".toast");
  try {
    await navigator.clipboard.writeText(code.textContent);
    toast.textContent = t("คัดลอกแล้ว", "Copied");
    button.innerHTML = icon("check");
    setTimeout(() => button.innerHTML = icon("copy"), 1750);
  } catch {
    const range = document.createRange();
    range.selectNodeContents(code);
    window.getSelection().removeAllRanges();
    window.getSelection().addRange(range);
    toast.textContent = t("เลือกข้อความแล้ว กด Ctrl+C หรือ ⌘C", "Text selected. Press Ctrl+C or ⌘C.");
  }
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.textContent = "", 2400);
}

function positionNav() {
  drawer.close();
  (mobile.matches ? drawer : $("aside")).append(nav);
}
$(".languages").insertAdjacentHTML("beforebegin", icon("globe"));
$(".github").insertAdjacentHTML("beforeend", icon("external"));
mobile.addEventListener("change", positionNav);
$("#menu").onclick = () => drawer.showModal();
$("#search").onclick = openSearch;
query.oninput = searchGuide;
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    if (finder.open) finder.close();
    else openSearch();
  } else if (finder.open) {
    const links = [...$("#results").querySelectorAll("a")];
    if (event.key === "Enter" && event.target === query) links[0]?.click();
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const i = links.indexOf(document.activeElement);
      const next = event.key === "ArrowDown" ? i + 1 : i - 1;
      (links[next] ?? query).focus();
    }
  }
});
document.addEventListener("click", event => {
  const el = event.target.closest("a,button,dialog");
  if (!el) return;
  if (el.matches("dialog")) {
    if (event.target === el) el.close();
  } else if (el.matches("[data-close]")) el.closest("dialog").close();
  else if (el.matches("[data-lang]")) changeLanguage(el.dataset.lang);
  else if (el.matches(".copy")) copyCode(el);
  else if (el.matches(".skip")) {
    event.preventDefault();
    main.focus();
    window.scrollTo(0, 0);
  } else if (el.matches('a[href^="#"]') && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
    event.preventDefault();
    el.closest("dialog")?.close();
    if (location.hash === el.hash) render();
    else location.hash = el.hash;
    main.focus({ preventScroll: true });
  }
});
window.addEventListener("hashchange", render);
positionNav();
render();
