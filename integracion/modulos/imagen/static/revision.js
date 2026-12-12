(() => {
  const ui = id => document.getElementById('rev-' + id);
  const soloClips = ui('live').dataset.soloClips === '1';
  const label = {adaptativo:'Adaptativo', gamma:'Gamma', clahe:'CLAHE'};
  const objetos = {'cell phone':'Celular', backpack:'Mochila', handbag:'Bolso',
    suitcase:'Maleta', bottle:'Botella', cup:'Taza', chair:'Silla'};
  const posturas = {de_pie:'De pie', erguida:'De pie', inclinada:'Inclinada',
    agachada_o_sentada:'Sentada o agachada', horizontal:'Horizontal',
    no_disponible:'Modelo sin cargar', no_evaluable:'No evaluable'};
  const reglas = {postura_horizontal_posible:'Posible horizontal',
    inclinacion_para_revision:'Inclinación para revisar',
    sin_indicio_suficiente:'Sin indicio geométrico suficiente', no_evaluable:'No evaluable'};
  const fuentes = {yolo:'Detección global', solo_pose:'Localizada por articulaciones',
    roi_pose:'Articulaciones en región de interés', roi_yolo:'Detección en región de interés'};
  const contacto = {si:'Indicio de contacto', no:'Sin indicio de contacto', no_evaluable:'No evaluable'};
  const stages = [...ui('stages').querySelectorAll('[data-rev-stage]')];
  const panels = [...document.querySelectorAll('[data-rev-panel]')];
  const paraRevision = foto => foto.personas.some(p =>
    ['inclinacion_para_revision', 'postura_horizontal_posible'].includes(p.postura_reglas_pose));
  const numero = new Intl.NumberFormat('es-PE', {maximumFractionDigits:2});
  let stage = 'optica';
  let shown, chosen = 0, recent, busy = false, recorder, timer, lastFid = '', high = false;
  let retry, epoch = 0, urls = [], triggerPreview, sampleRequest = 0;
  function say(text, desdeVideo = false) {
    ui('state').textContent = text;
    const estadoVideo = document.getElementById('video-clip-state');
    if (estadoVideo && desdeVideo) {
      estadoVideo.hidden = false;
      estadoVideo.textContent = text;
    }
  }
  function url(blob) { const ref = URL.createObjectURL(blob); urls.push(ref); return ref; }
  function jsonLink(id, obj, name) {
    ui(id).href = url(new Blob([JSON.stringify(obj, null, 2)], {type:'application/json'}));
    ui(id).download = name;
  }
  function enable() {
    ui('mark').disabled = busy || !recent || typeof MediaRecorder === 'undefined';
    ui('open-camera').hidden = soloClips || Boolean(recent);
    ui('file').disabled = busy;
    ui('interval').disabled = busy;
    ui('example').disabled = busy;
    ui('retry').hidden = busy || !retry;
    if (soloClips) return;
    const camera = typeof MediaRecorder === 'undefined'
      ? 'Este navegador no admite la grabación. Puedes abrir un clip guardado.'
      : recent ? 'Cámara de Video activa. La captura guarda los cuatro segundos siguientes.'
        : 'Conecta la cámara en Video en vivo para capturar. También puedes abrir un clip guardado.';
    if (ui('camera').textContent !== camera) ui('camera').textContent = camera;
  }
  function medida(valor, unidad = '') {
    return Number.isFinite(valor) ? numero.format(valor) + unidad : 'Sin dato';
  }
  function datos(lista, valores) {
    lista.replaceChildren();
    for (const [nombre, valor] of valores) {
      const fila = document.createElement('div');
      const dt = document.createElement('dt'), dd = document.createElement('dd');
      dt.textContent = nombre;
      dd.textContent = valor;
      fila.append(dt, dd);
      lista.append(fila);
    }
  }
  function comparacion(destino, tratamiento, filas) {
    const table = document.createElement('table');
    const head = table.createTHead().insertRow();
    for (const title of ['Medida','Original',tratamiento,'Cambio']) {
      const th = document.createElement('th');
      th.scope = 'col';
      th.textContent = title;
      head.append(th);
    }
    const body = table.createTBody();
    for (const [name, original, treated] of filas) {
      const row = body.insertRow();
      const heading = document.createElement('th');
      heading.scope = 'row';
      heading.textContent = name;
      row.append(heading);
      const cambio = Number.isFinite(original) && Number.isFinite(treated) ? treated - original : null;
      for (const value of [original, treated, cambio]) row.insertCell().textContent = medida(value);
    }
    ui(destino).replaceChildren(table);
  }
  function mostrarEtapa(views) {
    for (const boton of stages) boton.setAttribute('aria-pressed', String(boton.dataset.revStage === stage));
    for (const panel of panels) panel.hidden = panel.dataset.revPanel !== stage;
    const mode = ui('mode').value;
    const vistas = {
      mejora:[views.variantes[mode].imagen, 'Tratamiento ' + label[mode]],
      deteccion:[views.anotado, 'Detecciones del flujo adaptativo'],
      entorno:[views.calidad_adaptada?.contornos, 'Mapa de contornos'],
      postura:[views.anotado, 'Articulaciones del flujo adaptativo']
    };
    const [imagen, titulo] = vistas[stage] || [];
    ui('comparison').hidden = !imagen;
    if (imagen) {
      ui('marked').src = imagen;
      ui('marked').alt = titulo;
      ui('caption').textContent = titulo;
    }
  }
  function snapshot(index) {
    chosen = index;
    const f = shown.evidencia.fotogramas[index], views = shown.muestras[index];
    const mode = ui('mode').value, a = views.variantes.original, b = views.variantes[mode];
    if (ui('original').getAttribute('src') !== a.imagen) ui('original').src = a.imagen;
    ui('cue').hidden = !paraRevision(f);
    const medidas = [
      ['Luminosidad media','luminosidad'],
      ['Contraste','contraste'],
      ['Nitidez estimada','nitidez_laplaciana']
    ];
    const energia = f.calidad?.energia_alta_frecuencia;
    datos(ui('optics'), [
      ...medidas.map(([nombre, campo]) => [nombre, medida(f.calidad?.[campo] ?? a.medidas[campo])]),
      ['Detalle fino (energía de alta frecuencia)', medida(energia == null ? null : energia * 100, ' %')]
    ]);
    ui('ops').textContent = b.operaciones.length
      ? 'Se aplicó ' + b.operaciones.map(op => op.startsWith('clahe') ? 'CLAHE' : op).join(', ') + '. El original sigue disponible para comparar.'
      : 'Se conservaron los píxeles originales en este instante.';
    comparacion('optics-table', label[mode], medidas.map(([nombre, campo]) =>
      [nombre, a.medidas[campo], b.medidas[campo]]));

    const descartes = views.falsos_positivos?.length || 0;
    ui('discards').hidden = descartes === 0;
    ui('discards').textContent = descartes ? 'Detecciones descartadas dentro de un cartel reconocido: ' + descartes + '.' : '';
    const soloPose = f.personas.filter(p => p.origen === 'solo_pose' || p.origen === 'roi_pose').length;
    ui('association').textContent = f.personas.length
      ? 'Personas localizadas en el flujo adaptativo: ' + f.personas.length + '. Solo por articulaciones: ' + soloPose + '.'
      : 'El flujo adaptativo no localizó personas en este instante.';
    const count = (v, name) => v.detecciones.filter(obj => obj.clase === name).length;
    comparacion('metrics', label[mode], Object.entries({person:'Persona', ...objetos})
      .map(([clase, nombre]) => [nombre, count(a, clase), count(b, clase)]));

    const escena = f.escena;
    const calibrada = escena?.origen_zona === 'calibracion_manual';
    datos(ui('scene'), [
      ['Calibración del encuadre', calibrada ? 'Aplicada' : 'Sin calibración'],
      ['Líneas de escalón', Number.isFinite(escena?.lineas_escalon_detectadas)
        ? medida(escena.lineas_escalon_detectadas) : 'No evaluables'],
      ['Referencia de pasamanos', escena?.pasamanos ? 'Disponible' : 'No disponible']
    ]);
    ui('contour-note').textContent = views.calidad_adaptada?.contornos
      ? 'El mapa muestra bordes. La medición de líneas en la escalera requiere una zona calibrada.'
      : 'Esta muestra guardada no incluye un mapa de contornos. Analiza un clip para verlo.';
    ui('personas').replaceChildren();
    for (const [i,p] of f.personas.entries()) {
      const ficha = document.createElement('article');
      const titulo = document.createElement('h4');
      const lista = document.createElement('dl');
      titulo.textContent = 'Persona ' + (i + 1) + ' · ' + (fuentes[p.origen] || 'Origen sin dato');
      lista.className = 'rev-data';
      const enMano = (p.objetos_en_mano || []).map(o => objetos[o.clase] || o.clase).join(', ');
      datos(lista, [
        ['Clase estimada', posturas[p.postura_clasificador] || 'Sin dato'],
        ['Regla geométrica', reglas[p.postura_reglas_pose] || 'Sin dato'],
        ['Inclinación del torso', medida(p.inclinacion_torso_grados, '°')],
        ['Pasamanos', contacto[p.contacto_pasamanos] || 'Sin dato'],
        ['Objetos cerca de la mano', enMano || 'Sin asociación registrada']
      ]);
      ficha.append(titulo, lista);
      ui('personas').append(ficha);
    }
    if (!f.personas.length) ui('personas').textContent = 'Sin personas localizadas en este instante.';
    ui('detail').textContent = JSON.stringify({segundo_s:f.segundo_s, calidad:f.calidad,
      restauracion:f.restauracion, escena:f.escena, personas:f.personas, objetos:f.objetos, cajas_tratamiento:b.detecciones},null,2);
    ui('limits').textContent = shown.evidencia.limitaciones.join(' ');
    [...ui('times').children].forEach((btn,i) => btn.setAttribute('aria-pressed',String(i === index)));
    mostrarEtapa(views);
  }
  function display(data, name, video, originImage) {
    urls.forEach(URL.revokeObjectURL); urls = [];
    shown = data;
    ui('result').hidden = false;
    stage = 'optica';
    ui('mode').value = 'adaptativo';
    const origen = {archivo:'Archivo local', manual:'Marcado manual en Video',
      senal_alta:'Captura automática de Video', ejemplo:'Muestra preanalizada'};
    const motivo = data.enlace_video.motivo;
    ui('origin').textContent = [origen[motivo], motivo === 'archivo' ? name : '',
      medida(data.evidencia.clip.duracion_s, ' s'), data.evidencia.fotogramas.length + ' instantes']
      .filter(Boolean).join(' · ');
    ui('contract').textContent = 'POST /api/imagen/v1/revision · Contrato de salida '
      + data.evidencia.schema_version + ' · Clip ' + data.evidencia.clip.clip_id
      + '. Disponible para un consumidor de Predicción. Recepción en Predicción pendiente de validar.';
    ui('playback').hidden = !video;
    if (video) ui('recording').src = url(video);
    else { ui('recording').removeAttribute('src'); ui('recording').load(); }
    ui('times').replaceChildren();
    data.evidencia.fotogramas.forEach((f,i) => {
      const btn = document.createElement('button'); btn.type = 'button'; btn.textContent = f.segundo_s + ' s';
      if (paraRevision(f)) {
        btn.classList.add('rev-review');
        btn.setAttribute('aria-label', btn.textContent + ', para revisión');
      }
      btn.onclick = () => snapshot(i); ui('times').append(btn);
    });
    const trace = data.enlace_video.disparo;
    ui('trigger').hidden = !trace;
    const alta = Boolean(trace && data.enlace_video.motivo === 'senal_alta');
    ui('trigger').classList.toggle('rev-alert', alta);
    ui('trigger-caption').textContent = alta ? 'Disparo de señal alta de Video' : 'Fotograma de referencia de Video';
    triggerPreview = originImage;
    if (trace && originImage) {
      const pic = new Image(); pic.onload = () => {
        if (triggerPreview !== originImage) return;
        const canvas = ui('canvas'); canvas.width = trace.ancho; canvas.height = trace.alto;
        const ctx = canvas.getContext('2d'); ctx.drawImage(pic,0,0,canvas.width,canvas.height);
        ctx.strokeStyle = '#36e1ab'; ctx.lineWidth = 3;
        for (const c of trace.cajas) {
          const [x,y,r,b] = c.bbox_xyxy_px; ctx.strokeRect(x,y,r-x,b-y);
        }
      }; pic.src = typeof originImage === 'string' ? originImage : url(originImage);
      const timing = data.enlace_video.motivo === 'ejemplo'
        ? 'Reproducción del segundo ' + data.enlace_video.segundo_referencia_s + ' enviada al motor de Video.'
        : 'El clip comienza después de este fotograma.';
      ui('trigger-text').textContent = 'Video · fotograma ' + trace.frame_id + ' · ' + trace.ancho + ' × ' + trace.alto + ' px · ' + trace.cajas.length + ' cajas. ' + timing;
    }
    jsonLink('json',data.evidencia,data.evidencia.clip.clip_id + '-evidencia.json');
    const comparacion = data.muestras.map((m,i) => ({
      segundo_s:data.evidencia.fotogramas[i].segundo_s,
      tratamientos:Object.fromEntries(Object.entries(m.variantes).map(([k,v]) => [k,{medidas:v.medidas, operaciones:v.operaciones, detecciones:v.detecciones}]))
    }));
    jsonLink('link',{...data.enlace_video, comparacion},data.evidencia.clip.clip_id + '-comparacion.json');
    snapshot(0);
  }
  async function example() {
    const version = ++sampleRequest;
    try {
      const data = window.casoImagen || await (async () => {
        const r = await fetch('/modulos/imagen/static/caso-pasamano.json');
        if (r.status === 404) {
          ui('live').open = true;
          throw Error('Abre un clip local o conecta la cámara de Video para comparar un fotograma.');
        }
        if (!r.ok) throw Error('No se pudo cargar el caso de muestra.');
        return r.json();
      })();
      if (version !== sampleRequest || busy) return;
      const ref = data.evidencia.fotogramas.findIndex(f => f.segundo_s === data.enlace_video.segundo_referencia_s);
      display(data,data.enlace_video.origen || 'Muestra preanalizada',null,data.muestras[ref]?.variantes.original.imagen);
      snapshot(Math.min(2,data.muestras.length-1));
      say('Caso preanalizado. Elige un instante para revisar sus etapas.');
    } catch (e) { if (version === sampleRequest) say(e.message); }
  }
  async function submit(input) {
    sampleRequest++; busy = true; retry = null; enable();
    say('Imagen está midiendo los fotogramas y comparando los tratamientos…');
    const form = new FormData();
    form.set('clip',input.file,input.filename); form.set('motivo',input.reason);
    form.set('intervalo_s',input.intervalo);
    if (input.trigger) form.set('disparo',JSON.stringify(input.trigger.meta));
    try {
      const r = await fetch('/api/imagen/v1/revision',{method:'POST',body:form});
      const data = await r.json();
      if (!r.ok) throw Error(data.error || 'No se pudo analizar el clip.');
      display(data,input.name,input.file,input.trigger?.blob);
      const estadosWeb = {
        encolada: 'Indicio en cola para la bandeja web.',
        sin_indicio: 'No se observó una postura horizontal repetida.',
        error: 'El clip se analizó, pero no se pudo guardar la alerta web.'
      };
      say(estadosWeb[data.enlace_video.alerta_web?.estado] ||
        'Análisis terminado. El clip está listo para revisar en Imagen.', Boolean(input.trigger));
    } catch (e) { retry = input; say(e.message, Boolean(input.trigger)); }
    finally { busy = false; enable(); }
  }
  function capture(reason) {
    if (!recent || busy) return;
    const origin = recent, session = epoch;
    try {
      if (!window.MediaRecorder) throw Error('Este navegador no admite grabación. Puedes abrir un clip local.');
      const stream = new MediaStream(origin.stream.getVideoTracks());
      const type = ['video/webm;codecs=vp8','video/mp4','video/webm'].find(t => MediaRecorder.isTypeSupported(t));
      if (!type) throw Error('Este navegador no ofrece MP4 o WebM. Puedes abrir un clip local.');
      const rec = new MediaRecorder(stream,{mimeType:type,videoBitsPerSecond:1800000});
      const chunks = []; let failed = false;
      rec.ondataavailable = evt => { if (evt.data.size) chunks.push(evt.data); };
      rec.onerror = () => { failed = true; say('La cámara no pudo grabar el clip.', true); };
      rec.onstop = () => {
        if (session !== epoch) return;
        clearTimeout(timer); recorder = null;
        if (failed || !chunks.length) { busy = false; enable(); say('Clip vacío o interrumpido. Vuelve a marcarlo.', true); return; }
        const file = new Blob(chunks,{type}); const ext = type.includes('mp4') ? 'mp4' : 'webm';
        submit({file,filename:'captura.'+ext,reason,intervalo:ui('interval').value,trigger:origin,
          name:reason==='manual'?'Marcado por el operador':'Cambio a señal alta de Video'});
      };
      rec.start(); recorder = rec; busy = true; retry = null; sampleRequest++; enable();
      say('Grabando los cuatro segundos posteriores a la selección…');
      timer = setTimeout(() => { if (rec.state !== 'inactive') rec.stop(); },4000);
    } catch (e) { busy = false; enable(); say(e.message); }
  }
  window.revisionImagen = {
    observar(d,blob,stream) {
      if (!stream || !d.size || d.pendiente || String(d.frame_id) === lastFid) return;
      lastFid = String(d.frame_id);
      recent = {blob,stream,meta:{frame_id:d.frame_id,size:d.size,detections:(d.detections||[]).map(obj => ({class_name:obj.class_name,bbox:obj.bbox,track_id:obj.track_id}))}};
      const nowHigh = d.riesgo === 'ALTO', rising = nowHigh && !high;
      high = nowHigh; enable();
      if (rising && ui('auto').checked && !busy) capture('senal_alta');
    },
    detener() {
      epoch++; recent = null; high = false; lastFid = ''; clearTimeout(timer);
      if (recorder) {
        if (recorder.state !== 'inactive') recorder.stop();
        recorder = null; busy = false; say('Grabación interrumpida al detener la cámara.', true);
      }
      enable();
    }
  };
  ui('stages').addEventListener('click', event => {
    const button = event.target.closest('[data-rev-stage]');
    if (!button || !shown) return;
    stage = button.dataset.revStage;
    mostrarEtapa(shown.muestras[chosen]);
  });
  ui('example').onclick = example; ui('mode').onchange = () => { if (shown) snapshot(chosen); };
  ui('mark').onclick = () => capture('manual'); ui('retry').onclick = () => { if (retry) submit(retry); };
  ui('file').onchange = e => {
    const file = e.target.files[0]; e.target.value = '';
    if (!file) return;
    if (file.size > 18*1024*1024) { say('El clip supera 18 MB.'); return; }
    submit({file,filename:file.name,reason:'archivo',intervalo:ui('interval').value,name:file.name});
  };
  if (window.casoImagen) { ui('live').hidden = true; ui('example').hidden = true; }
  enable(); example();
})();
