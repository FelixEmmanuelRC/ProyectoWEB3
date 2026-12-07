let jwtToken = localStorage.getItem('jwt_token') || '';

document.addEventListener('DOMContentLoaded', () => {
    actualizarEstadoAuth();
    cargarCosechas();
    generarReporte();
});

// ==========================================
// 1. AUTENTICACIÓN JWT
// ==========================================
function actualizarEstadoAuth() {
    const alerta = document.getElementById('alerta-jwt');
    const badge = document.getElementById('estado-token');
    const btnLogout = document.getElementById('btn-logout');

    if (jwtToken) {
        alerta.className = 'alert alert-success d-flex justify-content-between align-items-center py-2';
        alerta.firstElementChild.innerHTML = '🔓 <strong>Autenticado con JWT:</strong> Operaciones POST, PUT y DELETE habilitadas.';
        badge.className = 'badge bg-success';
        badge.textContent = 'Token Activo';
        btnLogout.classList.remove('d-none');
    } else {
        alerta.className = 'alert alert-warning d-flex justify-content-between align-items-center py-2';
        alerta.firstElementChild.innerHTML = '🔒 <strong>Modo lectura:</strong> Inicia sesión con un correo registrado para obtener tu token JWT.';
        badge.className = 'badge bg-secondary';
        badge.textContent = 'Sin Token';
        btnLogout.classList.add('d-none');
    }
}

async function iniciarSesion() {
    const email = document.getElementById('login-email').value.trim();
    if (!email) return alert('Ingresa un correo electrónico (ej: alessandro.aguayo@email.com)');

    try {
        const res = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email })
        });
        const data = await res.json();

        if (!res.ok) return alert(data.error || 'Error al iniciar sesión');

        jwtToken = data.access_token;
        localStorage.setItem('jwt_token', jwtToken);
        actualizarEstadoAuth();
        alert(`Bienvenido ${data.usuario.nombre}. Token JWT guardado.`);
    } catch (err) {
        alert('Error de conexión con el servidor');
    }
}

function cerrarSesion() {
    jwtToken = '';
    localStorage.removeItem('jwt_token');
    actualizarEstadoAuth();
}

function formatearFecha(fechaStr) {
    if (!fechaStr) return '-';
    const fecha = new Date(fechaStr);
    return isNaN(fecha) ? fechaStr : fecha.toISOString().split('T')[0];
}

// ==========================================
// 2. CRUD DE COSECHAS (GET, POST, PUT, DELETE)
// ==========================================
async function cargarCosechas() {
    const tbody = document.getElementById('tabla-cosechas');
    try {
        const res = await fetch('/api/cosechas');
        const cosechas = await res.json();

        if (cosechas.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center text-muted">No hay cosechas registradas.</td></tr>';
            return;
        }

        tbody.innerHTML = cosechas.map(c => `
            <tr>
                <td>${c.id_cosecha}</td>
                <td><strong>${c.huerto}</strong><br><small class="text-muted">Parcela: ${c.codigo_parcela}</small></td>
                <td><span class="badge bg-info text-dark">${c.cultivo}</span></td>
                <td>${formatearFecha(c.fecha_cosecha)}</td>
                <td class="fw-bold">${c.cantidad_cosechada} ${c.unidad}</td>
                <td>${c.observaciones || '-'}</td>
                <td>
                    <button class="btn btn-warning btn-sm" onclick='editarCosecha(${JSON.stringify(c)})'>Editar</button>
                    <button class="btn btn-danger btn-sm" onclick="eliminarCosecha(${c.id_cosecha})">Eliminar</button>
                </td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center text-danger">Error al cargar cosechas.</td></tr>';
    }
}

document.getElementById('form-cosecha').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!jwtToken) return alert('Debes obtener un Token JWT arriba antes de guardar cambios.');

    const idCosecha = document.getElementById('id_cosecha').value;
    const payload = {
        id_siembra: parseInt(document.getElementById('id_siembra').value),
        fecha_cosecha: document.getElementById('fecha_cosecha').value,
        cantidad_cosechada: parseFloat(document.getElementById('cantidad_cosechada').value),
        unidad: document.getElementById('unidad').value,
        observaciones: document.getElementById('observaciones').value,
        finalizar_siembra: document.getElementById('finalizar_siembra').checked
    };

    const url = idCosecha ? `/api/cosechas/${idCosecha}` : '/api/cosechas';
    const method = idCosecha ? 'PUT' : 'POST';

    try {
        const res = await fetch(url, {
            method,
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${jwtToken}`
            },
            body: JSON.stringify(payload)
        });
        const data = await res.json();

        if (!res.ok) return alert(data.error || data.msg || 'Error al guardar (verifica tu token JWT)');

        alert(data.mensaje);
        resetearFormulario();
        cargarCosechas();
        generarReporte();
    } catch (err) {
        alert('Error de red al guardar cosecha');
    }
});

function editarCosecha(c) {
    document.getElementById('titulo-form').textContent = `Editar Cosecha #${c.id_cosecha}`;
    document.getElementById('id_cosecha').value = c.id_cosecha;
    document.getElementById('id_siembra').value = c.id_siembra;
    document.getElementById('grupo-id-siembra').classList.add('d-none');
    document.getElementById('grupo-finalizar').classList.add('d-none');
    document.getElementById('fecha_cosecha').value = formatearFecha(c.fecha_cosecha);
    document.getElementById('cantidad_cosechada').value = c.cantidad_cosechada;
    document.getElementById('unidad').value = c.unidad;
    document.getElementById('observaciones').value = c.observaciones || '';
    document.getElementById('btn-guardar').textContent = 'Actualizar Cosecha';
    document.getElementById('btn-cancelar').classList.remove('d-none');
}

function resetearFormulario() {
    document.getElementById('form-cosecha').reset();
    document.getElementById('id_cosecha').value = '';
    document.getElementById('titulo-form').textContent = 'Registrar Nueva Cosecha';
    document.getElementById('grupo-id-siembra').classList.remove('d-none');
    document.getElementById('grupo-finalizar').classList.remove('d-none');
    document.getElementById('btn-guardar').textContent = 'Guardar Cosecha';
    document.getElementById('btn-cancelar').classList.add('d-none');
}

async function eliminarCosecha(id) {
    if (!jwtToken) return alert('Debes obtener un Token JWT arriba antes de eliminar.');
    if (!confirm(`¿Seguro que deseas eliminar la cosecha #${id}?`)) return;

    try {
        const res = await fetch(`/api/cosechas/${id}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${jwtToken}` }
        });
        const data = await res.json();

        if (!res.ok) return alert(data.error || data.msg || 'No se pudo eliminar');

        alert(data.mensaje);
        cargarCosechas();
        generarReporte();
    } catch (err) {
        alert('Error al eliminar cosecha');
    }
}

// ==========================================
// 3. HISTORIAL POR PARCELA
// ==========================================
async function consultarHistorialParcela() {
    const idParcela = document.getElementById('buscar-id-parcela').value;
    const tbody = document.getElementById('tabla-historial');
    if (!idParcela) return alert('Ingresa un ID de parcela');

    try {
        const res = await fetch(`/api/cosechas/parcela/${idParcela}`);
        const datos = await res.json();

        if (datos.length === 0) {
            tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted">No hay historial de cosechas para esta parcela.</td></tr>';
            return;
        }

        tbody.innerHTML = datos.map(d => `
            <tr>
                <td><strong>${d.parcela}</strong></td>
                <td>${d.huerto}</td>
                <td>${d.cultivo}</td>
                <td>${formatearFecha(d.fecha_siembra)}</td>
                <td><span class="badge bg-secondary">${d.estado_siembra}</span></td>
                <td>${formatearFecha(d.fecha_cosecha)}</td>
                <td class="fw-bold">${d.cantidad_cosechada} ${d.unidad}</td>
                <td>${d.observaciones || '-'}</td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-danger">Error al consultar historial.</td></tr>';
    }
}

// ==========================================
// 4. REPORTES DE PRODUCCIÓN
// ==========================================
async function generarReporte() {
    const inicio = document.getElementById('rep-fecha-inicio').value;
    const fin = document.getElementById('rep-fecha-fin').value;
    const idCultivo = document.getElementById('rep-id-cultivo').value;
    const tbody = document.getElementById('tabla-reportes');

    const params = new URLSearchParams();
    if (inicio && fin) {
        params.append('fecha_inicio', inicio);
        params.append('fecha_fin', fin);
    }
    if (idCultivo) params.append('id_cultivo', idCultivo);

    try {
        const res = await fetch(`/api/reportes/produccion?${params.toString()}`);
        const reporte = await res.json();

        if (reporte.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No hay datos de producción para los filtros seleccionados.</td></tr>';
            return;
        }

        tbody.innerHTML = reporte.map(r => `
            <tr>
                <td class="fw-bold">${r.cultivo}</td>
                <td>${r.variedad || '-'}</td>
                <td>${r.total_cosechas}</td>
                <td class="text-success fw-bold">${r.produccion_total}</td>
                <td>${r.unidad}</td>
            </tr>
        `).join('');
    } catch (err) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-danger">Error al generar reporte.</td></tr>';
    }
}