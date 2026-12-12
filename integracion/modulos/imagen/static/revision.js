(() => {
  const ui = id => document.getElementById('rev-' + id);
  const label = {adaptativo:'Adaptativo', gamma:'Gamma', clahe:'CLAHE'};
  const objetos = {'cell phone':'Celular', backpack:'Mochila', handbag:'Bolso',
    suitcase:'Maleta', bottle:'Botella', cup:'Taza', chair:'Silla'};
  const posturas = {de_pie:'De pie', erguida:'De pie', inclinada:'Inclinada',
    agachada_o_sentada:'Sentada o agachada', horizontal:'Horizontal',
    no_evaluable:'No se pudo evaluar', no_disponible:'No se pudo evaluar sin clasificador'};
  const reglasPostura = {
    postura_horizontal_posible:'Posible postura horizontal',
    inclinacion_para_revision:'Inclinación para revisión',
    sin_indicio_suficiente:'Sin indicio suficiente',
    no_evaluable:'No se pudo evaluar la pose'
  };
  const origenPersona = {
    yolo: 'Detector global',
    solo_pose: 'Solo por pose',
    roi_yolo: 'Detector en recorte',
    roi_pose: 'Pose en recorte'
  };
  const indicioHorizontal = p => p.postura_reglas_pose === 'postura_horizontal_posible';
  const paraRevision = foto => foto.personas.some(p =>
    indicioHorizontal(p) || p.postura_reglas_pose === 'inclinacion_para_revision');
  const numero = new Intl.NumberFormat('es-PE', {maximumFractionDigits:2});
  const porcentaje = new Intl.NumberFormat('es-PE', {style:'percent', maximumFractionDigits:0});
  const estadosRelacion = {
    sin_objeto_detectado:'Relación con la mano no evaluable: no se detectó un objeto',
    sin_muneca_evaluable:'Relación con la mano no evaluable: muñeca oculta o con baja confianza',
    sin_asociacion:'Relación mano–objeto no evaluable: sin proximidad suficiente'
  };
  let shown, chosen = 0, recent, busy = false, recorder, timer, lastFid = '', high = false;
  let retry, epoch = 0, urls = [], triggerPreview, sampleRequest = 0;
  let lastInput, source, pending, periodicTimer, descarga;
  let versionFuente = 0;
  const segundosCaptura = 10;
  const botonesCaptura = [ui('mark'), ui('mark-live')].filter(Boolean);
  const nombresPeso = {actual:'Peso actual', candidato:'Candidato', general:'Detector general'};
  const say = text => {
    ui('state').textContent = text;
    const arriba = ui('live-state');
    if (arriba) arriba.textContent = text;
  };
  function url(blob) { const ref = URL.createObjectURL(blob); urls.push(ref); return ref; }
  function jsonLink(id, obj, name) {
    ui(id).href = url(new Blob([JSON.stringify(obj, null, 2)], {type:'application/json'}));
    ui(id).download = name;
  }
  function enable() {
    const recording = Boolean(recorder);
    for (const button of botonesCaptura) {
      button.textContent = recording ? 'Guardar ahora' : 'Grabar clip';
      button.disabled = recording ? recorder.state === 'inactive'
        : !source || Boolean(pending) || typeof MediaRecorder === 'undefined';
    }
    const ocupado = busy || recording;
    if (ui('file')) ui('file').disabled = ocupado;
    if (ui('analyze-video')) ui('analyze-video').disabled = ocupado;
    ui('interval').disabled = ocupado;
    ui('example').disabled = ocupado;
    ui('retry').hidden = ocupado || !retry;
    if (ui('repeat')) {
      ui('repeat').hidden = !lastInput;
      ui('repeat').disabled = ocupado;
    }
    if (ui('model')) ui('model').disabled = ocupado;
  }
  function ocultarRevision() {
    ui('result').hidden = true;
    shown = null;
    const player = ui('recording');
    if (player && !player.hidden) player.pause();
  }
  function snapshot(index) {
    chosen = index;
    const f = shown.evidencia.fotogramas[index], views = shown.muestras[index];
    const resumenOptico = ui('quality-summary');
    if (resumenOptico) {
      const calidad = f.calidad || {};
      const nitidez = calidad.apto_para_detalle === true ? 'Apto para revisar detalles'
        : calidad.apto_para_detalle === false ? 'Detalle limitado por la calidad del fotograma'
        : 'Aptitud para detalle no evaluada';
      resumenOptico.textContent = nitidez + '.';
    }
    ui('cue').hidden = !paraRevision(f);
    ui('cue').textContent = f.personas.some(indicioHorizontal)
      ? 'Posible postura horizontal. Revisa este fotograma.'
      : 'Inclinación para revisión.';
    const mode = ui('mode').value, a = views.variantes.original, b = views.variantes[mode];
    ui('original').src = a.imagen; ui('marked').src = b.imagen; ui('pose').src = views.anotado;
    ui('caption').textContent = label[mode];
    const gamma = ui('gamma-image');
    const clahe = ui('clahe-image');
    if (gamma && clahe) {
      gamma.src = views.variantes.gamma.imagen;
      clahe.src = views.variantes.clahe.imagen;
    }
    ui('ops').textContent = 'Operaciones aplicadas: ' + (b.operaciones.join(', ') || 'ninguna; se conservaron los píxeles originales') + '.';
    const descartes = views.falsos_positivos?.length || 0;
    const aviso = ui('discards');
    if (aviso) {
      aviso.hidden = descartes === 0;
      aviso.textContent = descartes ? `Cartel reconocido: ${descartes} falsas detecciones descartadas.` : '';
    }
    const panelCalidad = ui('quality');
    if (panelCalidad) {
      panelCalidad.hidden = !a.contornos || !b.contornos;
      if (!panelCalidad.hidden) {
        ui('quality-original').src = a.contornos;
        ui('quality-contours').src = b.contornos;
        ui('contour-caption').textContent = label[mode];
        ui('quality-ops').textContent = views.contornos_vista_previa
          ? 'Canny aplicado a las vistas guardadas con los mismos umbrales.'
          : 'Canny aplicado al original y al tratamiento seleccionado con los mismos umbrales.';
      }
    }
    const count = (v, name) => v.detecciones.filter(obj => obj.clase === name).length;
    const conteo = ui('counts');
    if (conteo) {
      const evidencias = {detecciones: f.objetos};
      conteo.replaceChildren();
      for (const [nombre, total] of [
        ['Personas en evidencia', f.personas.length], ['Celulares', count(evidencias, 'cell phone')],
        ['Mochilas', count(evidencias, 'backpack')], ['Botellas', count(evidencias, 'bottle')]
      ]) {
        const card = document.createElement('div');
        const term = document.createElement('dt');
        const number = document.createElement('dd');
        term.textContent = nombre;
        number.textContent = total;
        card.append(term, number);
        conteo.append(card);
      }
    }
    const fuentes = ui('person-sources');
    if (fuentes) {
      const porOrigen = new Map();
      for (const persona of f.personas) {
        const nombre = origenPersona[persona.origen] || 'Origen sin registrar';
        porOrigen.set(nombre, (porOrigen.get(nombre) || 0) + 1);
      }
      fuentes.hidden = f.personas.length === 0;
      fuentes.textContent = [...porOrigen].map(([nombre, total]) => nombre + ': ' + total).join(' · ');
    }
    const resumen = ui('treatment-result');
    if (resumen) {
      const clases = new Set([...a.detecciones, ...b.detecciones].map(objeto => objeto.clase));
      const cambiaConteo = [...clases].some(clase => count(a, clase) !== count(b, clase));
      resumen.textContent = cambiaConteo
        ? 'Cambió el número de cajas por clase. Los aciertos requieren etiquetas de referencia.'
        : 'Coincide el número de cajas por clase. Su posición y confianza pueden variar.';
    }
    const metrics = [
      ['Luminosidad media',a.medidas.luminosidad,b.medidas.luminosidad],
      ['Contraste (desv. estándar)',a.medidas.contraste,b.medidas.contraste],
      ['Nitidez (varianza del Laplaciano)',a.medidas.nitidez_laplaciana,b.medidas.nitidez_laplaciana]
    ];
    const cajas = [
      ['Cajas de persona · detector global',count(a,'person'),count(b,'person')],
      ['Cajas de celular · detector activo',count(a,'cell phone'),count(b,'cell phone')],
      ['Cajas de mochila · YOLO global',count(a,'backpack'),count(b,'backpack')],
      ['Cajas de botella · YOLO global',count(a,'bottle'),count(b,'bottle')]
    ];
    for (const [clase, nombre] of Object.entries(objetos)) {
      if (['cell phone', 'backpack', 'bottle'].includes(clase)) continue;
      const antes = count(a, clase), despues = count(b, clase);
      if (antes || despues) cajas.push([nombre + ' · detector', antes, despues]);
    }
    function tablaComparativa(filas) {
      const table = document.createElement('table');
      const head = table.createTHead().insertRow();
      for (const title of ['Medida','Original',label[mode],'Cambio']) {
        const th = document.createElement('th'); th.scope = 'col'; th.textContent = title; head.append(th);
      }
      const body = table.createTBody();
      for (const [name,original,treated] of filas) {
        const r = body.insertRow();
        for (const val of [name,original,treated,treated-original]) {
          r.insertCell().textContent = typeof val === 'number' ? numero.format(val) : val;
        }
      }
      return table;
    }
    ui('metrics').replaceChildren(tablaComparativa(metrics));
    ui('box-metrics')?.replaceChildren(tablaComparativa(cajas));
    const escena = ui('scene');
    if (escena) {
      const referencia = f.escena?.pasamanos?.visible
        ? 'Línea celeste: referencia de pasamanos calibrada. La cercanía en la imagen no confirma contacto.'
        : 'Pasamanos no evaluable: falta una referencia calibrada dentro del fotograma.';
      const bordes = f.escena?.lineas_escalon_detectadas;
      escena.textContent = Number.isInteger(bordes)
        ? referencia + ' Bordes de escalón estimados: ' + bordes + '.'
        : referencia;
    }
    ui('personas').replaceChildren();
    ui('personas').textContent = '';
    for (const [i,p] of f.personas.entries()) {
      const el = document.createElement('p');
      const enMano = (p.objetos_en_mano || []).map(o => {
        const nombre = objetos[o.clase] || o.clase;
        const mano = o.mano === 'izquierda' || o.mano === 'derecha' ? ' · mano ' + o.mano : '';
        const confianza = Number.isFinite(o.confianza_detector)
          ? ' · confianza de la caja ' + porcentaje.format(o.confianza_detector) : '';
        return nombre + mano + confianza;
      }).join(', ');
      const relacion = enMano ? 'Cerca de la muñeca: ' + enMano : estadosRelacion[p.estado_relacion_mano];
      const regla = reglasPostura[p.postura_reglas_pose] || 'Sin indicio disponible';
      const postura = posturas[p.postura_clasificador] || 'No se pudo evaluar';
      const hayIndicio = indicioHorizontal(p) || p.postura_reglas_pose === 'inclinacion_para_revision';
      const discrepa = hayIndicio && p.concordancia_posturas === false;
      el.textContent = [
        'Persona ' + (i+1) + ' · ' + (origenPersona[p.origen] || 'Origen sin registrar'),
        'Geometría de la pose: ' + regla,
        'Clasificador: ' + postura,
        p.contacto_pasamanos === 'si' ? 'Pasamanos: proximidad visual de la muñeca'
          : p.contacto_pasamanos === 'no' ? 'Pasamanos: muñeca fuera del margen de proximidad'
          : f.escena?.pasamanos?.visible ? 'Pasamanos no evaluable: muñeca oculta o con baja confianza'
          : 'Pasamanos no evaluable: sin referencia válida en este fotograma',
        relacion
      ].filter(Boolean).join(' · ');
      if (discrepa) {
        const aviso = document.createElement('strong');
        aviso.className = 'rev-cue';
        aviso.textContent = 'Discrepancia de postura. Revisa este fotograma.';
        el.append(' ', aviso);
      }
      ui('personas').append(el);
    }
    if (!f.personas.length) ui('personas').textContent = 'Postura no evaluable: sin personas detectadas en este instante.';
    const relaciones = ui('object-relations');
    if (relaciones) {
      relaciones.replaceChildren();
      for (const o of f.objetos.filter(o => ['cell phone','backpack','bottle'].includes(o.clase))) {
        const row = document.createElement('p');
        const estado = o.relacion_persona ?? (o.id_persona_asociada ? 'cerca_de_muneca' : 'no_evaluable');
        const descripcion = estado === 'junto_al_torso'
          ? 'Junto al torso. Mano o espalda no evaluable.'
          : estado === 'cerca_de_muneca'
            ? 'Cerca de la muñeca de la persona ' + o.id_persona_asociada
            : 'Relación con persona no evaluable.';
        row.textContent = (objetos[o.clase] || o.clase) + ' ' + o.id_objeto + ' · ' + descripcion;
        relaciones.append(row);
      }
    }
    ui('detail').textContent = JSON.stringify({indice:f.indice, segundo_s:f.segundo_s, calidad:f.calidad, restauracion:f.restauracion, escena:f.escena, personas:f.personas, objetos:f.objetos, cajas_tratamiento:b.detecciones},null,2);
    ui('limits').textContent = shown.evidencia.limitaciones.join(' ');
    const selector = ui('time');
    if (selector) {
      selector.value = String(index);
      ui('prev').disabled = index === 0;
      ui('next').disabled = index === shown.evidencia.fotogramas.length - 1;
    } else {
      [...ui('times').children].forEach((btn,i) => btn.setAttribute('aria-pressed',String(i === index)));
    }
  }
  function display(data, name, video, originImage) {
    urls.forEach(URL.revokeObjectURL); urls = [];
    shown = data;
    ui('result').hidden = false;
    const peso = nombresPeso[data.evidencia.clip.modelo_celular];
    const enlace = data.enlace_video;
    const origen = enlace.motivo === 'ejemplo' ? 'Muestra preanalizada'
      : enlace.fuente === 'camara_panel' ? 'Captura de cámara'
      : enlace.fuente === 'video_local' ? 'Captura del video local'
      : 'Archivo abierto en Video';
    ui('origin').textContent = origen + ' · ' + name + ' · ' + data.evidencia.fotogramas.length + ' instantes' +
      (peso ? ' · Celular: ' + peso : '');
    ui('recording').hidden = !video;
    if (video) ui('recording').src = url(video);
    else { ui('recording').removeAttribute('src'); ui('recording').load(); }
    const selector = ui('time');
    if (selector) {
      selector.replaceChildren();
      data.evidencia.fotogramas.forEach((frame,index) => {
        const option = document.createElement('option');
        option.value = String(index);
        option.textContent = frame.segundo_s + ' s' + (paraRevision(frame) ? ' · revisar postura' : '');
        selector.append(option);
      });
    } else {
      const times = ui('times');
      times.replaceChildren();
      data.evidencia.fotogramas.forEach((frame,index) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.textContent = frame.segundo_s + ' s';
        if (paraRevision(frame)) {
          btn.classList.add('rev-review');
          btn.setAttribute('aria-label', btn.textContent + ', para revisión');
        }
        btn.onclick = () => snapshot(index);
        times.append(btn);
      });
    }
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
    ocultarRevision();
    say('Cargando el caso de muestra.');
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
      if (version !== sampleRequest || busy || recorder) return;
      const ref = data.evidencia.fotogramas.findIndex(f => f.segundo_s === data.enlace_video.segundo_referencia_s);
      display(data,data.enlace_video.origen || 'Muestra preanalizada',null,data.muestras[ref]?.variantes.original.imagen);
      ui('mode').value = 'gamma';
      snapshot(Math.min(2,data.muestras.length-1));
      say('Caso preanalizado. Selecciona un instante y un tratamiento.');
    } catch (e) { if (version === sampleRequest) say(e.message); }
  }
  function esperarVideo(video, evento, iniciar) {
    return new Promise((resolve, reject) => {
      const limpiar = () => {
        clearTimeout(timer);
        video.removeEventListener(evento, listo);
        video.removeEventListener('error', fallo);
      };
      const listo = () => { limpiar(); resolve(); };
      const fallo = () => { limpiar(); reject(Error('El navegador no pudo leer el video.')); };
      const timer = setTimeout(fallo, 7000);
      video.addEventListener(evento, listo, {once:true});
      video.addEventListener('error', fallo, {once:true});
      iniciar();
    });
  }

  async function extraerFotogramas(file, intervalo) {
    const video = document.createElement('video');
    const fuente = URL.createObjectURL(file);
    video.muted = true;
    video.playsInline = true;
    video.preload = 'auto';
    try {
      await esperarVideo(video, 'loadeddata', () => { video.src = fuente; });
      const duracion = video.duration;
      if (!Number.isFinite(duracion) || duracion <= 0 || !video.videoWidth) {
        throw Error('El navegador no informó la duración o las dimensiones.');
      }
      if (duracion > 10.5) throw RangeError('El archivo supera 10,5 s. Graba un tramo en Video para enviarlo a Imagen.');
      const canvas = document.createElement('canvas');
      const escala = Math.min(1, 960 / Math.max(video.videoWidth, video.videoHeight));
      canvas.width = Math.max(1, Math.round(video.videoWidth * escala));
      canvas.height = Math.max(1, Math.round(video.videoHeight * escala));
      const ctx = canvas.getContext('2d');
      const imagenes = [];
      for (let i = 0; i * intervalo < duracion; i++) {
        const segundo = i * intervalo;
        if (i) await esperarVideo(video, 'seeked', () => { video.currentTime = segundo; });
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        const jpeg = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', .84));
        if (!jpeg) throw Error('No se pudo preparar un fotograma.');
        imagenes.push(jpeg);
      }
      return {duracion, imagenes};
    } finally {
      video.removeAttribute('src');
      video.load();
      URL.revokeObjectURL(fuente);
    }
  }

  async function submit(input) {
    const version = versionFuente;
    sampleRequest++; busy = true; retry = null;
    ocultarRevision();
    enable();
    say('Imagen está midiendo los fotogramas y comparando los tratamientos…');
    const form = new FormData();
    form.set('motivo',input.reason);
    form.set('intervalo_s',input.intervalo);
    form.set('modelo_celular',input.modelo || 'actual');
    if (input.trigger) form.set('disparo',JSON.stringify(input.trigger.meta));
    if (input.fuente) form.set('fuente', input.fuente);
    try {
      let muestra;
      try {
        muestra = await extraerFotogramas(input.file, Number(input.intervalo));
      } catch (error) {
        if (error instanceof RangeError) throw error;
      }
      if (muestra) {
        form.set('duracion_s',muestra.duracion);
        form.set('nombre',input.filename);
        muestra.imagenes.forEach((jpeg,i) => form.append('fotograma',jpeg,'frame-' + i + '.jpg'));
      } else {
        if (input.file.size > 18*1024*1024) {
          throw Error('El navegador no pudo extraer los fotogramas y el archivo supera 18 MB. Graba un tramo más corto.');
        }
        form.set('clip',input.file,input.filename);
      }
      const r = await fetch('/api/imagen/v1/revision',{method:'POST',body:form});
      const data = await r.json();
      if (version !== versionFuente || pending || recorder) return;
      if (!r.ok) throw Error(data.error || 'No se pudo analizar el clip.');
      lastInput = input;
      display(data,input.name,input.playback || input.file,input.trigger?.blob);
      if (!recorder) say('Análisis terminado en Imagen. Elige un instante en la revisión.');
    } catch (e) {
      if (version === versionFuente && !recorder && !pending) { retry = input; say(e.message); }
    }
    finally {
      busy = false;
      const next = pending;
      pending = null;
      if (next) submit(next);
      else enable();
    }
  }
  function capture(reason) {
    if (!source || recorder || pending || (busy && reason !== 'manual')) return;
    const origin = source, session = epoch;
    const trigger = recent && performance.now() - recent.at < 2000 ? recent : null;
    const modelo = ui('model')?.value, intervalo = ui('interval').value;
    try {
      if (!window.MediaRecorder) throw Error('Este navegador no admite grabación. Puedes abrir un clip local.');
      const stream = new MediaStream(origin.stream.getVideoTracks());
      const type = ['video/webm;codecs=vp8','video/mp4','video/webm'].find(t => MediaRecorder.isTypeSupported(t));
      if (!type) throw Error('Este navegador no ofrece MP4 o WebM. Puedes abrir un clip local.');
      const rec = new MediaRecorder(stream,{mimeType:type,videoBitsPerSecond:1800000});
      const chunks = []; let failed = false;
      rec.ondataavailable = evt => { if (evt.data.size) chunks.push(evt.data); };
      rec.onerror = () => { failed = true; say('No se pudo grabar el clip.'); };
      rec.onstop = () => {
        if (session !== epoch) return;
        clearTimeout(timer); recorder = null;
        if (failed || !chunks.length) { enable(); say('El clip quedó vacío. Vuelve a grabarlo.'); return; }
        const file = new Blob(chunks,{type}); const ext = type.includes('mp4') ? 'mp4' : 'webm';
        const instante = new Date().toISOString().replace(/[:.]/g, '-');
        const filename = 'captura-' + instante + '.' + ext;
        const link = ui('download-clip');
        if (link) {
          if (descarga) URL.revokeObjectURL(descarga);
          descarga = URL.createObjectURL(file);
          link.href = descarga;
          link.download = filename;
          link.hidden = false;
        }
        const fuente = origin.videoLocal ? 'video_local' : 'camara_panel';
        const name = (origin.videoLocal ? 'Video local · ' : 'Webcam · ') +
          {manual:'Captura manual',senal_alta:'Cambio a señal alta de Video',periodica:'Captura periódica'}[reason];
        const input = {file,filename,reason,intervalo,modelo,fuente,trigger,name};
        if (busy) {
          pending = input;
          enable();
          say('Clip guardado en esta sesión. Se analizará cuando termine el anterior.');
        } else submit(input);
      };
      rec.start(); recorder = rec; sampleRequest++; ocultarRevision(); enable();
      say('Grabando hasta ' + segundosCaptura + ' s. Pulsa «Guardar ahora» para finalizar antes.');
      timer = setTimeout(guardar, segundosCaptura * 1000);
    } catch (e) { enable(); say(e.message); }
  }
  function guardar() {
    if (recorder?.state === 'recording') {
      recorder.stop();
      enable();
    }
  }
  function modoCaptura() {
    const control = ui('auto');
    return control.tagName === 'SELECT' ? control.value : control.checked ? 'riesgo' : 'manual';
  }
  function configurarTemporizador() {
    clearInterval(periodicTimer);
    if (source && modoCaptura() === 'periodica') {
      periodicTimer = setInterval(() => capture('periodica'), 15000);
    }
  }
  function abrirArchivo(file, duracion, playback) {
    if (!file) return false;
    if (busy || recorder) { say('Espera el análisis o guarda la captura en curso.'); return false; }
    if (duracion > 10.5) { say('El archivo supera 10,5 s. Graba un tramo en Video para enviarlo a Imagen.'); return false; }
    submit({file,playback,filename:file.name,reason:'archivo',intervalo:ui('interval').value,modelo:ui('model')?.value,name:file.name});
    return true;
  }
  window.revisionImagen = {
    abrirArchivo,
    prepararFuente(nombre) {
      versionFuente++;
      sampleRequest++;
      lastInput = retry = pending = null;
      ocultarRevision();
      say(nombre + ' seleccionado. Envía el video o graba un tramo para revisarlo.');
      enable();
    },
    conectar(stream, videoLocal = false) {
      source = {stream,videoLocal};
      configurarTemporizador();
      enable();
    },
    observar(d,blob) {
      if (!source || !d.size || d.pendiente || String(d.frame_id) === lastFid) return;
      lastFid = String(d.frame_id);
      recent = {blob,at:performance.now(),meta:{frame_id:d.frame_id,size:d.size,detections:(d.detections||[]).map(obj => ({class_name:obj.class_name,bbox:obj.bbox,track_id:obj.track_id}))}};
      const nowHigh = d.riesgo === 'ALTO', rising = nowHigh && !high;
      high = nowHigh;
      if (modoCaptura() === 'riesgo' && rising) capture('senal_alta');
    },
    detener(conservar = false) {
      source = null; recent = null; high = false; lastFid = '';
      configurarTemporizador();
      if (conservar) guardar();
      else {
        epoch++; clearTimeout(timer);
        if (recorder?.state === 'recording') recorder.stop();
        recorder = null;
      }
      enable();
    }
  };
  if (ui('time')) {
    ui('time').onchange = e => { if (shown) snapshot(Number(e.target.value)); };
    ui('prev').onclick = () => { if (shown && chosen > 0) snapshot(chosen - 1); };
    ui('next').onclick = () => {
      if (shown && chosen + 1 < shown.evidencia.fotogramas.length) snapshot(chosen + 1);
    };
  }
  ui('example').onclick = example; ui('mode').onchange = () => { if (shown) snapshot(chosen); };
  ui('auto').onchange = configurarTemporizador;
  if (ui('repeat')) ui('repeat').onclick = () => {
    if (!busy && !recorder && lastInput) submit({...lastInput,modelo:ui('model').value});
  };
  for (const button of botonesCaptura) button.onclick = () => {
    if (recorder) guardar();
    else capture('manual');
  };
  ui('retry').onclick = () => { if (retry && !busy && !recorder) submit(retry); };
  if (ui('file')) ui('file').onchange = e => {
    const file = e.target.files[0]; e.target.value = '';
    abrirArchivo(file);
  };
  if (window.casoImagen) { ui('live').hidden = true; ui('example').hidden = true; }
  enable();
  if (window.casoImagen) example();
})();
