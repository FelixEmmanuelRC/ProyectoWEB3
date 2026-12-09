//-------------------CULTIVOS
// --- MÓDULO CRUD COMPLETO DE CULTIVOS (GET, POST, PUT, PATCH, DELETE) ---

function actualizarEstadoTokenUI() {
    let p = document.getElementById("estadoToken");
    if (!p) return;
    let token = localStorage.getItem("token");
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
        .then(res => res.json())
        .then(data => {
            if (data.access_token) {
                localStorage.setItem("token", data.access_token);
                alert("Sesión iniciada. Token guardado.");
                actualizarEstadoTokenUI();
            } else {
                alert(data.error || "Error al iniciar sesión");
            }
        })
        .catch(err => {
            console.log(err);
            alert("Error de conexión con el servidor");
        });
}

function cerrarSesionCultivos() {
    localStorage.removeItem("token");
    actualizarEstadoTokenUI();
    alert("Token eliminado del navegador.");
}

// GET /api/cultivos
function listarCultivosPagina() {
    let tabla = document.getElementById("tablaCultivosCrud");
    if (!tabla) return;

    fetch("/api/cultivos")
        .then(res => res.json())
        .then(data => {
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
        .catch(err => console.log(err));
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
        .then(async res => {
            let data = await res.json();
            if (!res.ok) throw new Error(data.error || "Cultivo no encontrado");
            return data;
        })
        .then(c => {
            salida.style.whiteSpace = "pre-line";
            salida.textContent =
                "ID: " + c.id_cultivo + "\n" +
                "Nombre: " + c.nombre + "\n" +
                "Variedad: " + (c.variedad || "-") + "\n" +
                "Días de cosecha: " + c.dias_cosecha + "\n" +
                "Descripción: " + (c.descripcion || "-");
        })
        .catch(err => {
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

    let token = localStorage.getItem("token");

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
        .then(res => res.json())
        .then(data => {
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
        .catch(err => {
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
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            nombre: nombre,
            variedad: variedad || null,
            dias_cosecha: dias_cosecha,
            descripcion: descripcion || null
        })
    })
        .then(res => res.json())
        .then(data => {
            if (data.error) {
                alert(data.error);
            } else {
                alert(data.mensaje);
                listarCultivosPagina();
            }
        })
        .catch(err => {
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
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    })
        .then(res => res.json())
        .then(data => {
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
        .catch(err => {
            console.log(err);
            alert("Error al ejecutar PATCH");
        });
}

// DELETE /api/cultivos/<id>
function eliminarCultivoDelete(id) {
    if (!confirm("¿Seguro que deseas eliminar el cultivo ID " + id + "?")) return;

    fetch("/api/cultivos/" + id, {
        method: "DELETE"
    })
        .then(res => res.json())
        .then(data => {
            if (data.error) {
                alert(data.error);
            } else {
                alert(data.mensaje);
                listarCultivosPagina();
            }
        })
        .catch(err => {
            console.log(err);
            alert("Error al ejecutar DELETE");
        });
}