const API_HUERTOS = "/api/huertos";
const API_PARCELAS = "/api/parcelas";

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
  const token = localStorage.getItem("token");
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

// ==========================================
// MÓDULO HUERTOS
// ==========================================
function limpiarFormularioHuerto() {
  if (!formHuerto) return;
  if (inputIdHuerto) inputIdHuerto.value = "";
  formHuerto.reset();
  if (btnGuardarHuerto) btnGuardarHuerto.textContent = "Guardar huerto";
}

async function cargarHuertos() {
  try {
    const res = await fetch(API_HUERTOS, {
      method: "GET",
      headers: obtenerHeaders(false)
    });
    const data = await leerRespuestaJSON(res);
    if (!res.ok) throw new Error(data.error || "No se pudieron cargar los huertos");

    const lista = Array.isArray(data) ? data : data.huertos || [];

    // Poblar selects de parcelas si existen en la página actual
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
      if (!res.ok) throw new Error(data.error || "Error al guardar el huerto");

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
        if (!res.ok) throw new Error(data.error || "No se pudo eliminar el huerto");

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
// MÓDULO PARCELAS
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
      if (!res.ok) throw new Error(data.error || "Error al guardar la parcela");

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
        if (!res.ok) throw new Error(data.error || "No se pudo cambiar disponibilidad");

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
        if (!res.ok) throw new Error(data.error || "No se pudo eliminar la parcela");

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
// INICIALIZACIÓN
// ==========================================
document.addEventListener("DOMContentLoaded", async () => {
  await cargarHuertos();
  if (tablaParcelasBody) {
    await cargarParcelas();
  }
});