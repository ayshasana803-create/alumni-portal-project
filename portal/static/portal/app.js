const choices = document.querySelectorAll('input[name="employed"]');
if (choices.length) {
  const sync = () => {
    const picked = document.querySelector('input[name="employed"]:checked');
    [["job","yes"], ["org","yes"], ["current_status","no"]].forEach(([name, wanted]) => {
      const box = document.querySelector(`[data-name="${name}"]`);
      const show = picked !== null && picked.value === wanted;
      box.hidden = !show;
      box.querySelector("input").required = show;
    });
  };
  choices.forEach(radio => radio.addEventListener("change", sync));
  sync();
}
document.querySelectorAll("[data-open]").forEach(b => b.onclick = () => document.getElementById(b.dataset.open).showModal());
document.querySelectorAll("[data-close]").forEach(b => b.onclick = () => b.closest("dialog").close());

document.querySelectorAll('input[type="password"]').forEach(input => {
  const wrap = document.createElement("span"), eye = document.createElement("button");
  wrap.className = "pw";
  eye.type = "button";
  eye.textContent = "👁";
  eye.setAttribute("aria-label", "Show password");
  eye.setAttribute("aria-pressed", "false");
  eye.onclick = () => {
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    eye.setAttribute("aria-pressed", show);
  };
  input.replaceWith(wrap);
  wrap.append(input, eye);
});

document.querySelectorAll("input[data-ends]").forEach(box => {
  const end = document.getElementById(box.dataset.ends);
  const sync = () => { end.disabled = box.checked; if (box.checked) end.value = ""; };
  box.addEventListener("change", sync);
  sync();
});


const mode = document.getElementById("id_mode");
if (mode) {
  const sync = () => [["url", "online"], ["location", "offline"]].forEach(([name, wanted]) => {
    const input = document.getElementById("id_" + name);
    input.closest("p").hidden = mode.value !== wanted;
    input.required = mode.value === wanted;
  });
  mode.addEventListener("change", sync);
  sync();
}

document.querySelectorAll(".event-modal").forEach(modal =>
  modal.addEventListener("click", event => { if (event.target === modal) modal.close(); }));

document.querySelectorAll("form[data-register]").forEach(form => form.addEventListener("submit", async event => {
  event.preventDefault();
  const box = form.parentElement.querySelector(".result");
  const button = form.querySelector("button");
  button.disabled = true;
  try {
    const response = await fetch(form.action, { method: "POST", body: new FormData(form) });
    if (!response.ok) throw new Error();
    const data = await response.json();
    button.textContent = "Registered Successfully";
    button.classList.replace("orange", "mint");
    const detail = document.createElement(data.url ? "a" : "p");
        detail.textContent = data.url ? "Join" : "Venue: " + data.location;
    if (data.url) { detail.className = "btn sky"; detail.href = data.url; detail.target = "_blank"; detail.rel = "noopener"; }
    box.replaceChildren(detail);
  } catch {
    box.textContent = "Registration failed. Refresh the page and try again.";
    button.disabled = false;
  }
}));