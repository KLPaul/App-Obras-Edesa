const $ = s => document.querySelector(s);
const form = $("#form"), aviso = $("#aviso");
const grupos = [...document.querySelectorAll("[data-op]")];
let editando = null;

// Crea las casillas a partir de data-op
grupos.forEach(g => g.dataset.op.split("|").forEach(texto => {
  const label = document.createElement("label");
  const input = document.createElement("input");
  Object.assign(input, { type: g.dataset.tipo, name: g.dataset.nombre, value: texto });
  label.className = "op";
  label.append(input, texto);
  g.append(label);
}));

function hoy() {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 10);
}

function limpiar() {
  const { vendedor, zona } = form.elements;
  const previo = [vendedor.value, zona.value];
  form.reset();
  [vendedor.value, zona.value] = previo;
  form.elements.fecha.value = hoy();
  editando = null;
  $("#guardar").textContent = "Guardar obra";
}

form.addEventListener("submit", async e => {
  e.preventDefault();
  const fd = new FormData(form);
  const datos = Object.fromEntries(fd);
  grupos.forEach(g => datos[g.dataset.nombre] = fd.getAll(g.dataset.nombre).join(", "));
  $("#guardar").disabled = true;
  try {
    const r = await fetch(editando ? `/api/obras/${editando}` : "/api/obras", {
      method: editando ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos)
    });
    const res = await r.json();
    if (!r.ok) throw new Error(res.error);
    limpiar();
    aviso.textContent = "Obra guardada";
    listar();
  } catch (err) {
    aviso.textContent = "No se guardó: " + err.message;
  } finally {
    $("#guardar").disabled = false;
  }
});

function editar(obra) {
  form.reset();
  for (const el of form.elements) {
    if (!el.name) continue;
    if (el.type === "checkbox" || el.type === "radio")
      el.checked = obra[el.name].split(", ").includes(el.value);
    else el.value = obra[el.name];
  }
  editando = obra.id;
  $("#guardar").textContent = "Guardar cambios";
  aviso.textContent = "Editando la obra " + obra.id;
  form.scrollIntoView();
}

async function listar() {
  const r = await fetch("/api/obras?q=" + encodeURIComponent($("#buscar").value));
  const obras = await r.json();
  $("#lista").replaceChildren(...obras.map(o => {
    const art = document.createElement("article");
    const titulo = document.createElement("strong");
    const info = document.createElement("p");
    const boton = document.createElement("button");
    titulo.textContent = o.proyecto || o.direccion;
    info.textContent = [o.fecha, o.vendedor, o.telefono, o.estado_obra,
      o.proximo_seguimiento && "Seguimiento: " + o.proximo_seguimiento].filter(Boolean).join(" | ");
    boton.textContent = "Editar";
    boton.onclick = () => editar(o);
    art.append(titulo, info, boton);
    return art;
  }));
  if (!obras.length) $("#lista").textContent = "No hay obras para mostrar.";
}

$("#nuevo").onclick = () => { limpiar(); aviso.textContent = ""; };
$("#buscar").oninput = listar;
limpiar();
listar();
