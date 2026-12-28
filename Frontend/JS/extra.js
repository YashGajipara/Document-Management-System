const lines = (id, items, empty) =>
  $(id).replaceChildren(...(items.length ? items : [el("p", empty)]));

const views = {
  async dashboard() {
    const d = await api("/dashboard");
    const card = (label, value) => {
      const box = el("div");
      box.append(el("b", value), el("span", label));
      return box;
    };
    $("stats").replaceChildren(
      card("Documents", d.documents),
      card("Categories", d.categories.length),
      card("Storage used", `${(d.bytes / 1048576).toFixed(2)} MB`),
    );
    lines(
      "perCategory",
      d.categories.map((c) => el("p", `${c.name}: ${c.count}`)),
      "No categories yet.",
    );
  },
  documents: loadDocuments,
  upload: loadCategories,
  categories: loadCategories,
  async trash() {
    const items = await api("/trash");
    const rows = items.map((d) => {
      const line = el("p", `${d.name} `);
      line.append(
        button("Restore", async () => {
          await api(`/trash/${d.id}/restore`, "POST");
          await views.trash();
        }),
      );
      return line;
    });
    lines("trashList", rows, "Trash is empty.");
  },
  async activity() {
    const rows = await api("/activity");
    lines(
      "activityList",
      rows.map((a) =>
        el("p", `${new Date(a.at).toLocaleString()} | ${a.user} | ${a.action}`),
      ),
      "No activity yet.",
    );
  },
};

function showPage() {
  const name = Object.hasOwn(views, location.hash.slice(1))
    ? location.hash.slice(1)
    : "dashboard";
  for (const page of document.querySelectorAll(".page"))
    page.hidden = page.id !== `page-${name}`;
  for (const link of document.querySelectorAll("nav a"))
    link.classList.toggle("current", link.hash === `#${name}`);
  $("title").textContent = name[0].toUpperCase() + name.slice(1);
  run(views[name]);
}

$("loginBtn").onclick = async () => {
  try {
    await api("/login", "POST", {
      username: $("username").value,
      password: $("password").value,
    });
    location.reload();
  } catch (e) {
    $("loginMsg").textContent = e.message;
  }
};
$("logout").onclick = () =>
  run(async () => {
    await api("/logout", "POST");
    location.reload();
  });

api("/dashboard").then(
  () => {
    $("app").hidden = false;
    window.onhashchange = showPage;
    showPage();
  },
  (e) => {
    $("login").hidden = false;
    if (e.message !== "Please log in") $("loginMsg").textContent = e.message;
  },
);
