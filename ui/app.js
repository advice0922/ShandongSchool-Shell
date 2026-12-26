const $ = (id) => document.getElementById(id);
const cfgFields = ["baseUrl", "adapterSel", "token", "appVersion", "buildVersion",
                   "appCode", "fieldSeed", "h", "schoolId"];

const cfgKey = { adapterSel: "adapter", baseUrl: "base_url", token: "token",
                 appVersion: "app_version", buildVersion: "build_version",
                 appCode: "app_code", fieldSeed: "field_seed", h: "h",
                 schoolId: "school_id" };

let polling = null;

async function api(path, body) {
  const opt = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const r = await fetch(path, opt);
  return r.json();
}

function fillState(s) {
  $("ver").textContent = "v" + s.version;
  $("adapterName").textContent = s.adapter;
  $("dot").classList.add("on");

  const sel = $("adapterSel");
  sel.innerHTML = "";
  (s.adapters || []).forEach((a) => {
    const o = document.createElement("option");
    o.value = a.name;
    o.textContent = a.demo_only ? `${a.name}（演示，不出网）` : a.name;
    o.title = a.description;
    sel.appendChild(o);
  });
  sel.value = s.cfg.adapter || "demo";

  const c = s.cfg;
  $("baseUrl").value = c.base_url || "";
  $("token").value = c.token || "";
  $("appVersion").value = c.app_version;
  $("buildVersion").value = c.build_version;
  $("appCode").value = c.app_code;
  $("fieldSeed").value = c.field_seed;
  $("h").value = c.h;
  $("schoolId").value = c.school_id || "";
}

async function load() {
  const s = await api("/api/state");
  fillState(s);
  renderLog(s.job);
  loadLogs();
}

function renderLog(job) {
  const flag = $("runFlag");
  flag.textContent = job.running ? "跑批中" : "空闲";
  flag.className = "tag " + (job.running ? "" : "weak");

  const total = job.total || 1;
  const pct = Math.min(100, Math.round(((job.step || 0) / total) * 100));
  $("barIn").style.width = pct + "%";

  const box = $("jobLog");
  box.innerHTML = "";
  (job.logs || []).forEach((l) => {
    const d = document.createElement("div");
    d.className = "l";
    d.innerHTML = `<span class="t">${l.t}</span><span class="s">${l.step}</span><span>${l.detail}</span>`;
    box.appendChild(d);
  });
  if (!(job.logs || []).length) box.textContent = "还没有跑过";
  box.scrollTop = box.scrollHeight;
}

async function saveCfg() {
  const patch = {};
  cfgFields.forEach((id) => { patch[cfgKey[id]] = $(id).value; });
  const r = await api("/api/config", patch);
  $("cfgMsg").textContent = r.ok ? "已保存" : "保存失败";
  $("adapterName").textContent = patch.adapter;
  setTimeout(() => ($("cfgMsg").textContent = ""), 2500);
}

async function doAction() {
  const r = await api("/api/action", {
    path: $("path").value.trim(),
    body: $("body").value,
    run_code: $("runCode").value.trim(),
  });
  $("actMsg").textContent = r.ok ? (r.dry_run ? "干跑" : `HTTP ${r.status}`) : "失败";
  const show = {
    ok: r.ok, dry_run: r.dry_run, path: r.path, url: r.url,
    status: r.status, code: r.code, msg: r.msg,
    sign_input: r.request_body,
    headers: r.request_headers,
    response: r.body,
  };
  $("actOut").textContent = JSON.stringify(show, null, 2);
  loadLogs();
  setTimeout(() => ($("actMsg").textContent = ""), 2500);
}

async function startJob() {
  const r = await api("/api/job/start", {
    planId: $("planId").value.trim(),
    lockedResultEnabled: $("locked").checked,
  });
  if (!r.ok) { $("cfgMsg").textContent = r.msg; return; }
  if (polling) clearInterval(polling);
  polling = setInterval(async () => {
    const job = await api("/api/job");
    renderLog(job);
    if (!job.running) { clearInterval(polling); polling = null; loadLogs(); }
  }, 700);
}

async function loadLogs() {
  const r = await api("/api/log?limit=12");
  const box = $("logList");
  box.innerHTML = "";
  if (!r.items.length) { box.textContent = "暂无报文"; return; }
  r.items.forEach((it) => {
    const d = document.createElement("div");
    d.className = "item";
    const badge = it.dry_run ? "干跑" : "出网";
    d.innerHTML = `<div><span class="p">${badge} · ${it.path}</span> <span style="color:#4a5a6a">${it.ts}</span></div>
      <div class="si">sign_input: ${(it.sign_input || "").slice(0, 220)}</div>
      <div class="si">sign: ${(it.headers || {}).sign || "-"}</div>`;
    box.appendChild(d);
  });
}

$("saveCfg").onclick = saveCfg;
$("doAction").onclick = doAction;
$("startJob").onclick = startJob;
$("refreshJob").onclick = async () => {
  const job = await api("/api/job");
  renderLog(job);
};
$("clrLog").onclick = async (e) => {
  e.preventDefault();
  await api("/api/log/clear", {});
  loadLogs();
};
$("adapterSel").onchange = saveCfg;

load();
