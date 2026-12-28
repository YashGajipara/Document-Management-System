const $ = (id) => document.getElementById(id);

$("register").onclick = async () => {
  const username = $("username").value.trim();
  const password = $("password").value;
  if (password !== $("confirm").value) {
    $("msg").textContent = "Passwords do not match.";
    return;
  }
  try {
    const res = await fetch("http://127.0.0.1:8000/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (res.ok) {
      location.href = "index.html";
      return;
    }
    const error = await res.json();
    $("msg").textContent = error.detail;
  } catch {
    $("msg").textContent = "Cannot reach the server.";
  }
};
