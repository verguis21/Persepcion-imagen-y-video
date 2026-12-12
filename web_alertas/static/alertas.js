const panel = document.querySelector('#panel');
const nodo = (id) => document.getElementById(id);
const nombres = {pendiente: 'Pendiente', confirmada: 'Confirmada', descartada: 'Descartada'};
const formatoFecha = new Intl.DateTimeFormat('es-PE', {dateStyle: 'short', timeStyle: 'medium'});
let alertas = [];
let elegida;
let conocidos;
let ocupado = false;

function detalle(alerta) {
  nodo('detalle').hidden = !alerta;
  nodo('vacio').hidden = Boolean(alerta);
  if (!alerta) return;
  nodo('motivo').textContent = alerta.motivo;
  nodo('estado').dataset.estado = alerta.estado;
  nodo('estado').textContent = nombres[alerta.estado];
  nodo('ubicacion').textContent = `${alerta.ubicacion} · ${alerta.camara}`;
  nodo('fecha').textContent = `${formatoFecha.format(new Date(alerta.ocurrio))} · Severidad ${alerta.severidad}`;
  nodo('prueba').hidden = alerta.origen !== 'prueba';
  const imagen = `/api/v1/alertas/${encodeURIComponent(alerta.id)}/imagen`;
  if (nodo('fotograma').getAttribute('src') !== imagen) nodo('fotograma').src = imagen;
  nodo('acciones').hidden = alerta.estado !== 'pendiente';
}

function vista() {
  const estado = nodo('filtro').value;
  const visibles = alertas.filter((a) => estado === 'todas' || a.estado === estado);
  if (!visibles.some((a) => a.id === elegida)) elegida = visibles[0]?.id;
  nodo('cantidad').textContent = `${visibles.length} de ${alertas.length}`;
  nodo('lista').replaceChildren();
  if (!visibles.length) {
    const mensaje = document.createElement('li');
    mensaje.textContent = 'Sin alertas en esta vista.';
    nodo('lista').append(mensaje);
  }
  for (const alerta of visibles) {
    const fila = document.createElement('li');
    const boton = document.createElement('button');
    boton.className = 'evento';
    boton.setAttribute('aria-current', String(elegida === alerta.id));
    boton.textContent = alerta.motivo;
    const resumen = document.createElement('small');
    resumen.textContent = `${alerta.ubicacion} · ${nombres[alerta.estado]}`;
    boton.append(resumen);
    boton.onclick = () => { elegida = alerta.id; nodo('resultado').textContent = ''; vista(); };
    fila.append(boton);
    nodo('lista').append(fila);
  }
  detalle(visibles.find((a) => a.id === elegida));
}

async function actualizar() {
  try {
    const respuesta = await fetch('/api/v1/alertas');
    if (respuesta.status === 401) { location.reload(); return; }
    if (!respuesta.ok) throw new Error('Sin conexión');
    const datos = (await respuesta.json()).alertas;
    const nuevas = conocidos ? datos.filter((a) => !conocidos.has(a.id)) : [];
    conocidos = new Set(datos.map((a) => a.id));
    if (nuevas.length) {
      nodo('aviso').textContent = nuevas.length === 1 ? `Nueva alerta · ${nuevas[0].ubicacion}` : `${nuevas.length} alertas nuevas`;
      nodo('aviso').hidden = false;
    }
    if (JSON.stringify(alertas) !== JSON.stringify(datos) || !nodo('lista').childElementCount) {
      alertas = datos;
      vista();
    }
    nodo('conexion').textContent = '● En línea';
  } catch {
    nodo('conexion').textContent = 'Reconectando…';
  }
}

nodo('filtro').onchange = () => { nodo('resultado').textContent = ''; vista(); };
nodo('acciones').onclick = async (evento) => {
  const estado = evento.target.dataset.estado;
  if (!estado || !elegida || ocupado) return;
  ocupado = true;
  const botones = nodo('acciones').querySelectorAll('button');
  botones.forEach((b) => { b.disabled = true; });
  try {
    const respuesta = await fetch(`/api/v1/alertas/${encodeURIComponent(elegida)}/revision`, {
      method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRF-Token': panel.dataset.csrf},
      body: JSON.stringify({estado}),
    });
    const dato = await respuesta.json();
    nodo('resultado').textContent = respuesta.ok ? 'Revisión registrada.' : dato.error;
    await actualizar();
  } catch {
    nodo('resultado').textContent = 'No se pudo registrar la revisión. Inténtalo de nuevo.';
  } finally {
    ocupado = false;
    botones.forEach((b) => { b.disabled = false; });
  }
};

async function sondear() {
  await actualizar();
  setTimeout(sondear, 5000);
}
sondear();
