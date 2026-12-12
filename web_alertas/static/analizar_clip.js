const formulario = document.querySelector('#analizar-clip');
const video = document.querySelector('#video-clip');
const estado = document.querySelector('#estado-clip');
const galeria = document.querySelector('#revision-propia');
const fotogramas = document.querySelector('#fotogramas-clip');
const conteo = document.querySelector('#conteo-clip');
let fuente;
if (location.hash === '#carga-clip') formulario.closest('details').open = true;
window.addEventListener('hashchange', () => {
  if (location.hash === '#carga-clip') formulario.closest('details').open = true;
});
const paquete = 'https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.21';
const modelo = 'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task';
const pasoS = 0.25;

function esperar(evento, accion) {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => terminar(new Error('El navegador tardó demasiado en leer el video.')), 12000);
    const listo = () => terminar();
    const error = () => terminar(new Error('El navegador no pudo reproducir el video.'));
    function terminar(fallo) {
      clearTimeout(timeout);
      video.removeEventListener(evento, listo);
      video.removeEventListener('error', error);
      if (fallo) reject(fallo);
      else resolve();
    }
    video.addEventListener(evento, listo, {once: true});
    video.addEventListener('error', error, {once: true});
    accion();
  });
}

async function convertir(archivo) {
  const datos = new FormData();
  datos.append('clip', archivo, archivo.name);
  const r = await fetch('/api/v1/clips/compatible', {
    method: 'POST', body: datos,
    headers: {'X-CSRF-Token': document.querySelector('#panel').dataset.csrf},
    signal: AbortSignal.timeout(70000)
  });
  if (!r.ok) {
    const respuesta = await r.json().catch(() => ({}));
    throw new Error(respuesta.error || `No se pudo preparar la copia compatible (${r.status}).`);
  }
  return r.blob();
}

function posturaHorizontal(puntos, ancho, alto) {
  if (!puntos) return null;
  const cuerpo = [11, 12, 23, 24].map((i) => puntos[i]);
  if (cuerpo.some((p) => !p || p.visibility < 0.55)) return null;
  const [h1, h2, c1, c2] = cuerpo;
  const dx = (h1.x + h2.x - c1.x - c2.x) * ancho;
  const dy = (h1.y + h2.y - c1.y - c2.y) * alto;
  if (Math.abs(dx) <= Math.max(1.4 * Math.abs(dy), ancho * 0.04)) return null;
  const visibles = puntos.slice(11).filter((p) => p.visibility >= 0.55);
  const xs = visibles.map((p) => p.x);
  const ys = visibles.map((p) => p.y);
  const caja = [Math.max(0, Math.min(...xs)), Math.max(0, Math.min(...ys)),
    Math.min(1, Math.max(...xs)), Math.min(1, Math.max(...ys))];
  const w = (caja[2] - caja[0]) * ancho;
  const h = (caja[3] - caja[1]) * alto;
  return h > 0 && w > 1.05 * h ? caja : null;
}

function coincide(a, b) {
  const area = ([x1, y1, x2, y2]) => Math.max(0, x2 - x1) * Math.max(0, y2 - y1);
  const interseccion = area([Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])]);
  return interseccion >= 0.3 * (area(a) + area(b) - interseccion);
}

function evidencia(caja) {
  const mini = document.createElement('canvas');
  mini.width = 90;
  mini.height = Math.max(1, Math.round(90 * video.videoHeight / video.videoWidth));
  mini.getContext('2d').drawImage(video, 0, 0, mini.width, mini.height);
  const foto = document.createElement('canvas');
  foto.width = 630;
  foto.height = mini.height * 7;
  const ctx = foto.getContext('2d');
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(mini, 0, 0, foto.width, foto.height);
  ctx.strokeStyle = '#ffc14b';
  ctx.lineWidth = 4;
  ctx.strokeRect(caja[0] * foto.width, caja[1] * foto.height,
    (caja[2] - caja[0]) * foto.width, (caja[3] - caja[1]) * foto.height);
  return foto.toDataURL('image/jpeg', 0.78).split(',')[1];
}

function miniatura(segundo, caja, persona) {
  const vista = document.createElement('canvas');
  const escala = Math.min(1, 240 / Math.max(video.videoWidth, video.videoHeight));
  vista.width = Math.max(1, Math.round(video.videoWidth * escala));
  vista.height = Math.max(1, Math.round(video.videoHeight * escala));
  const ctx = vista.getContext('2d');
  ctx.drawImage(video, 0, 0, vista.width, vista.height);
  if (caja) {
    ctx.strokeStyle = '#ffbf3d';
    ctx.lineWidth = 3;
    ctx.strokeRect(caja[0] * vista.width, caja[1] * vista.height,
      (caja[2] - caja[0]) * vista.width, (caja[3] - caja[1]) * vista.height);
  }
  const boton = document.createElement('button');
  boton.type = 'button';
  boton.disabled = true;
  if (caja) boton.dataset.indicio = '';
  const imagen = new Image();
  imagen.alt = '';
  imagen.src = vista.toDataURL('image/jpeg', 0.72);
  const detalle = document.createElement('small');
  detalle.textContent = caja ? 'Postura horizontal' : persona ? 'Persona localizada' : 'Sin pose localizada';
  boton.append(imagen, `${segundo.toFixed(2)} s`, detalle);
  boton.onclick = () => {
    video.pause();
    video.currentTime = segundo;
    fotogramas.querySelector('[aria-current]')?.removeAttribute('aria-current');
    boton.setAttribute('aria-current', 'true');
  };
  fotogramas.append(boton);
}

async function enviarIndicio(archivo, ubicacion, indicio) {
  const huella = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', await archivo.arrayBuffer())),
    (v) => v.toString(16).padStart(2, '0')).join('');
  const r = await fetch('/api/v1/alertas/clip', {
    method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRF-Token': document.querySelector('#panel').dataset.csrf},
    body: JSON.stringify({huella, ubicacion, segundo: indicio.segundo, imagen_jpeg: indicio.imagen})
  });
  if (!r.ok) throw new Error('Se revisó el clip, pero no se pudo entregar la alerta. Reintenta con el mismo archivo.');
  return (await r.json()).creado;
}

formulario.addEventListener('submit', async (evento) => {
  evento.preventDefault();
  const archivo = formulario.elements.video.files[0];
  const ubicacion = formulario.elements.ubicacion.value.trim();
  if (!ubicacion || !archivo?.size || archivo.size > 18 * 1024 * 1024) {
    estado.textContent = 'Indica una ubicación y selecciona un video de hasta 18 MB.';
    return;
  }
  const boton = formulario.querySelector('button');
  if (fuente) URL.revokeObjectURL(fuente);
  fuente = URL.createObjectURL(archivo);
  video.pause();
  video.controls = false;
  video.hidden = true;
  galeria.hidden = true;
  fotogramas.replaceChildren();
  conteo.textContent = '';
  let detector;
  boton.disabled = true;
  try {
    estado.textContent = 'Preparando el video y el modelo de postura…';
    try {
      await esperar('loadeddata', () => { video.src = fuente; });
    } catch {
      estado.textContent = 'Preparando una copia compatible del video…';
      const copia = await convertir(archivo);
      URL.revokeObjectURL(fuente);
      fuente = URL.createObjectURL(copia);
      await esperar('loadeddata', () => { video.src = fuente; });
    }
    video.hidden = false;
    if (!Number.isFinite(video.duration) || video.duration < pasoS) {
      throw new Error('Selecciona un video reproducible de al menos 0,25 segundos.');
    }
    const fin = Math.min(video.duration, 10.5);
    const {FilesetResolver, PoseLandmarker} = await import(`${paquete}/vision_bundle.mjs`);
    detector = await PoseLandmarker.createFromOptions(await FilesetResolver.forVisionTasks(`${paquete}/wasm`), {
      baseOptions: {modelAssetPath: modelo, delegate: 'CPU'}, runningMode: 'VIDEO', numPoses: 1
    });
    let anterior, indicio;
    let poses = 0;
    galeria.hidden = false;
    for (let segundo = 0; segundo < fin; segundo += pasoS) {
      estado.textContent = `Analizando ${segundo.toFixed(2)} s…`;
      if (video.currentTime !== segundo) await esperar('seeked', () => { video.currentTime = segundo; });
      const puntos = detector.detectForVideo(video, segundo * 1000).landmarks[0];
      const caja = posturaHorizontal(puntos, video.videoWidth, video.videoHeight);
      if (puntos) poses++;
      miniatura(segundo, caja, Boolean(puntos));
      if (!indicio && anterior && caja && coincide(anterior, caja)) {
        indicio = {segundo, imagen: evidencia(caja)};
      }
      anterior = caja;
      conteo.textContent = `${fotogramas.childElementCount} cuadros revisados · ${poses} con una pose localizada.`;
    }
    if (indicio) {
      estado.textContent = await enviarIndicio(archivo, ubicacion, indicio)
        ? `Indicio a los ${indicio.segundo.toFixed(2)} s. Se registró en la bandeja.` : 'La alerta de este clip ya está registrada.';
    } else {
      estado.textContent = poses ? 'El clip se analizó sin encontrar una postura horizontal repetida.'
        : 'El clip se analizó, pero el modelo no pudo localizar una pose.';
    }
  } catch (error) {
    estado.textContent = error.message || 'No se pudo completar el análisis.';
  } finally {
    detector?.close();
    video.controls = true;
    fotogramas.querySelectorAll('button').forEach((item) => { item.disabled = false; });
    fotogramas.querySelector('button')?.click();
    boton.disabled = false;
  }
});
