const API_HUERTOS = "/api/huertos";
const API_PARCELAS = "/api/parcelas";

let jwtToken = localStorage.getItem("jwt_token") || localStorage.getItem("token") || "";

// ==========================================
// ELEMENTOS DEL DOM - HUERTOS
// ==========================================
const formHuerto = document.getElementById("form-huerto");
const inputIdHuerto = document.getElementById("id_huerto");
const inputNombreHuerto = document.getElementById("nombre_huerto");
const inputUbicacionHuerto = document.getElementById("ubicacion_huerto");
const inputSuperficieHuerto = document.getElementById("superficie_huerto");
const btnGuardarHuerto = document.getElementById("btn-guardar-huerto");
const btnCancelarHuerto = document.getElementById("btn-cancelar-huerto");
const tablaHuertosBody = document.getElementById("tabla-huertos");
const mensajeHuertosEl = document.getElementById("mensaje-huertos");

// ==========================================
// ELEMENTOS DEL DOM - PARCELAS
// ==========================================
const formParcela = document.getElementById("form-parcela");
const inputIdParcela = document.getElementById("id_parcela");
const selectHuertoParcela = document.getElementById("select-huerto");
const filtroHuertoParcela = document.getElementById("filtro-huerto");
const inputCodigoParcela = document.getElementById("codigo_parcela");
const inputAreaParcela = document.getElementById("area_m2");
const inputSueloParcela = document.getElementById("tipo_suelo");
const checkDisponibleParcela = document.getElementById("disponible");
const btnGuardarParcela = document.getElementById("btn-guardar-parcela");
const btnCancelarParcela = document.getElementById("btn-cancelar-parcela");
const tablaParcelasBody = document.getElementById("tabla-parcelas");
const mensajeParcelasEl = document.getElementById("mensaje-parcelas");

// ==========================================
// UTILIDADES GENERALES
// ==========================================
function escaparHTML(texto) {
  if (texto === null || texto === undefined) return "";
  return String(texto)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function obtenerHeaders(incluirJson = true) {
  const headers = {};
  if (incluirJson) {
    headers["Content-Type"] = "application/json";
  }
  const token = localStorage.getItem("jwt_token") || localStorage.getItem("token") || jwtToken;
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
}

async function leerRespuestaJSON(res) {
  const texto = await res.text();
  if (!texto) return {};
  try {
    return JSON.parse(texto);
  } catch (_) {
    return { error: texto };
  }
}

function mostrarMensaje(el, texto, esError = false) {
  if (!el) return;
  el.textContent = texto;
  el.style.color = esError ? "red" : "green";
}

function formatearFecha(fechaStr) {
  if (!fechaStr) return "-";
  const fecha = new Date(fechaStr);
  return isNaN(fecha) ? fechaStr : fecha.toISOString().split("T")[0];
}

// ==========================================
// 1. AUTENTICACIÓN JWT (COMPARTIDA)
// ==========================================
function actualizarEstadoAuth() {
  const alerta = document.getElementById("alerta-jwt");
  const badge = document.getElementById("estado-token");
  const btnLogout = document.getElementById("btn-logout");

  if (!alerta || !badge || !btnLogout) return;

  const tokenActual = localStorage.getItem("jwt_token") || localStorage.getItem("token") || jwtToken;

  if (tokenActual) {
    alerta.className = "alert alert-success d-flex justify-content-between align-items-center py-2";
    alerta.firstElementChild.innerHTML =
      "🔓 <strong>Autenticado con JWT:</strong> Operaciones POST, PUT y DELETE habilitadas.";
    badge.className = "badge bg-success";
    badge.textContent = "Token Activo";
    btnLogout.classList.remove("d-none");
    btnLogout.hidden = false;
  } else {
    alerta.className = "alert alert-warning d-flex justify-content-between align-items-center py-2";
    alerta.firstElementChild.innerHTML =
      "🔒 <strong>Modo lectura:</strong> Inicia sesión con un correo registrado para obtener tu token JWT.";
    badge.className = "badge bg-secondary";
    badge.textContent = "Sin Token";
    btnLogout.classList.add("d-none");
    btnLogout.hidden = true;
  }
}

async function iniciarSesion() {
  const inputEmail = document.getElementById("login-email");
  const email = inputEmail ? inputEmail.value.trim() : "";
  if (!email) return alert("Ingresa un correo electrónico (ej: alessandro.aguayo@email.com)");

  try {
    const res = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email })
    });
    const data = await res.json();

    if (!res.ok) return alert(data.error || "Error al iniciar sesión");

    jwtToken = data.access_token;
    localStorage.setItem("jwt_token", jwtToken);
    localStorage.setItem("token", jwtToken);
    actualizarEstadoAuth();
    actualizarEstadoTokenUI();
    alert(`Bienvenido ${data.usuario.nombre}. Token JWT guardado.`);
  } catch (err) {
    alert("Error de conexión con el servidor");
  }
}

function cerrarSesion() {
  jwtToken = "";
  localStorage.removeItem("jwt_token");
  localStorage.removeItem("token");
  actualizarEstadoAuth();
  actualizarEstadoTokenUI();
}

// ==========================================
// 2. MÓDULO HUERTOS
// ==========================================
function limpiarFormularioHuerto() {
  if (!formHuerto) return;
  if (inputIdHuerto) inputIdHuerto.value = "";
  formHuerto.reset();
  if (btnGuardarHuerto) btnGuardarHuerto.textContent = "Guardar huerto";
}

async function cargarHuertos() {
  if (!tablaHuertosBody && !selectHuertoParcela && !filtroHuertoParcela) return;

  try {
    const res = await fetch(API_HUERTOS, {
      method: "GET",
      headers: obtenerHeaders(false)
    });
    const data = await leerRespuestaJSON(res);
    if (!res.ok) throw new Error(data.error || "No se pudieron cargar los huertos");

    const lista = Array.isArray(data) ? data : data.huertos || [];

    poblarSelectsHuertos(lista);

    if (!tablaHuertosBody) return;
    tablaHuertosBody.innerHTML = "";

    if (lista.length === 0) {
      tablaHuertosBody.innerHTML = `
        <tr>
          <td colspan="6">No hay huertos registrados.</td>
        </tr>
      `;
      return;
    }

    lista.forEach((h) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${escaparHTML(h.id_huerto)}</td>
        <td>${escaparHTML(h.nombre)}</td>
        <td>${escaparHTML(h.ubicacion)}</td>
        <td>${escaparHTML(h.superficie_total_m2)}</td>
        <td>${escaparHTML(h.fecha_registro || "")}</td>
        <td>
          <a href="/parcelas?id_huerto=${encodeURIComponent(h.id_huerto)}">Ver parcelas</a>
          <button type="button" data-editar-huerto="${escaparHTML(h.id_huerto)}">Editar</button>
          <button type="button" data-eliminar-huerto="${escaparHTML(h.id_huerto)}">Eliminar</button>
        </td>
      `;
      tablaHuertosBody.appendChild(tr);
    });
  } catch (err) {
    mostrarMensaje(mensajeHuertosEl, err.message, true);
  }
}

function poblarSelectsHuertos(huertos) {
  const params = new URLSearchParams(window.location.search);
  const idHuertoUrl = params.get("id_huerto");

  if (selectHuertoParcela) {
    const valorPrevio = selectHuertoParcela.value;
    selectHuertoParcela.innerHTML = '<option value="">Seleccione un huerto</option>';
    huertos.forEach((h) => {
      const opt = document.createElement("option");
      opt.value = h.id_huerto;
      opt.textContent = h.nombre;
      selectHuertoParcela.appendChild(opt);
    });
    if (valorPrevio) {
      selectHuertoParcela.value = valorPrevio;
    } else if (idHuertoUrl) {
      selectHuertoParcela.value = idHuertoUrl;
    }
  }

  if (filtroHuertoParcela) {
    const filtroPrevio = filtroHuertoParcela.value;
    filtroHuertoParcela.innerHTML = '<option value="">Todos los huertos</option>';
    huertos.forEach((h) => {
      const opt = document.createElement("option");
      opt.value = h.id_huerto;
      opt.textContent = h.nombre;
      filtroHuertoParcela.appendChild(opt);
    });
    if (filtroPrevio) {
      filtroHuertoParcela.value = filtroPrevio;
    } else if (idHuertoUrl) {
      filtroHuertoParcela.value = idHuertoUrl;
    }
  }
}

if (formHuerto) {
  formHuerto.addEventListener("submit", async (e) => {
    e.preventDefault();

    const nombre = inputNombreHuerto ? inputNombreHuerto.value.trim() : "";
    const ubicacion = inputUbicacionHuerto ? inputUbicacionHuerto.value.trim() : "";
    const superficie = inputSuperficieHuerto ? parseFloat(inputSuperficieHuerto.value) : NaN;

    if (!nombre || !ubicacion || Number.isNaN(superficie) || superficie <= 0) {
      mostrarMensaje(mensajeHuertosEl, "Completa nombre, ubicación y una superficie mayor a 0.", true);
      return;
    }

    const payload = {
      nombre,
      ubicacion,
      superficie_total_m2: superficie
    };

    const id = inputIdHuerto ? inputIdHuerto.value.trim() : "";
    const url = id ? `${API_HUERTOS}/${id}` : API_HUERTOS;
    const method = id ? "PUT" : "POST";

    if (btnGuardarHuerto) btnGuardarHuerto.disabled = true;

    try {
      const res = await fetch(url, {
        method,
        headers: obtenerHeaders(true),
        body: JSON.stringify(payload)
      });
      const data = await leerRespuestaJSON(res);
      if (!res.ok) throw new Error(data.error || data.msg || "Error al guardar el huerto");

      mostrarMensaje(mensajeHuertosEl, id ? "Huerto actualizado." : "Huerto creado.");
      limpiarFormularioHuerto();
      await cargarHuertos();
      if (tablaParcelasBody) await cargarParcelas();
    } catch (err) {
      mostrarMensaje(mensajeHuertosEl, err.message, true);
    } finally {
      if (btnGuardarHuerto) btnGuardarHuerto.disabled = false;
    }
  });
}

if (btnCancelarHuerto) {
  btnCancelarHuerto.addEventListener("click", () => {
    limpiarFormularioHuerto();
    mostrarMensaje(mensajeHuertosEl, "");
  });
}

if (tablaHuertosBody) {
  tablaHuertosBody.addEventListener("click", async (e) => {
    const boton = e.target.closest("button");
    if (!boton) return;

    const idEditar = boton.dataset.editarHuerto;
    const idEliminar = boton.dataset.eliminarHuerto;

    if (idEditar) {
      try {
        const res = await fetch(`${API_HUERTOS}/${idEditar}`, {
          method: "GET",
          headers: obtenerHeaders(false)
        });
        const data = await leerRespuestaJSON(res);
        if (!res.ok) throw new Error(data.error || "No se pudo obtener el huerto");

        const h = data.huerto || data;
        if (inputIdHuerto) inputIdHuerto.value = h.id_huerto ?? "";
        if (inputNombreHuerto) inputNombreHuerto.value = h.nombre ?? "";
        if (inputUbicacionHuerto) inputUbicacionHuerto.value = h.ubicacion ?? "";
        if (inputSuperficieHuerto) inputSuperficieHuerto.value = h.superficie_total_m2 ?? "";
        if (btnGuardarHuerto) btnGuardarHuerto.textContent = "Actualizar huerto";
        mostrarMensaje(mensajeHuertosEl, `Editando huerto #${h.id_huerto}`);
      } catch (err) {
        mostrarMensaje(mensajeHuertosEl, err.message, true);
      }
    }

    if (idEliminar) {
      if (!confirm("¿Eliminar este huerto? También se eliminarán sus parcelas.")) return;
      boton.disabled = true;
      try {
        const res = await fetch(`${API_HUERTOS}/${idEliminar}`, {
          method: "DELETE",
          headers: obtenerHeaders(false)
        });
        const data = await leerRespuestaJSON(res);
        if (!res.ok) throw new Error(data.error || data.msg || "No se pudo eliminar el huerto");

        mostrarMensaje(mensajeHuertosEl, "Huerto eliminado.");
        if (inputIdHuerto && inputIdHuerto.value === idEliminar) {
          limpiarFormularioHuerto();
        }
        await cargarHuertos();
        if (tablaParcelasBody) await cargarParcelas();
      } catch (err) {
        mostrarMensaje(mensajeHuertosEl, err.message, true);
        boton.disabled = false;
      }
    }
  });
}

// ==========================================
// 3. MÓDULO PARCELAS
// ==========================================
function limpiarFormularioParcela() {
  if (!formParcela) return;
  const huertoFiltroActual = filtroHuertoParcela ? filtroHuertoParcela.value : "";
  if (inputIdParcela) inputIdParcela.value = "";
  formParcela.reset();
  if (checkDisponibleParcela) checkDisponibleParcela.checked = true;
  if (selectHuertoParcela && huertoFiltroActual) {
    selectHuertoParcela.value = huertoFiltroActual;
  }
  if (btnGuardarParcela) btnGuardarParcela.textContent = "Guardar parcela";
}

async function cargarParcelas() {
  if (!tablaParcelasBody) return;

  try {
    const idFiltro = filtroHuertoParcela ? filtroHuertoParcela.value : "";
    const url = idFiltro ? `${API_PARCELAS}?id_huerto=${encodeURIComponent(idFiltro)}` : API_PARCELAS;

    const res = await fetch(url, {
      method: "GET",
      headers: obtenerHeaders(false)
    });
    const data = await leerRespuestaJSON(res);
    if (!res.ok) throw new Error(data.error || "No se pudieron cargar las parcelas");

    const lista = Array.isArray(data) ? data : data.parcelas || [];
    tablaParcelasBody.innerHTML = "";

    if (lista.length === 0) {
      tablaParcelasBody.innerHTML = `
        <tr>
          <td colspan="7">No hay parcelas registradas.</td>
        </tr>
      `;
      return;
    }

    lista.forEach((p) => {
      const disponibleBool = Boolean(p.disponible);
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${escaparHTML(p.id_parcela)}</td>
        <td>${escaparHTML(p.nombre_huerto || p.id_huerto)}</td>
        <td>${escaparHTML(p.codigo_parcela)}</td>
        <td>${escaparHTML(p.area_m2)}</td>
        <td>${escaparHTML(p.tipo_suelo || "-")}</td>
        <td>${disponibleBool ? "Sí" : "No"}</td>
        <td>
          <button type="button" data-toggle-disponible="${escaparHTML(p.id_parcela)}" data-estado="${disponibleBool}">
            ${disponibleBool ? "Marcar no disp." : "Marcar disp."}
          </button>
          <button type="button" data-editar-parcela="${escaparHTML(p.id_parcela)}">Editar</button>
          <button type="button" data-eliminar-parcela="${escaparHTML(p.id_parcela)}">Eliminar</button>
        </td>
      `;
      tablaParcelasBody.appendChild(tr);
    });
  } catch (err) {
    mostrarMensaje(mensajeParcelasEl, err.message, true);
  }
}

if (filtroHuertoParcela) {
  filtroHuertoParcela.addEventListener("change", cargarParcelas);
}

if (btnCancelarParcela) {
  btnCancelarParcela.addEventListener("click", () => {
    limpiarFormularioParcela();
    mostrarMensaje(mensajeParcelasEl, "");
  });
}

if (formParcela) {
  formParcela.addEventListener("submit", async (e) => {
    e.preventDefault();

    const idHuerto = selectHuertoParcela ? parseInt(selectHuertoParcela.value, 10) : NaN;
    const codigoParcela = inputCodigoParcela ? inputCodigoParcela.value.trim() : "";
    const areaM2 = inputAreaParcela ? parseFloat(inputAreaParcela.value) : NaN;
    const tipoSuelo = inputSueloParcela ? inputSueloParcela.value.trim() || null : null;
    const disponible = checkDisponibleParcela ? checkDisponibleParcela.checked : true;

    if (Number.isNaN(idHuerto) || !codigoParcela || Number.isNaN(areaM2) || areaM2 <= 0) {
      mostrarMensaje(mensajeParcelasEl, "Selecciona un huerto, código y un área mayor a 0.", true);
      return;
    }

    const payload = {
      id_huerto: idHuerto,
      codigo_parcela: codigoParcela,
      area_m2: areaM2,
      tipo_suelo: tipoSuelo,
      disponible
    };

    const id = inputIdParcela ? inputIdParcela.value.trim() : "";
    const url = id ? `${API_PARCELAS}/${id}` : API_PARCELAS;
    const method = id ? "PUT" : "POST";

    if (btnGuardarParcela) btnGuardarParcela.disabled = true;

    try {
      const res = await fetch(url, {
        method,
        headers: obtenerHeaders(true),
        body: JSON.stringify(payload)
      });
      const data = await leerRespuestaJSON(res);
      if (!res.ok) throw new Error(data.error || data.msg || "Error al guardar la parcela");

      mostrarMensaje(mensajeParcelasEl, id ? "Parcela actualizada." : "Parcela creada.");
      limpiarFormularioParcela();
      await cargarParcelas();
    } catch (err) {
      mostrarMensaje(mensajeParcelasEl, err.message, true);
    } finally {
      if (btnGuardarParcela) btnGuardarParcela.disabled = false;
    }
  });
}

if (tablaParcelasBody) {
  tablaParcelasBody.addEventListener("click", async (e) => {
    const boton = e.target.closest("button");
    if (!boton) return;

    const idToggle = boton.dataset.toggleDisponible;
    const idEditar = boton.dataset.editarParcela;
    const idEliminar = boton.dataset.eliminarParcela;

    if (idToggle) {
      const estadoActual = boton.dataset.estado === "true";
      boton.disabled = true;
      try {
        const res = await fetch(`${API_PARCELAS}/${idToggle}`, {
          method: "PATCH",
          headers: obtenerHeaders(true),
          body: JSON.stringify({ disponible: !estadoActual })
        });
        const data = await leerRespuestaJSON(res);
        if (!res.ok) throw new Error(data.error || data.msg || "No se pudo cambiar disponibilidad");

        mostrarMensaje(mensajeParcelasEl, "Disponibilidad actualizada.");
        await cargarParcelas();
      } catch (err) {
        mostrarMensaje(mensajeParcelasEl, err.message, true);
        boton.disabled = false;
      }
    }

    if (idEditar) {
      try {
        const res = await fetch(`${API_PARCELAS}/${idEditar}`, {
          method: "GET",
          headers: obtenerHeaders(false)
        });
        const data = await leerRespuestaJSON(res);
        if (!res.ok) throw new Error(data.error || "No se pudo obtener la parcela");

        const p = data.parcela || data;
        if (inputIdParcela) inputIdParcela.value = p.id_parcela ?? "";
        if (selectHuertoParcela) selectHuertoParcela.value = p.id_huerto ?? "";
        if (inputCodigoParcela) inputCodigoParcela.value = p.codigo_parcela ?? "";
        if (inputAreaParcela) inputAreaParcela.value = p.area_m2 ?? "";
        if (inputSueloParcela) inputSueloParcela.value = p.tipo_suelo ?? "";
        if (checkDisponibleParcela) checkDisponibleParcela.checked = Boolean(p.disponible);
        if (btnGuardarParcela) btnGuardarParcela.textContent = "Actualizar parcela";
        mostrarMensaje(mensajeParcelasEl, `Editando parcela #${p.id_parcela}`);
      } catch (err) {
        mostrarMensaje(mensajeParcelasEl, err.message, true);
      }
    }

    if (idEliminar) {
      if (!confirm("¿Eliminar esta parcela?")) return;
      boton.disabled = true;
      try {
        const res = await fetch(`${API_PARCELAS}/${idEliminar}`, {
          method: "DELETE",
          headers: obtenerHeaders(false)
        });
        const data = await leerRespuestaJSON(res);
        if (!res.ok) throw new Error(data.error || data.msg || "No se pudo eliminar la parcela");

        mostrarMensaje(mensajeParcelasEl, "Parcela eliminada.");
        if (inputIdParcela && inputIdParcela.value === idEliminar) {
          limpiarFormularioParcela();
        }
        await cargarParcelas();
      } catch (err) {
        mostrarMensaje(mensajeParcelasEl, err.message, true);
        boton.disabled = false;
      }
    }
  });
}

// ==========================================
// 4. CRUD DE COSECHAS (MÓDULO COMPAÑERO)
// ==========================================
async function cargarCosechas() {
  const tbody = document.getElementById("tabla-cosechas");
  if (!tbody) return;

  try {
    const res = await fetch("/api/cosechas");
    const cosechas = await res.json();

    if (cosechas.length === 0) {
      tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">No hay cosechas registradas.</td></tr>';
      return;
    }

    tbody.innerHTML = cosechas
      .map(
        (c) => `
        <tr>
          <td>${c.id_cosecha}</td>
          <td><strong>${escaparHTML(c.huerto)}</strong><br><small class="text-muted">Parcela: ${escaparHTML(c.codigo_parcela)}</small></td>
          <td><span class="badge bg-info text-dark">${escaparHTML(c.cultivo)}</span></td>
          <td>${formatearFecha(c.fecha_cosecha)}</td>
          <td class="fw-bold">${c.cantidad_cosechada} ${escaparHTML(c.unidad)}</td>
          <td>${escaparHTML(c.observaciones || "-")}</td>
          <td>
            <button class="btn btn-warning btn-sm" onclick='editarCosecha(${JSON.stringify(c)})'>Editar</button>
            <button class="btn btn-danger btn-sm" onclick="eliminarCosecha(${c.id_cosecha})">Eliminar</button>
          </td>
        </tr>
      `
      )
      .join("");
  } catch (err) {
    tbody.innerHTML = '<tr><td colspan="7" class="text-center text-danger">Error al cargar cosechas.</td></tr>';
  }
}

const formCosecha = document.getElementById("form-cosecha");
if (formCosecha) {
  formCosecha.addEventListener("submit", async (e) => {
    e.preventDefault();
    const tokenActual = localStorage.getItem("jwt_token") || localStorage.getItem("token") || jwtToken;
    if (!tokenActual) return alert("Debes obtener un Token JWT arriba antes de guardar cambios.");

    const idCosecha = document.getElementById("id_cosecha").value;
    const payload = {
      id_siembra: parseInt(document.getElementById("id_siembra").value, 10),
      fecha_cosecha: document.getElementById("fecha_cosecha").value,
      cantidad_cosechada: parseFloat(document.getElementById("cantidad_cosechada").value),
      unidad: document.getElementById("unidad").value,
      observaciones: document.getElementById("observaciones").value,
      finalizar_siembra: document.getElementById("finalizar_siembra").checked
    };

    const url = idCosecha ? `/api/cosechas/${idCosecha}` : "/api/cosechas";
    const method = idCosecha ? "PUT" : "POST";

    try {
      const res = await fetch(url, {
        method,
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${tokenActual}`
        },
        body: JSON.stringify(payload)
      });
      const data = await res.json();

      if (!res.ok) return alert(data.error || data.msg || "Error al guardar (verifica tu token JWT)");

      alert(data.mensaje);
      resetearFormulario();
      cargarCosechas();
      generarReporte();
    } catch (err) {
      alert("Error de red al guardar cosecha");
    }
  });
}

function editarCosecha(c) {
  document.getElementById("titulo-form").textContent = `Editar Cosecha #${c.id_cosecha}`;
  document.getElementById("id_cosecha").value = c.id_cosecha;
  document.getElementById("id_siembra").value = c.id_siembra;
  document.getElementById("grupo-id-siembra").classList.add("d-none");
  document.getElementById("grupo-finalizar").classList.add("d-none");
  document.getElementById("fecha_cosecha").value = formatearFecha(c.fecha_cosecha);
  document.getElementById("cantidad_cosechada").value = c.cantidad_cosechada;
  document.getElementById("unidad").value = c.unidad;
  document.getElementById("observaciones").value = c.observaciones || "";
  document.getElementById("btn-guardar").textContent = "Actualizar Cosecha";
  document.getElementById("btn-cancelar").classList.remove("d-none");
}

function resetearFormulario() {
  if (!formCosecha) return;
  formCosecha.reset();
  document.getElementById("id_cosecha").value = "";
  document.getElementById("titulo-form").textContent = "Registrar Nueva Cosecha";
  document.getElementById("grupo-id-siembra").classList.remove("d-none");
  document.getElementById("grupo-finalizar").classList.remove("d-none");
  document.getElementById("btn-guardar").textContent = "Guardar Cosecha";
  document.getElementById("btn-cancelar").classList.add("d-none");
}

async function eliminarCosecha(id) {
  const tokenActual = localStorage.getItem("jwt_token") || localStorage.getItem("token") || jwtToken;
  if (!tokenActual) return alert("Debes obtener un Token JWT arriba antes de eliminar.");
  if (!confirm(`¿Seguro que deseas eliminar la cosecha #${id}?`)) return;

  try {
    const res = await fetch(`/api/cosechas/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${tokenActual}` }
    });
    const data = await res.json();

    if (!res.ok) return alert(data.error || data.msg || "No se pudo eliminar");

    alert(data.mensaje);
    cargarCosechas();
    generarReporte();
  } catch (err) {
    alert("Error al eliminar cosecha");
  }
}

// ==========================================
// 5. HISTORIAL POR PARCELA (MÓDULO COMPAÑERO)
// ==========================================
async function consultarHistorialParcela() {
  const inputParcela = document.getElementById("buscar-id-parcela");
  const tbody = document.getElementById("tabla-historial");
  if (!inputParcela || !tbody) return;

  const idParcela = inputParcela.value;
  if (!idParcela) return alert("Ingresa un ID de parcela");

  try {
    const res = await fetch(`/api/cosechas/parcela/${idParcela}`);
    const datos = await res.json();

    if (datos.length === 0) {
      tbody.innerHTML =
        '<tr><td colspan="8" class="text-center text-muted">No hay historial de cosechas para esta parcela.</td></tr>';
      return;
    }

    tbody.innerHTML = datos
      .map(
        (d) => `
        <tr>
          <td><strong>${escaparHTML(d.parcela)}</strong></td>
          <td>${escaparHTML(d.huerto)}</td>
          <td>${escaparHTML(d.cultivo)}</td>
          <td>${formatearFecha(d.fecha_siembra)}</td>
          <td><span class="badge bg-secondary">${escaparHTML(d.estado_siembra)}</span></td>
          <td>${formatearFecha(d.fecha_cosecha)}</td>
          <td class="fw-bold">${d.cantidad_cosechada} ${escaparHTML(d.unidad)}</td>
          <td>${escaparHTML(d.observaciones || "-")}</td>
        </tr>
      `
      )
      .join("");
  } catch (err) {
    tbody.innerHTML = '<tr><td colspan="8" class="text-center text-danger">Error al consultar historial.</td></tr>';
  }
}

// ==========================================
// 6. REPORTES DE PRODUCCIÓN (MÓDULO COMPAÑERO)
// ==========================================
async function generarReporte() {
  const tbody = document.getElementById("tabla-reportes");
  if (!tbody) return;

  const inicio = document.getElementById("rep-fecha-inicio").value;
  const fin = document.getElementById("rep-fecha-fin").value;
  const idCultivo = document.getElementById("rep-id-cultivo").value;

  const params = new URLSearchParams();
  if (inicio && fin) {
    params.append("fecha_inicio", inicio);
    params.append("fecha_fin", fin);
  }
  if (idCultivo) params.append("id_cultivo", idCultivo);

  try {
    const res = await fetch(`/api/reportes/produccion?${params.toString()}`);
    const reporte = await res.json();

    if (reporte.length === 0) {
      tbody.innerHTML =
        '<tr><td colspan="5" class="text-center text-muted">No hay datos de producción para los filtros seleccionados.</td></tr>';
      return;
    }

    tbody.innerHTML = reporte
      .map(
        (r) => `
        <tr>
          <td class="fw-bold">${escaparHTML(r.cultivo)}</td>
          <td>${escaparHTML(r.variedad || "-")}</td>
          <td>${r.total_cosechas}</td>
          <td class="text-success fw-bold">${r.produccion_total}</td>
          <td>${escaparHTML(r.unidad)}</td>
        </tr>
      `
      )
      .join("");
  } catch (err) {
    tbody.innerHTML = '<tr><td colspan="5" class="text-center text-danger">Error al generar reporte.</td></tr>';
  }
}

// ==========================================
// 7. MÓDULO CRUD COMPLETO DE CULTIVOS (NUEVO COMPAÑERO)
// ==========================================
function actualizarEstadoTokenUI() {
  let p = document.getElementById("estadoToken");
  if (!p) return;
  let token = localStorage.getItem("token") || localStorage.getItem("jwt_token") || jwtToken;
  p.textContent = token
    ? "Estado JWT: Token activo guardado en el navegador."
    : "Estado JWT: Sin token (inicia sesión arriba para poder usar POST).";
}

function iniciarSesionCultivos() {
  let username = document.getElementById("loginUser").value.trim();
  let password = document.getElementById("loginPass").value;

  fetch("/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username: username, password: password })
  })
    .then((res) => res.json())
    .then((data) => {
      if (data.access_token) {
        jwtToken = data.access_token;
        localStorage.setItem("token", data.access_token);
        localStorage.setItem("jwt_token", data.access_token);
        alert("Sesión iniciada. Token guardado.");
        actualizarEstadoTokenUI();
        actualizarEstadoAuth();
      } else {
        alert(data.error || "Error al iniciar sesión");
      }
    })
    .catch((err) => {
      console.log(err);
      alert("Error de conexión con el servidor");
    });
}

function cerrarSesionCultivos() {
  jwtToken = "";
  localStorage.removeItem("token");
  localStorage.removeItem("jwt_token");
  actualizarEstadoTokenUI();
  actualizarEstadoAuth();
  alert("Token eliminado del navegador.");
}

// GET /api/cultivos
function listarCultivosPagina() {
  let tabla = document.getElementById("tablaCultivosCrud");
  if (!tabla) return;

  fetch("/api/cultivos")
    .then((res) => res.json())
    .then((data) => {
      tabla.innerHTML = "";
      for (let i = 0; i < data.length; i++) {
        let c = data[i];
        let fila = tabla.insertRow();
        fila.insertCell().textContent = c.id_cultivo;
        fila.insertCell().textContent = c.nombre;
        fila.insertCell().textContent = c.variedad || "-";
        fila.insertCell().textContent = c.dias_cosecha;
        fila.insertCell().textContent = c.descripcion || "-";

        let celda = fila.insertCell();

        let btnPut = document.createElement("button");
        btnPut.type = "button";
        btnPut.textContent = "Editar (PUT)";
        btnPut.onclick = function () {
          document.getElementById("putId").value = c.id_cultivo;
          document.getElementById("putNombre").value = c.nombre;
          document.getElementById("putVariedad").value = c.variedad || "";
          document.getElementById("putDias").value = c.dias_cosecha;
          document.getElementById("putDescripcion").value = c.descripcion || "";
        };
        celda.appendChild(btnPut);

        celda.appendChild(document.createTextNode(" | "));

        let btnPatch = document.createElement("button");
        btnPatch.type = "button";
        btnPatch.textContent = "Parchear (PATCH)";
        btnPatch.onclick = function () {
          document.getElementById("patchId").value = c.id_cultivo;
        };
        celda.appendChild(btnPatch);

        celda.appendChild(document.createTextNode(" | "));

        let btnDelete = document.createElement("button");
        btnDelete.type = "button";
        btnDelete.textContent = "Eliminar (DELETE)";
        btnDelete.onclick = function () {
          eliminarCultivoDelete(c.id_cultivo);
        };
        celda.appendChild(btnDelete);
      }
    })
    .catch((err) => console.log(err));
}

// GET /api/cultivos/<id>
function buscarCultivoPorId() {
  let id = document.getElementById("buscarCultivoId").value;
  let salida = document.getElementById("resultadoCultivoId");

  if (!id || Number(id) <= 0) {
    alert("Ingrese un ID válido");
    return;
  }

  fetch("/api/cultivos/" + id)
    .then(async (res) => {
      let data = await res.json();
      if (!res.ok) throw new Error(data.error || "Cultivo no encontrado");
      return data;
    })
    .then((c) => {
      salida.style.whiteSpace = "pre-line";
      salida.textContent =
        "ID: " + c.id_cultivo + "\n" +
        "Nombre: " + c.nombre + "\n" +
        "Variedad: " + (c.variedad || "-") + "\n" +
        "Días de cosecha: " + c.dias_cosecha + "\n" +
        "Descripción: " + (c.descripcion || "-");
    })
    .catch((err) => {
      salida.textContent = err.message;
    });
}

// POST /api/cultivos
function crearCultivoPost() {
  let nombre = document.getElementById("postNombre").value.trim();
  let variedad = document.getElementById("postVariedad").value.trim();
  let dias_cosecha = Number(document.getElementById("postDias").value);
  let descripcion = document.getElementById("postDescripcion").value.trim();

  if (!nombre || !Number.isInteger(dias_cosecha) || dias_cosecha <= 0) {
    alert("El nombre es obligatorio y los días de cosecha deben ser mayores a 0");
    return;
  }

  let token = localStorage.getItem("token") || localStorage.getItem("jwt_token") || jwtToken;

  fetch("/api/cultivos", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Authorization": "Bearer " + token
    },
    body: JSON.stringify({
      nombre: nombre,
      variedad: variedad || null,
      dias_cosecha: dias_cosecha,
      descripcion: descripcion || null
    })
  })
    .then((res) => res.json())
    .then((data) => {
      if (data.error || data.msg) {
        alert(data.error || data.msg);
      } else {
        alert(data.mensaje + " (ID: " + data.id_cultivo + ")");
        document.getElementById("postNombre").value = "";
        document.getElementById("postVariedad").value = "";
        document.getElementById("postDias").value = 60;
        document.getElementById("postDescripcion").value = "";
        listarCultivosPagina();
      }
    })
    .catch((err) => {
      console.log(err);
      alert("Error de conexión con el servidor");
    });
}

// PUT /api/cultivos/<id>
function modificarCultivoPut() {
  let id = Number(document.getElementById("putId").value);
  let nombre = document.getElementById("putNombre").value.trim();
  let variedad = document.getElementById("putVariedad").value.trim();
  let dias_cosecha = Number(document.getElementById("putDias").value);
  let descripcion = document.getElementById("putDescripcion").value.trim();

  if (!id || !nombre || !Number.isInteger(dias_cosecha) || dias_cosecha <= 0) {
    alert("Complete ID, nombre y días de cosecha válidos para PUT");
    return;
  }

  fetch("/api/cultivos/" + id, {
    method: "PUT",
    headers: obtenerHeaders(true),
    body: JSON.stringify({
      nombre: nombre,
      variedad: variedad || null,
      dias_cosecha: dias_cosecha,
      descripcion: descripcion || null
    })
  })
    .then((res) => res.json())
    .then((data) => {
      if (data.error) {
        alert(data.error);
      } else {
        alert(data.mensaje);
        listarCultivosPagina();
      }
    })
    .catch((err) => {
      console.log(err);
      alert("Error al ejecutar PUT");
    });
}

// PATCH /api/cultivos/<id>
function actualizarCultivoPatch() {
  let id = Number(document.getElementById("patchId").value);
  let nombre = document.getElementById("patchNombre").value.trim();
  let variedad = document.getElementById("patchVariedad").value.trim();
  let diasStr = document.getElementById("patchDias").value;
  let descripcion = document.getElementById("patchDescripcion").value.trim();

  if (!id) {
    alert("Ingrese el ID del cultivo para PATCH");
    return;
  }

  let payload = {};
  if (nombre !== "") payload.nombre = nombre;
  if (variedad !== "") payload.variedad = variedad;
  if (diasStr !== "") payload.dias_cosecha = Number(diasStr);
  if (descripcion !== "") payload.descripcion = descripcion;

  if (Object.keys(payload).length === 0) {
    alert("Llene al menos un campo para actualizar con PATCH");
    return;
  }

  fetch("/api/cultivos/" + id, {
    method: "PATCH",
    headers: obtenerHeaders(true),
    body: JSON.stringify(payload)
  })
    .then((res) => res.json())
    .then((data) => {
      if (data.error) {
        alert(data.error);
      } else {
        alert(data.mensaje);
        document.getElementById("patchNombre").value = "";
        document.getElementById("patchVariedad").value = "";
        document.getElementById("patchDias").value = "";
        document.getElementById("patchDescripcion").value = "";
        listarCultivosPagina();
      }
    })
    .catch((err) => {
      console.log(err);
      alert("Error al ejecutar PATCH");
    });
}

// DELETE /api/cultivos/<id>
function eliminarCultivoDelete(id) {
  if (!confirm("¿Seguro que deseas eliminar el cultivo ID " + id + "?")) return;

  fetch("/api/cultivos/" + id, {
    method: "DELETE",
    headers: obtenerHeaders(false)
  })
    .then((res) => res.json())
    .then((data) => {
      if (data.error) {
        alert(data.error);
      } else {
        alert(data.mensaje);
        listarCultivosPagina();
      }
    })
    .catch((err) => {
      console.log(err);
      alert("Error al ejecutar DELETE");
    });
}

// ==========================================
// 8. INICIALIZACIÓN UNIFICADA
// ==========================================
document.addEventListener("DOMContentLoaded", async () => {
  const btnLogin = document.getElementById("btn-login");
  const btnLogout = document.getElementById("btn-logout");
  if (btnLogin) btnLogin.addEventListener("click", iniciarSesion);
  if (btnLogout) btnLogout.addEventListener("click", cerrarSesion);
  
  actualizarEstadoAuth();
  actualizarEstadoTokenUI();
  await cargarHuertos();
  if (tablaParcelasBody) {
    await cargarParcelas();
  }
  await cargarCosechas();
  await generarReporte();
  listarCultivosPagina();
});







const API_USUARIOS = "/api/usuarios";

function limpiarFormularioUsuario() {
  const form = document.getElementById("form-usuario");
  if (!form) return;

  form.reset();
  const idInput = document.getElementById("id_usuario");
  const titulo = document.getElementById("titulo-form-usuario");
  const btnGuardar = document.getElementById("btn-guardar-usuario");
  const btnCancelar = document.getElementById("btn-cancelar-usuario");

  if (idInput) idInput.value = "";
  if (titulo) titulo.textContent = "Registrar Usuario";
  if (btnGuardar) btnGuardar.textContent = "Guardar usuario";
  if (btnCancelar) btnCancelar.classList.add("d-none");
}

async function cargarUsuarios() {
  const tbody = document.getElementById("tabla-usuarios");
  const msgEl = document.getElementById("mensaje-usuario");
  if (!tbody) return;

  try {
    const res = await fetch(API_USUARIOS, {
      method: "GET",
      headers: obtenerHeaders(false)
    });
    const data = await leerRespuestaJSON(res);
    if (!res.ok) throw new Error(data.error || data.msg || "No se pudieron cargar los usuarios");

    const lista = Array.isArray(data) ? data : data.usuarios || [];
    if (lista.length === 0) {
      tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted">No hay usuarios registrados.</td></tr>';
      return;
    }

    tbody.innerHTML = lista
      .map(
        (u) => `
        <tr>
          <td>${escaparHTML(u.id)}</td>
          <td>${escaparHTML(u.nombre)}</td>
          <td>${escaparHTML(u.apellido)}</td>
          <td>${escaparHTML(u.email || "-")}</td>
          <td>${escaparHTML(u.telefono || "-")}</td>
          <td>${escaparHTML(formatearFecha(u.fecha_nacimiento))}</td>
          <td>${escaparHTML(u.genero || "-")}</td>
          <td>
            <button type="button" class="btn btn-sm btn-warning" onclick="editarUsuario(${Number(u.id)})">Editar</button>
            <button type="button" class="btn btn-sm btn-danger" onclick="eliminarUsuario(${Number(u.id)})">Eliminar</button>
          </td>
        </tr>
      `
      )
      .join("");
  } catch (err) {
    mostrarMensaje(msgEl, err.message, true);
  }
}

async function editarUsuario(id) {
  const msgEl = document.getElementById("mensaje-usuario");
  try {
    const res = await fetch(`${API_USUARIOS}/${id}`, {
      method: "GET",
      headers: obtenerHeaders(false)
    });
    const data = await leerRespuestaJSON(res);
    if (!res.ok) throw new Error(data.error || data.msg || "No se pudo obtener el usuario");

    const u = data.usuario || data;
    document.getElementById("id_usuario").value = u.id ?? "";
    document.getElementById("nombre_usuario").value = u.nombre ?? "";
    document.getElementById("apellido_usuario").value = u.apellido ?? "";
    document.getElementById("email_usuario").value = u.email ?? "";
    document.getElementById("telefono_usuario").value = u.telefono ?? "";
    document.getElementById("fecha_nacimiento_usuario").value = u.fecha_nacimiento
      ? formatearFecha(u.fecha_nacimiento)
      : "";
    document.getElementById("genero_usuario").value = u.genero ?? "";

    document.getElementById("titulo-form-usuario").textContent = `Editar Usuario #${u.id}`;
    document.getElementById("btn-guardar-usuario").textContent = "Actualizar usuario";
    document.getElementById("btn-cancelar-usuario").classList.remove("d-none");
    mostrarMensaje(msgEl, `Editando usuario #${u.id}`);
  } catch (err) {
    mostrarMensaje(msgEl, err.message, true);
  }
}

const formUsuario = document.getElementById("form-usuario");
if (formUsuario) {
  formUsuario.addEventListener("submit", async (e) => {
    e.preventDefault();
    const msgEl = document.getElementById("mensaje-usuario");
    const btnGuardar = document.getElementById("btn-guardar-usuario");

    const id = document.getElementById("id_usuario").value.trim();
    const payload = {
      nombre: document.getElementById("nombre_usuario").value.trim(),
      apellido: document.getElementById("apellido_usuario").value.trim(),
      email: document.getElementById("email_usuario").value.trim() || null,
      telefono: document.getElementById("telefono_usuario").value.trim() || null,
      fecha_nacimiento: document.getElementById("fecha_nacimiento_usuario").value || null,
      genero: document.getElementById("genero_usuario").value || null
    };

    const url = id ? `${API_USUARIOS}/${id}` : API_USUARIOS;
    const method = id ? "PUT" : "POST";

    if (btnGuardar) btnGuardar.disabled = true;

    try {
      const res = await fetch(url, {
        method,
        headers: obtenerHeaders(true),
        body: JSON.stringify(payload)
      });
      const data = await leerRespuestaJSON(res);
      if (!res.ok) throw new Error(data.error || data.msg || "Error al guardar usuario");

      mostrarMensaje(msgEl, id ? "Usuario actualizado." : "Usuario creado.");
      limpiarFormularioUsuario();
      await cargarUsuarios();
    } catch (err) {
      mostrarMensaje(msgEl, err.message, true);
    } finally {
      if (btnGuardar) btnGuardar.disabled = false;
    }
  });
}

async function eliminarUsuario(id) {
  const msgEl = document.getElementById("mensaje-usuario");
  if (!confirm(`¿Eliminar al usuario #${id}?`)) return;

  try {
    const res = await fetch(`${API_USUARIOS}/${id}`, {
      method: "DELETE",
      headers: obtenerHeaders(false)
    });
    const data = await leerRespuestaJSON(res);
    if (!res.ok) throw new Error(data.error || data.msg || "No se pudo eliminar el usuario");

    mostrarMensaje(msgEl, "Usuario eliminado.");
    const idActual = document.getElementById("id_usuario")?.value;
    if (idActual && String(idActual) === String(id)) {
      limpiarFormularioUsuario();
    }
    await cargarUsuarios();
  } catch (err) {
    mostrarMensaje(msgEl, err.message, true);
  }
}