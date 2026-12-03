'use strict';
// Laboratorio: no se insertan datos de demostración; solo JSON real de la API.
const $ = id => document.getElementById(id);
let respuestaActual = null, archivoUrl = null, fotoActual = null, filtroActual = 'todos';
let vistasActuales = {}, vistaActiva = 'deteccion', muestraActiva = null, muestrasVisibles = [];
const VISTAS = {deteccion:'Detección y postura', mejorada:'Mejora de calidad', contornos:'Mapa de contornos'};
const CLASES = {person:'Persona', 'cell phone':'Celular', backpack:'Mochila', handbag:'Bolso',
  suitcase:'Maleta', bottle:'Botella', cup:'Vaso', chair:'Silla'};
const buenNumero = v => typeof v === 'number' && Number.isFinite(v);
function texto(id, contenido) { $(id).textContent = String(contenido); }
function num(v,dec=1) { return buenNumero(Number(v)) && v!==null && v!==undefined && v!=='' ? Number(v).toFixed(dec) : '—'; }
function estadoImagen(id, data) {
  const im=$(id), vacio=$(id==='original'?'vacio-original':'vacio-anotada');
  im.hidden=!data;vacio.hidden=!!data;
  if(data)im.src=data;else im.removeAttribute('src');
}
function mostrarVista() {
  const imagen = $('anotada');
  const data = vistasActuales[vistaActiva];
  estadoImagen('anotada', data);
  imagen.alt = VISTAS[vistaActiva];
  texto('titulo-comparacion', VISTAS[vistaActiva]);
  for (const boton of $('selector-vista').querySelectorAll('button')) {
    const vista = boton.dataset.vista;
    boton.disabled = !vistasActuales[vista];
    boton.classList.toggle('activo', vista === vistaActiva);
    boton.setAttribute('aria-pressed', String(vista === vistaActiva));
  }
  const calidad = vistaActiva === 'deteccion' ? fotoActual?.preprocesamiento : fotoActual?.vista_calidad;
  const operaciones = calidad?.operaciones;
  const aplicado = !fotoActual ? '' : operaciones?.length
    ? `Correcciones aplicadas: ${operaciones.join(', ')}.`
    : 'El procesamiento conservó la imagen sin correcciones.';
  texto('estado-procesamiento', vistaActiva === 'contornos'
    ? 'Bordes calculados en grises sobre la imagen de calidad. ' + aplicado : aplicado);
}
function configurarVistas(original, deteccion, mejorada, contornos) {
  vistasActuales = {original, deteccion, mejorada, contornos};
  if (!vistasActuales[vistaActiva]) vistaActiva = 'deteccion';
  estadoImagen('original', original);
  mostrarVista();
}
function celda(nombre, valor) {
  const d=document.createElement('div'), k=document.createElement('span'), v=document.createElement('strong');
  k.textContent=nombre;v.textContent=String(valor);d.append(k,v);return d;
}
function etiqueta(nivel) {return nivel==='revision'?'REVISAR':nivel==='observacion'?'OBSERVACIÓN':'SIN INDICIO';}
function señales(r) {
  if(Array.isArray(r?.senales_visuales))return r.senales_visuales;
  return [{nivel:'informativo',titulo:'No se recibieron señales de esta versión',detalle:'Comprueba que se hayan copiado senalizacion.py y analizador_clip.py.'}];
}
function estadoDe(r) {
  return r?.nivel_revision_visual || (señales(r).some(s=>s.nivel==='revision')?'revision':señales(r).some(s=>s.nivel==='observacion')?'observacion':'informativo');
}
function calidadD(r) {
  const p=r?.vista_calidad || r?.preprocesamiento || {}, a=p.antes||r?.calidad_original||{}, d=p.despues||{};
  const zona=$('detalle-calidad');zona.replaceChildren();
  const matriz=document.createElement('div');matriz.className='lista-datos';
  matriz.append(celda('Indicador', 'Antes  →  Después'));
  const metricas=[['Luminosidad','luminosidad'],['Contraste','contraste'],['Nitidez estimada','nitidez_laplaciana'],['Zonas oscuras (%)','porcentaje_zonas_oscuras'],['Zonas sobreexpuestas (%)','porcentaje_zonas_sobreexpuestas']];
  for(const [nombre,key] of metricas)matriz.append(celda(nombre, `${num(a[key])} → ${num(d[key])}`));
  zona.append(matriz);
  const operación=document.createElement('p');operación.className='dato-nota';
  operación.textContent=(p.operaciones||[]).length?
    `Correcciones aplicadas: ${p.operaciones.join(', ')}. Los cambios numéricos no garantizan más precisión.`:
    'No se aplicaron correcciones: la evaluación adaptativa conservó la imagen o se eligió modo original.';
  zona.append(operación);
}
function objetosD(r) {
  const caja=$('lista-objetos');caja.replaceChildren();
  const grupos=[...(r?.personas||[]).map(x=>({...x,clase:'person'})),
    ...(r?.celulares||[]),...(r?.otros_objetos||[])];
  if(!grupos.length){caja.textContent='No se reportaron objetos de las clases habilitadas.';return;}
  const conteos={};for(const d of grupos)conteos[d.clase||'desconocido']=(conteos[d.clase||'desconocido']||0)+1;
  for(const [c,n] of Object.entries(conteos)){
    const div=document.createElement('span');div.className='chip';div.textContent=`${CLASES[c]||c} · ${n}`;caja.append(div);
  }
}
function mostrarDetalle(r,indice) {
  if(!r)return;
  fotoActual=r;
  texto('instante',r.segundo_s!=null ? `${num(r.segundo_s,2)} s · Fotograma ${indice + 1}`:'Fotografía individual');
  const nivel=estadoDe(r), estado=$('estado-frame');estado.className=`estado-frame ${nivel}`;
  estado.textContent=etiqueta(nivel)+' · EVIDENCIA VISUAL';
  texto('resumen', `${(r.personas||[]).length} personas detectadas, ${(r.poses_sin_asociar||[]).length} poses sin asociar, ${(r.celulares||[]).length} celulares, ${(r.otros_objetos||[]).length} otros objetos. Marcha inestable: no evaluada.`);
  const descartes = r.falsos_positivos?.length || 0;
  $('falsos-positivos').hidden = descartes === 0;
  texto('falsos-positivos', descartes === 1
    ? 'Falso positivo descartado: cartel reconocido.'
    : `${descartes} falsos positivos descartados en el cartel reconocido.`);
  const avisos=$('senales');avisos.replaceChildren();
  for(const s of señales(r)){
    const bloque=document.createElement('article');bloque.className=`senal ${s.nivel||'informativo'}`;
    const h=document.createElement('strong'),p=document.createElement('p');h.textContent=s.titulo||s.codigo;p.textContent=s.detalle||'';bloque.append(h,p);avisos.append(bloque);
  }
  objetosD(r);calidadD(r);
  const lista=$('advertencias');lista.replaceChildren();
  for(const aviso of ((r.advertencias||[]).length?r.advertencias:['No hay advertencias técnicas adicionales.'])){
    const li=document.createElement('li');li.textContent=aviso;lista.append(li);
  }
  const t=r.tiempos_ms||{}, panel=$('detalle-tiempo');panel.replaceChildren();
  for(const [k,v] of Object.entries(t))panel.append(celda(k,`${num(v)} ms`));
  $('json-dato').textContent=JSON.stringify(r,null,2);
}
function seleccionarMuestra(muestra) {
  muestraActiva = muestra ?? null;
  if (!muestra) {
    fotoActual = null;
    configurarVistas(null, null, null);
    texto('instante', '—');
    texto('resumen', 'Elige una categoría con fotogramas.');
    texto('estado-frame', 'Sin fotograma seleccionado');
    $('estado-frame').className = 'estado-frame';
    $('senales').replaceChildren();
    $('lista-objetos').replaceChildren();
    $('detalle-calidad').replaceChildren();
    $('detalle-tiempo').replaceChildren();
    $('advertencias').replaceChildren();
    $('falsos-positivos').hidden = true;
    texto('json-dato', '{}');
    $('descargar-frame').disabled = true;
    actualizarNavegacion();
    return;
  }
  const r=respuestaActual?.resultado_clip?.resultados?.[muestra.indice_resultado];
  mostrarDetalle(r,muestra.indice_resultado);
  configurarVistas(muestra.original, muestra.anotada, muestra.mejorada, muestra.contornos);
  for (const boton of $('muestras').querySelectorAll('.muestra')) {
    const activa = Number(boton.dataset.indice) === muestra.indice_resultado;
    boton.classList.toggle('activo', activa);
    boton.setAttribute('aria-pressed', String(activa));
  }
  encuadrarMuestra();
  actualizarNavegacion();
  $('descargar-frame').disabled=!muestra.anotada;
}
function encuadrarMuestra() {
  const carrusel = $('muestras');
  const activa = carrusel.querySelector('.muestra.activo');
  if (!activa) return;
  const caja = activa.getBoundingClientRect(), marco = carrusel.getBoundingClientRect();
  if (caja.left < marco.left + 3) carrusel.scrollLeft += caja.left - marco.left - 3;
  if (caja.right > marco.right - 3) carrusel.scrollLeft += caja.right - marco.right + 3;
}
function actualizarNavegacion() {
  const posicion = muestrasVisibles.indexOf(muestraActiva);
  texto('posicion-frame', posicion < 0 ? '—' : `${posicion + 1} / ${muestrasVisibles.length}`);
  $('anterior-frame').disabled = posicion <= 0;
  $('siguiente-frame').disabled = posicion < 0 || posicion >= muestrasVisibles.length - 1;
}
function navegarMuestras(paso) {
  const posicion = muestrasVisibles.indexOf(muestraActiva);
  const muestra = posicion >= 0 ? muestrasVisibles[posicion + paso] : null;
  if (muestra) seleccionarMuestra(muestra);
}
function refrescarMuestras(){
  const bloque=$('muestras');bloque.replaceChildren();const fotos=respuestaActual?.vista_previa||[];
  muestrasVisibles = [];
  for(const m of fotos){
    const r=respuestaActual?.resultado_clip?.resultados?.[m.indice_resultado];
    const nivel=estadoDe(r);
    if(filtroActual!=='todos' && nivel!==filtroActual)continue;
    muestrasVisibles.push(m);
    const btn=document.createElement('button');btn.type='button';btn.className='muestra '+nivel;
    btn.dataset.indice=String(m.indice_resultado);
    const im=document.createElement('img');im.src=m.anotada;im.alt=`Fotograma ${m.indice_resultado}`;
    const titulo=document.createElement('span');titulo.textContent=`Fotograma ${m.indice_resultado + 1}`;
    const instante=document.createElement('small');instante.textContent=`${num(m.segundo_s,2)} s`;
    const estado=document.createElement('em');estado.textContent=etiqueta(nivel);
    btn.append(im,titulo,instante,estado);btn.addEventListener('click',()=>seleccionarMuestra(m));bloque.append(btn);
  }
  if(!muestrasVisibles.length){const p=document.createElement('p');p.className='dato-nota';p.textContent='No hay fotogramas en esta categoría.';bloque.append(p);}
  const resultados = respuestaActual?.resultado_clip?.resultados || [];
  const primero = muestrasVisibles.find(m => estadoDe(resultados[m.indice_resultado]) === 'revision');
  seleccionarMuestra(muestrasVisibles.includes(muestraActiva) ? muestraActiva : primero || muestrasVisibles[0]);
}
function globalEstado(cantidad, observaciones) {
  const titulo=$('titulo-estado'),desc=$('explicacion-estado'),circulo=$('estado-circulo');
  circulo.className='estado-circulo '+(cantidad?'revision':observaciones?'observacion':'neutral');
  if(cantidad){titulo.textContent=cantidad===1?'Un fotograma para revisar':`${cantidad} fotogramas para revisar`;desc.textContent='Elige un momento amarillo en el carrusel para ver el indicio y su evidencia visual.';circulo.textContent='REVISAR';}
  else if(observaciones){titulo.textContent=`${observaciones} fotograma(s) con observaciones`;desc.textContent='Se observaron objetos, limitaciones visuales o pérdidas no concluyentes. No se confirmó un incidente.';circulo.textContent='OBSERVAR';}
  else{titulo.textContent='Sin indicios detectados con las reglas actuales';desc.textContent='No encontrar indicios no significa ausencia de riesgo. Para analizar marcha se necesita seguimiento temporal.';circulo.textContent='NO CONCLUYENTE';}
}
function mostrarResultado(res) {
  respuestaActual=res; const clip=res.resultado_clip;
  muestraActiva = null;
  vistaActiva = 'deteccion';
  if(clip){
    const r=clip.resultados||[], suma=clip.resumen_visual||{};
    texto('total',clip.fotogramas_analizados??r.length);
    texto('alertas',suma.fotogramas_revision??r.filter(x=>estadoDe(x)==='revision').length);
    texto('rescatados',suma.rescates_roi??r.filter(x=>x.recuperacion_roi?.origen).length);
    texto('tiempo',`${num(clip.tiempo_total_ms,0)} ms`);
    texto('objetos', `${suma.detecciones_celulares_por_fotograma??r.reduce((a,x)=>a+(x.celulares||[]).length,0)} / ${suma.detecciones_otros_objetos_por_fotograma??r.reduce((a,x)=>a+(x.otros_objetos||[]).length,0)}`);
    texto('calidad-contador',suma.fotogramas_calidad_limitada??r.filter(x=>señales(x).some(s=>s.codigo==='calidad')).length);
    texto('meta-clip',`Archivo: ${res.identificacion?.clip_id||'clip'} · Duración ${num(clip.duracion_s,2)} s · ${num(clip.fps_origen,1)} FPS · ${clip.fotogramas_planificados} instantes planificados. Los conteos son detecciones por fotograma, no identidades únicas.`);
    globalEstado(Number($('alertas').textContent),suma.fotogramas_observacion??r.filter(x=>estadoDe(x)==='observacion').length);
    $('seleccion-panel').hidden=false;filtroActual='todos';
    activarFiltro();
    refrescarMuestras();
    $('visor-video').src=archivoUrl;
  }else{
    $('seleccion-panel').hidden=true;
    const r=res.resultado_imagen||{}; mostrarDetalle(r,0);
    configurarVistas(archivoUrl, res.imagen_anotada, res.imagen_mejorada, res.imagen_contornos);
    texto('total','1');texto('alertas',estadoDe(r)==='revision'?'1':'0');texto('rescatados','0');
    texto('tiempo',`${num(r.tiempo_procesamiento_ms,0)} ms`);
    texto('objetos',`${(r.celulares||[]).length} / ${(r.otros_objetos||[]).length}`);
    texto('calidad-contador',señales(r).some(s=>s.codigo==='calidad')?'1':'0');
    texto('meta-clip','Fotografía individual: no se puede evaluar cómo camina una persona a partir de una sola imagen.');
    globalEstado(Number($('alertas').textContent),estadoDe(r)==='observacion'?1:0);
    $('descargar-frame').disabled=!res.imagen_anotada;
  }
  $('descargar-json').disabled=false;
}
$('formulario').addEventListener('submit',async event=>{
  event.preventDefault();const f=$('archivo').files[0];if(!f)return;
  const clip=f.type.startsWith('video/')||/\.(mp4|avi|mov|mkv)$/i.test(f.name);
  if(f.size>(clip?50:7)*1024*1024){texto('estado','El archivo supera el máximo: 50 MB para clips, 7 MB para fotos.');return;}
  const fd=new FormData();fd.append(clip?'clip':'frame',f);fd.append('modo',$('modo').value);
  fd.append('incluir_mejorada', '1');
  fd.append('metadatos',JSON.stringify(clip?{clip_id:f.name,camara_id:'laboratorio',tiempo_s:0,contexto_video:{}}:{frame_id:f.name,camara_id:'laboratorio',tiempo_s:0,contexto_video:{}}));
  if(clip){fd.append('intervalo_s',$('intervalo').value);fd.append('incluir_muestras','1');}
  else fd.append('incluir_anotada','1');
  const btn=$('analizar');btn.disabled=true;texto('estado','Procesando con los modelos locales…');
  try{
    const response=await fetch(clip?'/api/imagen/v1/clip':'/api/imagen/v1/fotograma',{method:'POST',body:fd});
    const data=await response.json();if(!response.ok||data.estado!=='ok')throw Error(data.mensaje||`HTTP ${response.status}`);
    if (archivoUrl) URL.revokeObjectURL(archivoUrl);
    archivoUrl = URL.createObjectURL(f);
    mostrarResultado(data);texto('estado','Análisis completado. Selecciona un fotograma y revisa sus señales reales.');
  }catch(e){texto('estado',`Error de análisis: ${e.message}`);}finally{btn.disabled=false;}
});
function activarFiltro() {
  for (const boton of $('filtros').querySelectorAll('button')) {
    const activo = boton.dataset.filtro === filtroActual;
    boton.classList.toggle('activo', activo);
    boton.setAttribute('aria-pressed', String(activo));
  }
}
$('filtros').addEventListener('click',e=>{
  const boton = e.target.closest('button[data-filtro]');
  if (!boton) return;
  filtroActual = boton.dataset.filtro;
  activarFiltro();
  refrescarMuestras();
});
$('selector-vista').addEventListener('click', evento => {
  const boton = evento.target.closest('button[data-vista]:not(:disabled)');
  if (!boton) return;
  vistaActiva = boton.dataset.vista;
  mostrarVista();
});
$('anterior-frame').addEventListener('click', () => navegarMuestras(-1));
$('siguiente-frame').addEventListener('click', () => navegarMuestras(1));
window.addEventListener('resize', encuadrarMuestra);
$('muestras').addEventListener('keydown', evento => {
  if (evento.key !== 'ArrowLeft' && evento.key !== 'ArrowRight') return;
  evento.preventDefault();
  navegarMuestras(evento.key === 'ArrowLeft' ? -1 : 1);
});
function descargar(nombre,contenido,tipo){
  const blob=new Blob([contenido],{type:tipo}),u=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=u;a.download=nombre;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000);
}
$('descargar-json').addEventListener('click',()=>{if(respuestaActual)descargar('evidencia_imagen.json',JSON.stringify(respuestaActual,null,2),'application/json');});
$('descargar-frame').addEventListener('click',()=>{
  if(!vistasActuales.deteccion)return;const a=document.createElement('a');a.href=vistasActuales.deteccion;
  a.download='fotograma_anotado.jpg';document.body.append(a);a.click();a.remove();
});
