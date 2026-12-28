const box = (...children) => {
  const section = el("section", undefined, { className: "wide" });
  section.append(...children);
  document.querySelector("main").append(section);
  return section;
};

const username = el("input", undefined, { placeholder: "admin or user" });
const password = el("input", undefined, { type: "password", placeholder: "Password" });
document.querySelector("header").append(
  username,
  password,
  button("Log in", async () => {
    await api("/login", "POST", { username: username.value, password: password.value });
    location.reload();
  }),
  button("Log out", async () => {
    await api("/logout", "POST");
    location.reload();
  }),
);

const info = el("div");
box(
  el("h2", "Dashboard, trash and activity"),
  button("Dashboard", async () => {
    const d = await api("/dashboard");
    info.replaceChildren(
      el("p", `Documents: ${d.documents}, storage used: ${(d.bytes / 1048576).toFixed(2)} MB`),
      ...d.categories.map((c) => el("p", `${c.name}: ${c.count}`)),
    );
  }),
  button("Trash", showTrash),
  button("Activity log", async () => {
    const rows = await api("/activity");
    info.replaceChildren(
      ...rows.map((a) => el("p", `${new Date(a.at).toLocaleString()} | ${a.user} | ${a.action}`)),
    );
  }),
  info,
);

async function showTrash() {
  const items = await api("/trash");
  info.replaceChildren(
    ...(items.length ? [] : [el("p", "Trash is empty.")]),
    ...items.map((d) => {
      const line = el("p", `${d.name} `);
      line.append(
        button("Restore", async () => {
          await api(`/trash/${d.id}/restore`, "POST");
          await showTrash();
          await loadDocuments();
        }),
      );
      return line;
    }),
  );
}
