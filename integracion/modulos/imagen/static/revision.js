(() => {
  const ui = id => document.getElementById('rev-' + id);
  const label = {adaptativo:'Adaptativo', gamma:'Gamma', clahe:'CLAHE'};
  const objetos = {'cell phone':'Celular', backpack:'Mochila', handbag:'Bolso',
    suitcase:'Maleta', bottle:'Botella', cup:'Taza', chair:'Silla'};
  const posturas = {de_pie:'De pie', erguida:'De pie', inclinada:'De pie',
    agachada_o_sentada:'Sentada o agachada', horizontal:'Horizontal para revisión'};
  const paraRevision = foto => foto.personas.some(p =>
    ['inclinacion_para_revision', 'postura_horizontal_posible'].includes(p.postura_reglas_pose));
  const numero = new Intl.NumberFormat('es-PE', {maximumFractionDigits:2});
  let shown, chosen = 0, recent, busy = false, recorder, timer, lastFid = '', high = false;
  let retry, epoch = 0, urls = [], triggerPreview, sampleRequest = 0;
  const say = text => { ui('state').textContent = text; };
  function url(blob) { const ref = URL.createObjectURL(blob); urls.push(ref); return ref; }
  function jsonLink(id, obj, name) {
    ui(id).href = url(new Blob([JSON.stringify(obj, null, 2)], {type:'application/json'}));
    ui(id).download = name;
  }
  function enable() {
    ui('mark').disabled = busy || !recent || typeof MediaRecorder === 'undefined';
    ui('file').disabled = busy;
    ui('interval').disabled = busy;
    ui('example').disabled = busy;
    ui('retry').hidden = busy || !retry;
  }
  function snapshot(index) {
    chosen = index;
    const f = shown.evidencia.fotogramas[index], views = shown.muestras[index];
    ui('cue').hidden = !paraRevision(f);
    const mode = ui('mode').value, a = views.variantes.original, b = views.variantes[mode];
    ui('original').src = a.imagen; ui('marked').src = b.imagen; ui('pose').src = views.anotado;
    ui('caption').textContent = label[mode];
    ui('ops').textContent = 'Operaciones aplicadas: ' + (b.operaciones.join(', ') || 'ninguna; se conservaron los píxeles originales') + '.';
    const descartes = views.falsos_positivos?.length || 0;
    const aviso = ui('discards');
    if (aviso) {
      aviso.hidden = descartes === 0;
      aviso.textContent = descartes ? `Cartel reconocido: ${descartes} falsas detecciones descartadas.` : '';
    }
    const adaptada = views.calidad_adaptada;
    const panelCalidad = ui('quality');
    if (panelCalidad) {
      panelCalidad.hidden = !adaptada;
      if (adaptada) {
        ui('quality-image').src = adaptada.imagen;
        ui('quality-contours').src = adaptada.contornos;
        ui('quality-ops').textContent = 'Operaciones: ' + (adaptada.operaciones.join(', ') || 'ninguna') + '.';
      }
    }
    const count = (v, name) => v.detecciones.filter(obj => obj.clase === name).length;
    const metrics = [
      ['Luminosidad media',a.medidas.luminosidad,b.medidas.luminosidad],
      ['Contraste (desv. estándar)',a.medidas.contraste,b.medidas.contraste],
      ['Nitidez (varianza del Laplaciano)',a.medidas.nitidez_laplaciana,b.medidas.nitidez_laplaciana],
      ['Cajas de persona · YOLO global',count(a,'person'),count(b,'person')],
      ['Cajas de celular · YOLO global',count(a,'cell phone'),count(b,'cell phone')]
    ];
    for (const [clase, nombre] of Object.entries(objetos)) {
      if (clase === 'cell phone') continue;
      const antes = count(a, clase), despues = count(b, clase);
      if (antes || despues) metrics.push([nombre + ' · YOLO global', antes, despues]);
    }
    const table = document.createElement('table');
    const head = table.createTHead().insertRow();
    for (const title of ['Medida','Original',label[mode],'Cambio']) {
      const th = document.createElement('th'); th.scope = 'col'; th.textContent = title; head.append(th);
    }
    const body = table.createTBody();
    for (const [name,original,treated] of metrics) {
      const r = body.insertRow();
      for (const val of [name,original,treated,treated-original]) {
        r.insertCell().textContent = typeof val === 'number' ? numero.format(val) : val;
      }
    }
    ui('metrics').replaceChildren(table);
    ui('personas').replaceChildren();
    for (const [i,p] of f.personas.entries()) {
      const el = document.createElement('p');
      const enMano = (p.objetos_en_mano || []).map(o => objetos[o.clase] || o.clase).join(', ');
      const regla = p.postura_reglas_pose === 'postura_horizontal_posible'
        ? 'Horizontal para revisión' : p.postura_reglas_pose;
      const postura = posturas[p.postura_clasificador] || p.postura_clasificador;
      el.textContent = 'Persona ' + (i+1) + ' · Regla: ' + regla + ' · SVM: ' + postura + ' · Pasamanos: ' + p.contacto_pasamanos + (enMano ? ' · Cerca de la mano: ' + enMano : '');
      ui('personas').append(el);
    }
    if (!f.personas.length) ui('personas').textContent = 'Sin personas detectadas en este instante.';
    ui('detail').textContent = JSON.stringify({segundo_s:f.segundo_s, calidad:f.calidad, restauracion:f.restauracion, escena:f.escena, objetos:f.objetos, cajas_tratamiento:b.detecciones},null,2);
    ui('limits').textContent = shown.evidencia.limitaciones.join(' ');
    [...ui('times').children].forEach((btn,i) => btn.setAttribute('aria-pressed',String(i === index)));
  }
  function display(data, name, video, originImage) {
    urls.forEach(URL.revokeObjectURL); urls = [];
    shown = data;
    ui('result').hidden = false;
    ui('origin').textContent = name + ' · ' + data.evidencia.clip.clip_id + ' · ' + data.evidencia.fotogramas.length + ' instantes · ' + data.evidencia.schema_version;
    ui('recording').hidden = !video;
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
      ui('mode').value = 'gamma';
      snapshot(Math.min(2,data.muestras.length-1));
      say('Caso preanalizado. Selecciona un instante y un tratamiento.');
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
      const aviso = data.enlace_video.alerta_web;
      const estados = {
        encolada: 'Indicio en cola para la bandeja web.',
        sin_indicio: 'No se observó una postura horizontal repetida.',
        error: 'El clip se analizó, pero no se pudo guardar la alerta web.'
      };
      say(estados[aviso?.estado] || 'Análisis terminado. Selecciona un instante y una técnica.');
    } catch (e) { retry = input; say(e.message); }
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
      rec.onerror = () => { failed = true; say('La cámara no pudo grabar el clip.'); };
      rec.onstop = () => {
        if (session !== epoch) return;
        clearTimeout(timer); recorder = null;
        if (failed || !chunks.length) { busy = false; enable(); say('Clip vacío o interrumpido. Vuelve a marcarlo.'); return; }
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
        recorder = null; busy = false; say('Grabación interrumpida al detener la cámara.');
      }
      enable();
    }
  };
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
