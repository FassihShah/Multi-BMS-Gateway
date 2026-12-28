"use strict";
// Read-only view. Every decision and quality shown here is the gateway's own.

const POLL_MS = 1000;
const MODES = { simulation: "Simulation", replay: "Replay", monitoring: "Live monitoring", supervised_live: "Supervised live" };
const LABELS = {
  voltage_v: "Pack voltage", current_a: "Current", temperature_c: "Temperature",
  min_temperature_c: "Minimum temperature", max_temperature_c: "Maximum temperature",
  soc_pct: "State of charge", soh_pct: "State of health",
  charge_current_limit_a: "Charge current limit", discharge_current_limit_a: "Discharge current limit",
  charge_voltage_limit_v: "Charge voltage limit", discharge_voltage_limit_v: "Discharge voltage limit",
  charge_allowed: "Native charge permission", discharge_allowed: "Native discharge permission",
  operating_status: "Operating status", faults: "Faults",
};
const PAGES = { overview: "Overview", batteries: "Batteries", inverter: "Inverter", events: "Events" };

let snapshot = null;      // last successful overview
let receivedAt = 0;       // performance.now() when it arrived
let contactUtc = "";
let reachable = null;
let polling = false;
let openBattery;          // battery whose detail page is showing

const $ = (id) => document.getElementById(id);

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}

// Ids let focus survive a redraw, so a link that appears twice on a page needs a place.
const link = (href, text, place = "") => el("a", { href, id: "link-" + place + href }, text);
const panel = (title, ...children) => el("section", {}, el("h2", {}, title), ...children);
const terms = (pairs) => el("dl", {}, ...pairs.flatMap(([k, v]) => [el("dt", {}, k), el("dd", {}, v)]));

function table(caption, headings, rows) {
  return el("table", {},
    el("caption", { class: "visually-hidden" }, caption),
    el("thead", {}, el("tr", {}, ...headings.map((h) => el("th", { scope: "col" }, h)))),
    el("tbody", {}, ...rows.map((cells) =>
      el("tr", {}, ...cells.map((c, i) => el("td", { "data-label": headings[i] }, c))))));
}

const words = (code) => String(code).replace(/_/g, " ");
const current = () => reachable === true && snapshot !== null && snapshot.current;
const lastReported = (text) => (current() ? text : "Last reported: " + text);

function status(text, kind) {
  return el("span", { class: kind }, text);
}

function quality(q) {
  const kind = q === "valid" ? "ok" : q === "invalid" ? "bad" : "warn";
  return status(current() ? words(q) : words(q) + " at last snapshot", kind);
}

function reason(code) {
  const [first, second] = String(code).split(":");
  const text = second === undefined ? first : second;
  const prefix = second === undefined ? "" : first + ": ";
  return prefix + (text === "denied_by_battery" ? "denied by battery" : words(text));
}

function decisionText(direction) {
  let text = direction.permitted
    ? "Permitted, limit " + direction.limit_a + " A"
    : "Withheld · " + direction.reasons.map(reason).join("; ");
  if (!current()) text = "Last reported: " + text + " · current decision unknown";
  return status(text, direction.permitted && current() ? "ok" : "warn");
}

function value(state, name) {
  if (name === "faults") {
    if (state.quality === "valid") {
      return state.value.length === 0
        ? "No active faults reported"
        : state.value.map((f) => words(f.category) + " (native " + f.native_code + ")").join(", ");
    }
    return "Fault information unavailable";
  }
  if (state.value === null) return "Unknown";
  const text = typeof state.value === "boolean"
    ? (state.value ? "Allowed" : "Denied by battery")
    : state.value + (state.unit ? " " + state.unit : "");
  return state.quality === "valid" ? text : "Last valid value: " + text;
}

const elapsed = () => (performance.now() - receivedAt) / 1000;
const age = (state) => (state.age_s === null ? "Never received" : (state.age_s + elapsed()).toFixed(1) + " s");

function destination() {
  return lastReported("Synthetic peer, in this process only. Physical transmission " + snapshot.physical_transmission + ".");
}

function decisionPanel() {
  const d = snapshot.decision;
  const source = d.source_device_id
    ? link("#/batteries/" + d.source_device_id, d.source_device_id, "decision-")
    : "Aggregate of " + d.members.join(" and ");
  return panel("Decision",
    terms([
      ["Source", source],
      ["Safety state", lastReported(words(d.state))],
      ["Charge", decisionText(d.charge)],
      ["Discharge", decisionText(d.discharge)],
      ["Run and revision", snapshot.run_id.slice(0, 8) + " · " + snapshot.revision],
    ]),
    el("p", {}, link("#/events", "Follow in events")));
}

function deviceTable() {
  return table("Batteries", ["Device", "Profile", "Source", "Health", "Last receipt (UTC)"],
    snapshot.devices.map((d) => [
      link("#/batteries/" + d.device_id, d.device_id), d.profile_id, d.source_mode,
      lastReported(words(d.health)), d.received_at || "Never received",
    ]));
}

const views = {
  overview() {
    const history = snapshot.event_history;
    const parts = [
      el("div", { class: "grid" },
        panel("Output", terms([["Destination", destination()]])),
        decisionPanel()),
      panel("Health", terms([
        ["Gateway process", lastReported("Running")],
        ["Communication worker", lastReported(snapshot.worker)],
        ["Battery links", lastReported(snapshot.devices.map((d) => d.device_id + " " + d.health).join(", "))],
        ["Inverter link", lastReported("Synthetic in-process peer; no physical link")],
        ["Event history", history === null ? "Not enabled" : lastReported(history.degraded ? "Unavailable" : "Recording")],
      ])),
      panel("Batteries", deviceTable()),
    ];
    const a = snapshot.aggregate;
    parts.push(panel("Aggregate", a === null
      ? el("p", {}, "No aggregate. The decision uses one named battery.")
      : terms([
        ["Members", a.decision.members.join(", ")],
        ["State of charge (diagnostic)", a.soc_pct === null ? "Unknown" : lastReported(a.soc_pct.toFixed(2) + " %")],
        ["Assumptions", a.assumptions.join("; ")],
      ])));
    return parts;
  },
  batteries() {
    return [panel("Configured batteries", snapshot.devices.length
      ? deviceTable() : el("p", {}, "No batteries are configured."))];
  },
  battery(id) {
    const device = snapshot.devices.find((d) => d.device_id === id);
    if (!device) return [panel("Battery unavailable", link("#/batteries", "Back to batteries"))];
    const d = snapshot.decision;
    const decides = d.source_device_id === id;
    const directions = ["charge", "discharge"].map((name) => {
      const allowed = device.fields[name + "_allowed"];
      const limit = device.fields[name + "_current_limit_a"];
      return panel(name === "charge" ? "Charge" : "Discharge", terms([
        ["Native permission", value(allowed)],
        ["Permission quality", quality(allowed.quality)],
        ["Current limit", value(limit)],
        ["Limit quality", quality(limit.quality)],
        ["Gateway decision", decides ? decisionText(d[name]) : "Not decided for this battery alone. See Overview."],
      ]));
    });
    return [
      panel("Identity", terms([
        ["Profile", device.profile_id], ["Source", device.source_mode],
        ["Health", lastReported(words(device.health))],
        ["Last receipt (UTC)", device.received_at || "Never received"],
        ["Revision", String(device.revision)],
      ]), el("p", {}, link("#/events?device=" + id, "Events for this battery"))),
      el("div", { class: "grid" }, ...directions),
      panel("Fields", table("Fields", ["Field", "Value", "Quality", "Age"],
        Object.entries(device.fields).map(([name, state]) => [
          LABELS[name] || words(name),
          value(state, name),
          quality(state.quality),
          current() ? age(state) : age(state) + " and unconfirmed",
        ]))),
    ];
  },
  inverter() {
    const submission = snapshot.last_submission;
    const reply = snapshot.last_reply_received_by_peer;
    return [
      panel("Target", terms([
        ["Profile", snapshot.profile_id + " (synthetic; no real inverter is verified)"],
        ["Peer", snapshot.peer],
        ["Destination", destination()],
      ])),
      decisionPanel(),
      panel("Observed submission", terms([
        ["Reply this cycle", lastReported(snapshot.replied_this_cycle ? "Submitted to transport" : "Withheld")],
        ["Last submission", submission === null ? "None yet" : words(submission.reason) + " at device revision " + submission.device_revision],
        ["Replies sent", String(snapshot.replies_sent)],
        ["Last reply held by the synthetic peer", reply === null ? "None"
          : Object.entries(reply).map(([k, v]) => words(k) + " " + v).join(", ")],
      ]), el("p", { class: "meta" }, "A submitted reply is not proof that a real inverter received it.")),
    ];
  },
};

// Events and export are built once per visit so polling never disturbs them.
function eventsView(deviceFilter) {
  const list = el("div", {}, "Loading events.");
  const older = el("button", { type: "button", hidden: "" }, "Older events");
  const latest = el("button", { type: "button" }, "Show latest");
  let cursor = null;

  async function load(position) {
    const query = position ? "&cursor=" + encodeURIComponent(position) : "";
    older.hidden = true;
    try {
      const response = await fetch("/api/v1/events?limit=25" + query);
      if (response.status === 410) {
        latest.textContent = "Restart event list";
        list.replaceChildren("This position has expired. Restart the event list.");
        return;
      }
      if (!response.ok) {
        list.replaceChildren(response.status === 503 ? "Event history unavailable." : "Events could not be read.");
        return;
      }
      const body = await response.json();
      latest.textContent = "Show latest";
      cursor = body.next_cursor;
      older.hidden = cursor === null;
      const found = body.events.filter((e) => !deviceFilter || e.device_id === deviceFilter);
      list.replaceChildren(found.length
        ? table("Events", ["Time (UTC)", "Severity", "Source", "Event", "Run and revision"],
          found.map((e) => [
            e.at, status(e.severity, e.severity === "info" ? "ok" : "warn"), e.device_id || "Gateway",
            words(e.reason) + Object.entries(e.details).map(([k, v]) => " · " + words(k) + " " + v).join(""),
            e.run_id.slice(0, 8) + " · " + e.revision,
          ]))
        : deviceFilter ? "No events for this battery on this page." : "No events recorded yet.");
    } catch {
      list.replaceChildren("API unavailable. Events were not read.");
    }
  }
  older.addEventListener("click", () => load(cursor));
  latest.addEventListener("click", () => load(null));
  load(null);

  const heading = deviceFilter
    ? el("p", {}, "Showing " + deviceFilter + " only, filtered within each page. ", link("#/events", "Show all"))
    : null;
  return [panel("Event history", heading, el("p", {}, latest, " ", older), list), exportPanel()];
}

const EXPORT_ERRORS = {
  credential_required: "Enter a valid export credential.",
  export_denied: "Export access denied.",
  invalid_range: "Start must be earlier than end.",
  range_too_long: "Choose a shorter time range.",
  too_many_rows: "Too many events. Choose a shorter time range.",
  too_many_bytes: "The export is too large. Choose a shorter time range.",
  rate_limited: "Too many export requests. Wait a minute and try again.",
  event_storage_unavailable: "Event storage unavailable.",
};

function exportPanel() {
  const utc = (date) => date.toISOString().slice(0, 19);
  const now = new Date(Date.now() + 1000);
  const start = el("input", { type: "datetime-local", step: "1", id: "start", required: "", value: utc(new Date(now - 900000)) });
  const end = el("input", { type: "datetime-local", step: "1", id: "end", required: "", value: utc(now) });
  const key = el("input", { type: "password", id: "credential", autocomplete: "off", required: "" });
  const message = el("p", { role: "status", id: "export-status" });
  const submit = el("button", { type: "submit" }, "Download export");
  const form = el("form", { novalidate: "" },
    el("label", { for: "start" }, "Start (UTC)"), start,
    el("label", { for: "end" }, "End (UTC)"), end,
    el("label", { for: "credential" }, "Export credential"), key,
    submit, message);

  function fail(field, text) {
    field.setAttribute("aria-invalid", "true");
    field.setAttribute("aria-describedby", "export-status");
    message.textContent = text;
    field.focus();
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    for (const field of [start, end, key]) field.removeAttribute("aria-invalid");
    if (!start.value) return fail(start, "Enter a start time.");
    if (!end.value) return fail(end, "Enter an end time.");
    if (start.value >= end.value) return fail(start, "Start must be earlier than end.");
    if (!key.value) return fail(key, "Enter the export credential.");
    submit.disabled = true;
    message.textContent = "Preparing export…";
    try {
      const query = new URLSearchParams({ start: start.value + "Z", end: end.value + "Z" });
      // The credential travels only in this header and is never stored.
      const response = await fetch("/api/v1/events/export?" + query, { headers: { authorization: "Bearer " + key.value } });
      if (!response.ok) {
        const body = await response.json();
        message.textContent = EXPORT_ERRORS[body.code] || "Export failed.";
        return;
      }
      const url = URL.createObjectURL(await response.blob());
      el("a", { href: url, download: "events.json" }).click();
      URL.revokeObjectURL(url);
      message.textContent = "Export ready for " + start.value + " to " + end.value + " UTC.";
    } catch {
      message.textContent = "API unavailable. Nothing was exported.";
    } finally {
      key.value = "";
      submit.disabled = false;
    }
  });

  return panel("Export events",
    el("p", { class: "meta" }, "Includes event time, run, revision, device, mode, severity, reason and reason codes. Raw payloads and free text are not stored. The server sets the range, size and rate limits."),
    form);
}

function route() {
  const [path, query] = location.hash.replace(/^#\/?/, "").split("?");
  const [page, id] = path.split("/");
  const known = page in PAGES ? page : "overview";
  return { page: known, id: known === "batteries" ? id : undefined, device: new URLSearchParams(query).get("device") };
}

function render() {
  const { page, id } = route();
  const contact = $("contact");
  const banner = $("banner");
  if (snapshot === null) {
    contact.textContent = reachable === false ? "API unavailable" : "Connecting…";
    banner.hidden = reachable !== false;
    $("banner-text").textContent = "Gateway unavailable — no snapshot received. ";
  } else {
    $("mode").textContent = MODES[snapshot.mode] || snapshot.mode;
    contact.textContent = reachable
      ? "API connected · snapshot " + snapshot.taken_at.slice(11, 19) + " UTC"
      : "API unavailable · last contact " + contactUtc + " UTC";
    banner.hidden = current();
    $("banner-text").textContent = reachable
      ? "The gateway has stopped updating. Values below are last reported. "
      : "Contact with the gateway is lost. Values below are last reported; the current state is unknown. ";
  }
  if (page === "events") return;
  const focused = document.activeElement && document.activeElement.id;
  if (snapshot !== null) {
    $("view").replaceChildren(...(id ? views.battery(id) : views[page]()));
    if (focused && $(focused)) $(focused).focus({ preventScroll: true });
  }
}

function navigate(moveFocus) {
  const { page, id, device } = route();
  const title = id ? "Battery " + id : PAGES[page];
  const left = openBattery;
  openBattery = id;
  $("title").textContent = title;
  document.title = title + " · Smart Logics gateway";
  for (const a of document.querySelectorAll("nav a")) {
    if (a.getAttribute("href") === "#/" + page) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
  if (page === "events") $("view").replaceChildren(...eventsView(device));
  else if (snapshot === null) $("view").replaceChildren("Waiting for first snapshot.");
  render();
  if (!moveFocus) return;
  // Back on the list, return to the battery that was open.
  const back = page === "batteries" && !id && left ? $("link-#/batteries/" + left) : null;
  (back || $("title")).focus();
}

function announce(text) {
  $("announce").textContent = text;
}

async function poll() {
  if (polling) return;  // one request at a time, so replies cannot overtake
  polling = true;
  const was = reachable;
  try {
    const response = await fetch("/api/v1/overview", { signal: AbortSignal.timeout(2000) });
    if (!response.ok) throw new Error("no snapshot");
    const next = await response.json();
    const newRun = snapshot !== null && next.run_id !== snapshot.run_id;
    snapshot = next;
    receivedAt = performance.now();
    contactUtc = new Date().toISOString().slice(11, 19);
    reachable = true;
    if (newRun) { announce("The gateway restarted. Showing the new run."); navigate(false); }
    else if (was === false) announce("Contact with the gateway restored.");
  } catch {
    reachable = false;
    if (was !== false) announce("Contact with the gateway lost.");
  } finally {
    polling = false;
    render();
  }
}

window.addEventListener("hashchange", () => { if (location.hash !== "#main") navigate(true); });
$("skip").addEventListener("click", (event) => { event.preventDefault(); $("main").querySelector("h1").focus(); });
$("retry").addEventListener("click", poll);
navigate(false);
poll();
setInterval(poll, POLL_MS);
