const API = "http://127.0.0.1:8000";
const $ = (id) => document.getElementById(id);
const openRows = new Set();
const openHistory = new Set();
const short = (text) => (text.length > 25 ? text.slice(0, 25) + "..." : text);
let page = 1,
  categories = [],
  versionFor = null;

// Creates an element. Text is set safely, never as HTML.
function el(tag, text, props = {}) {
  const node = Object.assign(document.createElement(tag), props);
  if (text !== undefined) node.textContent = text;
  return node;
}
const button = (text, onclick) =>
  el("button", text, {
    onclick: () => run(onclick),
    className: text === "Delete" ? "danger" : "",
  });

async function api(url, method = "GET", body) {
  const options = { method };
  if (body instanceof FormData) options.body = body;
  else if (body) {
    options.body = JSON.stringify(body);
    options.headers = { "Content-Type": "application/json" };
  }
  const res = await fetch(API + url, options);
  if (!res.ok) {
    const error = await res.json().catch(() => ({}));
    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : `Request failed (${res.status})`,
    );
  }
  return res.status === 204 ? null : res.json();
}

async function run(action) {
  $("msg").textContent = "";
  try {
    await action();
  } catch (e) {
    $("msg").textContent = e.message;
  }
}

function fillSelect(select, firstLabel, selected) {
  select.replaceChildren(
    el("option", firstLabel, { value: "" }),
    ...categories.map((c) => el("option", short(c.name), { value: c.id })),
  );
  select.value = selected ?? "";
}

const form = (file) => {
  const f = new FormData();
  f.append("file", file);
  return f;
};

async function loadCategories() {
  categories = await api("/categories");
  fillSelect($("upCategory"), "No category");
  fillSelect($("fCategory"), "All categories", $("fCategory").value);
  $("cats").replaceChildren(
    ...categories.map((c) => {
      const row = el("div");
      row.append(el("span", short(c.name), { title: c.name }));
      row.append(
        button("Rename", async () => {
          const name = prompt("New name", c.name)?.trim();
          if (name) {
            await api(`/categories/${c.id}`, "PUT", { name });
            await refresh();
          }
        }),
        button("Delete", async () => {
          if (confirm(`Delete category "${c.name}"?`)) {
            await api(`/categories/${c.id}`, "DELETE");
            await refresh();
          }
        }),
      );
      return row;
    }),
  );
}

async function loadDocuments() {
  const params = new URLSearchParams({ page, size: 5 });
  const filters = {
    search: "search",
    category_id: "fCategory",
    file_type: "fType",
    uploaded_from: "from",
    uploaded_to: "to",
  };
  for (const [key, id] of Object.entries(filters))
    if ($(id).value) params.set(key, $(id).value);

  const data = await api("/documents?" + params);
  const pages = Math.max(1, Math.ceil(data.total / data.size));
  if (page > pages) {
    page = pages;
    return loadDocuments();
  }

  $("rows").replaceChildren(...data.items.flatMap(documentRow));
  if (!data.items.length) $("rows").append(el("tr", "No documents found."));
  $("pageInfo").textContent =
    `Page ${page} of ${pages} (${data.total} documents)`;
  $("prev").disabled = page <= 1;
  $("next").disabled = page >= pages;
}

function documentRow(d) {
  const latest = d.versions.reduce((a, b) =>
    a.version_number > b.version_number ? a : b,
  );
  const select = el("select");
  fillSelect(select, "No category", d.category_id);
  select.onchange = () =>
    run(async () => {
      await api(`/documents/${d.id}`, "PATCH", {
        category_id: select.value ? Number(select.value) : null,
      });
      await loadDocuments();
    });

  const menu = el("select");
  menu.append(
    el("option", "Select", { value: "" }),
    el("option", "Rename", { value: "rename" }),
    el("option", d.status === "active" ? "Archive" : "Activate", {
      value: "status",
    }),
    el("option", "Delete", { value: "delete" }),
  );
  menu.onchange = () => {
    const choice = menu.value;
    menu.value = "";
    run(async () => {
      if (choice === "rename") {
        const name = prompt("New name", d.name)?.trim();
        if (!name) return;
        await api(`/documents/${d.id}`, "PATCH", { name });
      } else if (choice === "status") {
        const status = d.status === "active" ? "archived" : "active";
        await api(`/documents/${d.id}`, "PATCH", { status });
      } else {
        if (!confirm(`Delete "${d.name}" and all its versions?`)) return;
        await api(`/documents/${d.id}`, "DELETE");
      }
      await loadDocuments();
    });
  };

  const cell = (...children) => {
    const td = el("td");
    td.append(...children);
    return td;
  };
  const panel = el("td", undefined, { colSpan: 8 });
  const history = el("div");
  panel.append(
    button("New version", () => {
      versionFor = d.id;
      $("versionFile").click();
    }),
    button("History", async () => {
      if (openHistory.delete(d.id)) return history.replaceChildren();
      openHistory.add(d.id);
      await showHistory(d.id, history);
    }),
    history,
  );
  if (openHistory.has(d.id)) run(() => showHistory(d.id, history));
  const detail = el("tr", undefined, {
    className: "detail",
    hidden: !openRows.has(d.id),
  });
  detail.append(panel);

  const arrow = el("button", openRows.has(d.id) ? "▼" : "▶", {
    className: "arrow",
    ariaLabel: "Show version options",
    ariaExpanded: openRows.has(d.id),
  });
  arrow.onclick = () => {
    const open = detail.hidden;
    detail.hidden = !open;
    open ? openRows.add(d.id) : openRows.delete(d.id);
    arrow.textContent = open ? "▼" : "▶";
    arrow.ariaExpanded = open;
  };

  const row = el("tr");
  row.append(
    cell(arrow, String(d.id)),
    el("td", short(d.name), { title: d.name }),
    cell(select),
    el("td", `V${latest.version_number} (${latest.file_type})`),
    cell(el("span", d.status, { className: `badge ${d.status}` })),
    cell(menu),
    el("td", `${(latest.file_size / 1024).toFixed(1)} KB`),
    cell(el("a", "Download", { href: `${API}/documents/${d.id}/download` })),
  );
  return [row, detail];
}

async function showHistory(id, box) {
  const versions = await api(`/documents/${id}/versions`);
  box.replaceChildren(
    ...versions.map((v, i) => {
      const line = el(
        "p",
        `V${v.version_number}${i === 0 ? " (latest)" : ""}, ${v.file_type}, uploaded ${new Date(v.uploaded_at).toLocaleString()} `,
      );
      line.append(
        el("a", "Download", {
          href: `${API}/documents/${id}/versions/${v.version_number}/download`,
        }),
      );
      return line;
    }),
  );
}

async function refresh() {
  await loadCategories();
  await loadDocuments();
}

$("upload").onclick = () =>
  run(async () => {
    const file = $("file").files[0];
    if (!file) throw new Error("Choose a file first.");
    const doc = await api("/documents", "POST", form(file));
    const category = $("upCategory").value;
    if (category)
      await api(`/documents/${doc.id}`, "PATCH", {
        category_id: Number(category),
      });
    $("file").value = "";
    await loadDocuments();
    $("msg").textContent = "Uploaded.";
  });

$("uploadFolder").onclick = () =>
  run(async () => {
    const files = [...$("folder").files];
    if (!files.length) throw new Error("Choose a folder first.");
    const category = $("upCategory").value;
    const failed = [];
    let uploaded = 0;
    $("uploadFolder").disabled = true;
    for (const [i, file] of files.entries()) {
      $("msg").textContent = `Uploading ${i + 1} of ${files.length}...`;
      try {
        const doc = await api("/documents", "POST", form(file));
        uploaded++;
        if (category) {
          await api(`/documents/${doc.id}`, "PATCH", {
            category_id: Number(category),
          });
        }
      } catch (e) {
        failed.push(`${file.name} (${e.message})`);
      }
    }
    $("uploadFolder").disabled = false;
    $("folder").value = "";
    $("fileList").replaceChildren();
    await loadDocuments();
    $("msg").textContent =
      `Uploaded ${uploaded} of ${files.length} files.` +
      (failed.length ? ` Problems: ${failed.join(", ")}` : "");
  });

$("folder").onchange = () =>
  $("fileList").replaceChildren(
    ...[...$("folder").files].map((f) =>
      el("li", short(f.name), { title: f.name }),
    ),
  );

$("versionFile").onchange = () =>
  run(async () => {
    const file = $("versionFile").files[0];
    $("versionFile").value = "";
    await api(`/documents/${versionFor}/versions`, "POST", form(file));
    openHistory.add(versionFor);
    await loadDocuments();
  });

$("addCat").onclick = () =>
  run(async () => {
    const name = $("catName").value.trim();
    if (!name) throw new Error("Enter a category name.");
    await api("/categories", "POST", { name });
    $("catName").value = "";
    await refresh();
  });

$("apply").onclick = () =>
  run(() => {
    page = 1;
    return loadDocuments();
  });
$("prev").onclick = () =>
  run(() => {
    page--;
    return loadDocuments();
  });
$("next").onclick = () =>
  run(() => {
    page++;
    return loadDocuments();
  });

run(refresh);
