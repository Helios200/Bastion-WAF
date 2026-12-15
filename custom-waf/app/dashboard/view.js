"use strict";

const $ = id => document.getElementById(id);
const number = value => value.toLocaleString("en-US", { maximumFractionDigits: 1 });
const date = (event, year = false) => new Date(event.time).toLocaleDateString("en-GB", {
  day: "numeric", month: "short", year: year ? "numeric" : undefined, timeZone: "UTC"
});
const time = event => event.time.slice(11, 19);
const colors = ["#ff795f", "#a69bff", "#65d2ba", "#f4b965", "#73b5ff", "#e697c9"];
const svgNS = "http://www.w3.org/2000/svg";

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function icon(name) {
  const svg = document.createElementNS(svgNS, "svg");
  const use = document.createElementNS(svgNS, "use");
  use.setAttribute("href", "#" + name);
  svg.append(use);
  svg.classList.add("icon");
  svg.setAttribute("aria-hidden", "true");
  return svg;
}

function stats(id, values) {
  $(id).replaceChildren(...values.map(([symbol, label, value]) => {
    const card = el("article");
    card.append(icon(symbol), el("h3", label), el("strong", value));
    return card;
  }));
}

function distribution({ categories, rules }) {
  const enabled = categories.reduce((sum, [, count]) => sum + count, 0);
  $("enabled").textContent = number(enabled);
  $("ring").replaceChildren();
  $("legend").replaceChildren();
  let offset = 0;
  categories.forEach(([label, count], index) => {
    const share = count / enabled * 100;
    const color = colors[index % colors.length];
    const circle = document.createElementNS(svgNS, "circle");
    const attrs = {
      cx: 60, cy: 60, r: 51, fill: "none", stroke: color, "stroke-width": 13, pathLength: 100,
      "stroke-dasharray": Math.max(share * .8, share - .8) + " 100", "stroke-dashoffset": -offset
    };
    for (const [attr, value] of Object.entries(attrs)) circle.setAttribute(attr, value);
    $("ring").append(circle);
    offset += share;
    const item = el("li");
    const marker = el("i");
    marker.style.backgroundColor = color;
    item.append(marker, el("span", label), el("strong", number(count)));
    $("legend").append(item);
  });
  if (enabled < rules) $("legend").append(el("li", number(rules - enabled) + " disabled"));
  if (!rules) $("legend").append(el("li", "No rules loaded"));
}

const empty = message => el("p", message, "empty");

function chart(events, threshold) {
  // One bar per event in log order, not a continuous time axis.
  const subset = events.slice(0, 10).reverse();
  $("threshold").textContent = "Threshold " + number(threshold);
  if (!subset.length) {
    $("activity").replaceChildren(empty("No scores available"));
    return;
  }
  const peak = Math.max(1, threshold, ...subset.map(e => e.score));
  const ceiling = Math.ceil(peak * 1.15 / 4) * 4;
  const plot = el("div", null, "plot");
  for (let i = 0; i <= 4; i++) {
    const gridline = el("div", null, "gridline");
    gridline.style.bottom = i * 25 + "%";
    gridline.append(el("span", number(ceiling * i / 4)));
    plot.append(gridline);
  }
  const limit = el("div", null, "limit");
  limit.style.bottom = threshold / ceiling * 100 + "%";
  plot.append(limit);
  subset.forEach((event, index) => {
    const slot = el("div", null, "barSlot");
    const bar = el("button");
    bar.style.height = event.score / ceiling * 100 + "%";
    bar.title = "Open event · " + date(event, true) + " " + time(event) + " UTC · Score " + event.score;
    bar.setAttribute("aria-label", bar.title);
    bar.append(el("strong", number(event.score)));
    bar.addEventListener("click", () => openEvent(subset.length - 1 - index));
    const tick = el("span");
    if (subset.length <= 5 || index % 2 === 0) tick.append(el("b", date(event)), time(event));
    slot.append(bar, tick);
    plot.append(slot);
  });
  $("activity").replaceChildren(plot);
}

function eventRow(event) {
  const row = el("details");
  row.dataset.event = event.ref || event.time;
  const summary = el("summary", null, "row");
  const stamp = el("time", date(event) + "  " + time(event));
  stamp.dateTime = event.time;
  const request = el("span", null, "request");
  request.append(el("b", event.method), el("span", event.path));
  const categories = [...new Set(event.matches.map(m => m.category))];
  summary.append(
    stamp, request, el("span", categories.join(", ") || "—", "category"),
    el("span", event.matches.map(m => m.id).join(", ") || "—", "ids"),
    el("span", number(event.score), "score"), icon("down")
  );
  const detail = el("div", null, "detail");
  const list = el("ul", null, "ruleList");
  for (const m of event.matches) list.append(el("li", m.id + " · " + m.category + " · +" + m.score));
  detail.append(
    el("p", date(event, true) + " " + time(event) + " UTC · " + event.network + " · " + event.ref),
    list
  );
  row.append(summary, detail);
  return row;
}

let data;
let filtered = [];

function openEvent(index) {
  if (!data.events?.[index]) return;
  if ($("overview").hidden) $("overviewTab").click();
  $("query").value = "";
  $("filter").value = "";
  renderRows();
  const target = $("events").children[index];
  target.open = true;
  target.querySelector("summary").focus({ preventScroll: true });
  target.scrollIntoView({ block: "center" });
}

function openLinkedEvent() {
  if (location.hash === "#latest") openEvent(0);
}

function renderRows() {
  const events = data.events || [];
  const search = $("query").value.trim().toLowerCase();
  const rule = $("filter").value;
  filtered = events.filter(e => {
    if (rule && !e.matches.some(m => m.id === rule)) return false;
    const fields = [e.ref, e.network, e.path, e.method, date(e, true), time(e), ...e.matches.flatMap(m => [m.id, m.category])];
    return !search || fields.some(f => f.toLowerCase().includes(search));
  });
  const list = $("events");
  const expanded = new Set(Array.from(list.querySelectorAll("details[open]"), node => node.dataset.event));
  const focused = document.activeElement.closest("details")?.dataset.event;
  const rows = filtered.map(eventRow);
  for (const row of rows) row.open = expanded.has(row.dataset.event);
  list.replaceChildren(...rows);
  if (focused) rows.find(row => row.dataset.event === focused)?.querySelector("summary").focus({ preventScroll: true });
  if (!filtered.length) {
    list.append(empty(events.length ? "No events match these filters." : "No blocked events available."));
  }
  $("download").disabled = !filtered.length;
  $("matches").textContent = filtered.length === events.length ? number(events.length) : filtered.length + " / " + events.length;
}

function renderOverview() {
  const events = data.events || [];
  const matches = events.flatMap(e => e.matches);
  const ids = [...new Set(matches.map(m => m.id))].sort();
  const range = events.length ? date(events.at(-1), true) + " – " + date(events[0], true) + " UTC" : "No events yet";
  $("period").textContent = data.events === null ? "Event log unavailable" : "Recent log · " + range;
  stats("overviewStats", [
    ["shield", "Logged blocks", number(events.length)],
    ["layers", "Rule matches", number(matches.length)],
    ["target", "Distinct rules", number(ids.length)],
    ["pulse", "Peak score", events.length ? number(Math.max(...events.map(e => e.score))) : "—"]
  ]);
  chart(events, data.threshold);
  const current = $("filter").value;
  $("filter").replaceChildren(new Option("All rules", ""), ...ids.map(id => new Option(id, id)));
  if (ids.includes(current)) $("filter").value = current;
  renderRows();
}

function renderSession({ allowed, blocked, limited, rules }) {
  const total = allowed + blocked;
  const fraction = total ? 100 * blocked / total : 0;
  stats("sessionStats", [
    ["layers", "Total outcomes", number(total)], ["shield", "Blocked", number(blocked)],
    ["target", "Allowed", number(allowed)], ["pulse", "Block rate", number(fraction) + "%"]
  ]);
  function counter(name, amount) {
    const item = el("p", name, "counter");
    item.append(el("strong", number(amount)));
    return item;
  }
  const split = el("div", null, "split");
  const bar = el("div");
  bar.style.width = (100 - fraction) + "%";
  split.append(bar);
  $("traffic").replaceChildren(
    total ? split : empty("No requests in this session."),
    counter("Allowed", allowed), counter("Blocked", blocked), counter("Of which rate limited", limited)
  );
  $("topRules").replaceChildren(...rules.map(([id, hits]) => counter(id, hits)));
  if (!rules.length) $("topRules").append(empty("No rule matches in this session."));
}

function render(next) {
  const prev = data;
  data = next;
  $("mode").textContent = next.mode === "blocking" ? "Blocking mode" : "Detection only";
  if (prev?.rules !== next.rules || JSON.stringify(prev?.categories) !== JSON.stringify(next.categories)) distribution(next);
  if (prev?.threshold !== next.threshold || JSON.stringify(prev?.events) !== JSON.stringify(next.events)) renderOverview();
  if (JSON.stringify(prev?.session) !== JSON.stringify(next.session)) renderSession(next.session);
}

for (const id of ["overview", "session"]) {
  $(id + "Tab").addEventListener("click", () => {
    for (const view of ["overview", "session"]) {
      $(view).hidden = view !== id;
      $(view + "Tab").setAttribute("aria-pressed", String(view === id));
    }
  });
}

$("query").addEventListener("input", renderRows);
$("filter").addEventListener("change", renderRows);

$("download").addEventListener("click", () => {
  function cell(raw) {
    const value = String(raw).replace(/[\r\n\t]/g, " ");
    // Keep paths and other untrusted values as literal spreadsheet text.
    return '"' + (/^\s*[=+\-@]/.test(value) ? "'" : "") + value.replaceAll('"', '""') + '"';
  }
  const lines = [
    ["UTC", "Incident", "Network", "Method", "Path", "Rule IDs", "Score"],
    ...filtered.map(e => [e.time, e.ref, e.network, e.method, e.path, e.matches.map(m => m.id).join(" "), e.score])
  ];
  const csv = lines.map(line => line.map(cell).join(",")).join("\r\n");
  const link = el("a");
  link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  link.download = "bastion-events.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});

let paused = false;
let timer, request;

async function refresh() {
  clearTimeout(timer);
  request?.abort();
  if (paused || document.hidden) return;
  const controller = new AbortController();
  request = controller;
  const timeout = setTimeout(() => controller.abort(), 10000);
  try {
    const result = await fetch("/waf/dashboard?snapshot=1", { signal: controller.signal, cache: "no-store" });
    if (!result.ok) throw new Error();
    const next = await result.json();
    if (request === controller && !paused && !document.hidden) render(next);
    $("notice").hidden = true;
  } catch {
    if (request === controller && !paused && !document.hidden) {
      $("notice").textContent = "Refresh failed. Showing the last successful snapshot.";
      $("notice").hidden = false;
    }
  } finally {
    clearTimeout(timeout);
    if (request === controller && !paused && !document.hidden) timer = setTimeout(refresh, 5000);
  }
}

function syncButton() {
  const button = $("refresh");
  button.title = paused ? "Resume automatic refresh" : "Pause automatic refresh";
  button.setAttribute("aria-label", button.title);
  button.replaceChildren(icon(paused ? "play" : "pause"), el("span", paused ? "Paused" : "Auto · 5s"));
}
$("refresh").addEventListener("click", () => {
  paused = !paused;
  syncButton();
  refresh();
});
document.addEventListener("visibilitychange", refresh);
syncButton();
render(JSON.parse($("data").textContent));
window.addEventListener("hashchange", openLinkedEvent);
openLinkedEvent();
if (!document.hidden) timer = setTimeout(refresh, 5000);
