/* Brújula de Oportunidades EC: consume la API de FastAPI y dibuja las gráficas con HTML y CSS. */

const COLOR = { azul: "#257de0", aqua: "#00b894", naranja: "#f47230", gris: "#bdbdbd" };
const COLOR_PAIS = { Alemania: COLOR.azul, Francia: COLOR.naranja };

// ---------- Utilidades de formato (español, como el notebook) ----------
// Igual que miles() del notebook: punto para miles (también a partir de 4 cifras) y coma decimal
const fmt = (n, d = 0) => {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  const [entero, decimales] = Math.abs(n).toFixed(d).split(".");
  const conPuntos = entero.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const signo = n < 0 ? "-" : "";
  return signo + conPuntos + (decimales ? `,${decimales}` : "");
};
const pct = (n, d = 1) => `${fmt(n, d)} %`;

function fechaCorta(iso) {
  if (!iso) return "sin fecha";
  const [y, m, d] = iso.split("-");
  return `${d}-${m}-${y}`;
}

function diasTexto(dias) {
  if (dias === null || dias === undefined) return "—";
  if (dias === 1) return "1 día";
  return `${dias} días`;
}

// Crea un elemento con texto seguro (nunca innerHTML con datos externos)
function el(tag, texto = null, clase = null) {
  const nodo = document.createElement(tag);
  if (texto !== null) nodo.textContent = texto;
  if (clase) nodo.className = clase;
  return nodo;
}

function limpiar(contenedor) {
  contenedor.replaceChildren();
  return contenedor;
}

async function pedir(ruta, params = {}) {
  const url = new URL(ruta, window.location.origin);
  Object.entries(params).forEach(([k, v]) => {
    if (v !== null && v !== undefined && v !== "") url.searchParams.set(k, v);
  });
  const respuesta = await fetch(url);
  if (!respuesta.ok) throw new Error(`Error ${respuesta.status} en ${ruta}`);
  return respuesta.json();
}

// ---------- Componentes de gráficas ----------

// Barras horizontales simples. items: [{etiqueta, valor, color, texto}]
function barrasH(contenedor, items, { max = null } = {}) {
  limpiar(contenedor);
  const maximo = max ?? Math.max(...items.map((i) => i.valor), 1);
  items.forEach((item) => {
    const fila = el("div", null, "barra-fila");
    fila.append(el("span", item.etiqueta));
    const fondo = el("div", null, "barra-fondo");
    const barra = el("div", null, "barra-valor");
    barra.style.width = `${Math.max(0, (item.valor / maximo) * 100)}%`;
    barra.style.background = item.color || COLOR.azul;
    fondo.append(barra);
    fila.append(fondo);
    fila.append(el("span", item.texto ?? fmt(item.valor), "barra-etiqueta"));
    contenedor.append(fila);
  });
  return contenedor;
}

// Barra apilada 100 % o proporcional. segmentos: [{valor, color, texto}] con valor en % o unidades
function apilada(segmentos, total) {
  const caja = el("div", null, "apilada");
  segmentos.forEach((s) => {
    if (!s.valor) return;
    const tramo = el("span");
    tramo.style.width = `${(s.valor / total) * 100}%`;
    tramo.style.background = s.color;
    tramo.title = `${s.nombre}: ${s.texto ?? fmt(s.valor, 1)}`;
    if (s.color === COLOR.gris || s.color === COLOR.aqua) tramo.classList.add("oscuro");
    if (s.valor >= s.minimo) tramo.textContent = s.texto ?? `${fmt(s.valor, 0)} %`;
    caja.append(tramo);
  });
  return caja;
}

function ponerTexto(id, texto) {
  const nodo = document.getElementById(id);
  if (nodo) nodo.textContent = texto;
}

// Columnas verticales. items: [{etiqueta, valores:[{valor,color,nombre}] }]
function columnas(contenedor, items, alto = 170) {
  limpiar(contenedor);
  const maximo = Math.max(...items.flatMap((i) => i.valores.map((v) => v.valor)), 1);
  const caja = el("div", null, "columnas");
  items.forEach((item) => {
    const col = el("div", null, "columna");
    const grupo = el("div");
    grupo.style.display = "flex";
    grupo.style.alignItems = "flex-end";
    grupo.style.gap = "2px";
    grupo.style.height = `${alto}px`;
    item.valores.forEach((v) => {
      const barra = el("div", null, "barra-col");
      barra.style.height = `${(v.valor / maximo) * alto}px`;
      barra.style.background = v.color;
      barra.title = `${v.nombre ?? ""} ${fmt(v.valor)}`.trim();
      barra.style.flex = "1";
      barra.style.maxWidth = "26px";
      barra.style.minWidth = "4px";
      grupo.append(barra);
    });
    col.append(grupo);
    col.append(el("span", item.etiqueta, "etq-col"));
    caja.append(col);
  });
  contenedor.append(caja);
  return contenedor;
}

// ---------- Secciones ----------

function pintarKpis(r) {
  document.querySelectorAll("[data-k]").forEach((nodo) => {
    const clave = nodo.dataset.k;
    const valor = r[clave];
    if (["pct_sin_matricula", "pct_sin_barreras"].includes(clave)) nodo.textContent = fmt(valor, 1);
    else if (clave === "costo_visa_alemania_sbu") nodo.textContent = fmt(valor, 1);
    else nodo.textContent = fmt(valor, 0);
  });
  ponerTexto(
    "nota-referencia",
    `Cifras calculadas con fecha de referencia ${fechaCorta(r.fecha_referencia)} y tipo de cambio ` +
      `1 EUR = ${fmt(r.tasa_eur_usd, 4)} USD. Salario Básico Unificado 2026: ${fmt(r.sbu_usd, 0)} USD.`
  );
}

function pintarDiagnostico(a) {
  // G1: oferta por nivel y país
  const g1 = a.g1_oferta_nivel_pais;
  const total1 = g1.reduce((s, f) => s + f.Alemania + f.Francia, 0);
  const maestriaPct = ((g1.find((f) => f.nivel === "Maestría").Alemania + g1.find((f) => f.nivel === "Maestría").Francia) / total1) * 100;
  ponerTexto("t-g1", `Las maestrías son el ${fmt(maestriaPct, 0)} % de la oferta`);
  const maxG1 = Math.max(...g1.map((f) => f.Alemania + f.Francia));
  const cont1 = limpiar(document.getElementById("g1"));
  g1.forEach((f) => {
    const fila = el("div", null, "barra-fila");
    fila.append(el("span", f.nivel));
    const caja = el("div");
    caja.append(apilada([
      { nombre: "Alemania", valor: f.Alemania, color: COLOR_PAIS.Alemania, texto: fmt(f.Alemania), minimo: 1e9 },
      { nombre: "Francia", valor: f.Francia, color: COLOR_PAIS.Francia, texto: fmt(f.Francia), minimo: 1e9 },
    ], maxG1));
    fila.append(caja);
    fila.append(el("span", fmt(f.Alemania + f.Francia), "barra-etiqueta"));
    cont1.append(fila);
  });
  ponerTexto("f-g1", `Alemania: ${fmt(g1.reduce((s, f) => s + f.Alemania, 0))} programas · Francia: ${fmt(g1.reduce((s, f) => s + f.Francia, 0))}. ` +
    `Tecnología: ${pct(a.tecnologia_pct)} del catálogo. La mayoría de la oferta es para quien ya terminó la carrera.`);

  // G2: tipo de costo por nivel (DAAD, 100 %)
  const colores2 = { "Sin matrícula": COLOR.azul, "Varía o bajo consulta": COLOR.aqua, "Con matrícula publicada": COLOR.naranja, "No informado": COLOR.gris };
  const cont2 = limpiar(document.getElementById("g2"));
  a.g2_costo_nivel_daad.forEach((f) => {
    const fila = el("div", null, "barra-fila");
    fila.style.gridTemplateColumns = "minmax(120px, 190px) 1fr";
    fila.append(el("span", `${f.nivel} (n = ${fmt(f.n)})`));
    fila.append(apilada(Object.entries(f.valores).map(([nombre, valor]) => ({
      nombre, valor, color: colores2[nombre], minimo: 9,
    })), 100));
    cont2.append(fila);
  });
  const leyenda2 = limpiar(document.getElementById("l-g2"));
  Object.entries(colores2).forEach(([nombre, color]) => {
    const item = el("span");
    const punto = el("i", null, "punto");
    punto.style.background = color;
    item.append(punto, document.createTextNode(nombre));
    leyenda2.append(item);
  });
  ponerTexto("f-g2", "Doctorados casi todos sin matrícula; en pregrado y maestría crece el 'varía o bajo consulta' (información incompleta). Verifique esos casos antes de recomendarlos.");

  // G3: matrícula de los programas que cobran
  const g3 = a.g3_matricula;
  ponerTexto("t-g3", `La mitad cobra menos de ${fmt(g3.mediana)} EUR por semestre`);
  columnas(document.getElementById("g3"),
    g3.histograma.map((b) => ({
      etiqueta: fmt(b.desde),
      valores: [{ valor: b.n, color: COLOR.azul, nombre: `${fmt(b.desde)}-${fmt(b.hasta)} EUR:` }],
    })), 150);
  ponerTexto("f-g3", `n = ${fmt(g3.n)} programas · mediana ${fmt(g3.mediana)} EUR · Q1 ${fmt(g3.q1)} · Q3 ${fmt(g3.q3)} EUR. ` +
    `Asimetría ${fmt(g3.asimetria, 2)}; ${g3.n_atipicos} atípicos por encima de ${fmt(g3.limite_atipicos)} EUR (MBA y escuelas privadas). ` +
    `Use la mediana, no la media, como referencia.`);

  // G4: costo mínimo del primer año
  const g4 = a.g4_costo_primer_anio;
  const maxG4 = Math.max(...g4.map((e) => e.total_usd));
  ponerTexto("t-g4", `Estudiar “gratis” en Alemania cuesta al menos ${fmt(g4[0].total_sbu, 0)} salarios básicos el primer año`);
  const cont4 = limpiar(document.getElementById("g4"));
  g4.forEach((e) => {
    const fila = el("div", null, "barra-fila");
    fila.append(el("span", e.escenario));
    fila.append(apilada([
      { nombre: "Fondos para la visa", valor: e.fondos_usd, color: COLOR.azul, texto: fmt(e.fondos_usd), minimo: 1e9 },
      { nombre: "Matrícula", valor: e.matricula_usd, color: COLOR.naranja, texto: fmt(e.matricula_usd), minimo: 1e9 },
    ], maxG4));
    fila.append(el("span", `${fmt(e.total_usd)} USD · ${fmt(e.total_sbu, 0)} SBU`, "barra-etiqueta"));
    cont4.append(fila);
  });
  ponerTexto("f-g4", "Azul: fondos que exige la visa. Naranja: matrícula del primer año. Francia no publica la matrícula en el catálogo. *Solo los fondos mínimos de la visa; el gasto real es mayor.");

  // G5: idioma por país
  const colores5 = { "Sin barrera": COLOR.azul, "Barrera parcial": COLOR.aqua, "Barrera alta": COLOR.naranja, "No informado": COLOR.gris };
  const cont5 = limpiar(document.getElementById("g5"));
  a.g5_idioma_pais.forEach((p) => {
    const fila = el("div", null, "barra-fila");
    fila.style.gridTemplateColumns = "minmax(120px, 190px) 1fr";
    fila.append(el("span", `${p.pais} (n = ${fmt(p.n)})`));
    fila.append(apilada(Object.entries(p.valores).map(([nombre, valor]) => ({
      nombre, valor, color: colores5[nombre], minimo: 7,
    })), 100));
    cont5.append(fila);
  });
  const leyenda5 = limpiar(document.getElementById("l-g5"));
  const nombres5 = { "Sin barrera": "Solo inglés o español", "Barrera parcial": "Inglés + alemán/francés", "Barrera alta": "Sin inglés", "No informado": "No informado" };
  Object.entries(colores5).forEach(([nombre, color]) => {
    const item = el("span");
    const punto = el("i", null, "punto");
    punto.style.background = color;
    item.append(punto, document.createTextNode(nombres5[nombre]));
    leyenda5.append(item);
  });
  ponerTexto("t-g5", `El ${fmt(a.pct_solo_ingles, 0)} % de los programas se puede cursar solo en inglés`);
  ponerTexto("f-g5", "El foco de preparación debe ser la certificación de inglés (B2-C1), no el alemán o el francés.");

  // G6: ciudades
  const g6 = a.g6_top_ciudades;
  barrasH(document.getElementById("g6"), g6.map((c) => ({
    etiqueta: c.ciudad, valor: c.n, color: COLOR_PAIS[c.pais] || COLOR.gris,
  })));
  ponerTexto("f-g6", `Las 10 ciudades principales reúnen el ${fmt(a.g6_pct_top10, 1)} % de la oferta. ` +
    "La Brújula debe mostrar también ciudades medianas, más baratas para vivir.");

  // G8: embudo
  const g8 = a.g8_embudo;
  ponerTexto("t-g8", `La Brújula reduce ${fmt(g8[0].programas)} programas a ${fmt(g8[g8.length - 1].programas)} opciones`);
  barrasH(document.getElementById("g8"), g8.map((p) => ({
    etiqueta: p.paso,
    valor: p.programas,
    color: COLOR.azul,
    texto: `${fmt(p.programas)} (${fmt(p.pct, 1)} %)`,
  })), { max: g8[0].programas });
  ponerTexto("f-g8", "Cada barra aplica un filtro más. Lo que queda es una lista corta y verificable: la propuesta de valor del proyecto.");
}

function pintarConvocatorias(lista) {
  const cont = limpiar(document.getElementById("lista-convocatorias"));
  const vigentes = lista.filter((c) => c.estado !== "Cerrada");
  const cerradas = lista.length - vigentes.length;
  vigentes.forEach((c) => {
    const tarjeta = el("article", null, "convocatoria");
    const izquierda = el("div");
    const titulo = el("h4", c.nombre);
    const tag = el("span", c.estado === "Abierta" ? "Abierta" : "Por verificar",
      `estado-tag ${c.estado === "Abierta" ? "abierta" : "verificar"}`);
    titulo.append(tag);
    izquierda.append(titulo);
    izquierda.append(el("p", `${c.tipo} · ${c.pais} · ${c.nivel}`, "meta"));
    const enlace = el("a", "Convocatoria oficial");
    enlace.href = c.enlace_oficial;
    enlace.target = "_blank";
    enlace.rel = "noopener noreferrer";
    izquierda.append(enlace);
    const derecha = el("div", null, "dias");
    derecha.textContent = diasTexto(c.dias_para_cierre);
    derecha.append(el("small", `cierra ${fechaCorta(c.fecha_cierre)}`));
    tarjeta.append(izquierda, derecha);
    cont.append(tarjeta);
  });
  if (cerradas) {
    cont.append(el("p", `${cerradas} convocatoria(s) ya cerrada(s) no se muestran.`, "nota"));
  }
}

function pintarBecas(a) {
  const serie = a.g9_becas_anio.serie;
  const pico = a.g9_becas_anio.pico;
  const ultimo = serie[serie.length - 1];
  ponerTexto("t-g9", `Las becas internacionales pasaron de ${fmt(pico.internacional)} en ${pico.anio} a ${fmt(ultimo.internacional)} en ${ultimo.anio}`);
  columnas(document.getElementById("g9"), serie.map((s) => ({
    etiqueta: String(s.anio),
    valores: [
      { valor: s.nacional, color: COLOR.gris, nombre: "Nacional" },
      { valor: s.internacional, color: COLOR.azul, nombre: "Internacional" },
    ],
  })), 170);
  ponerTexto("f-g9", `Total de becas en la base: ${fmt(a.becas_totales)}. Las internacionales casi desaparecieron después de 2013: ` +
    "las oportunidades para estudiar afuera hoy vienen de fuentes externas.");

  const g10 = a.g10_destinos;
  ponerTexto("t-g10", `Alemania y Francia recibieron solo el ${fmt(a.pct_becas_en_catalogo, 1)} % de los becarios internacionales`);
  barrasH(document.getElementById("g10"), g10.map((d) => ({
    etiqueta: d.pais, valor: d.n, color: d.en_catalogo ? COLOR.azul : COLOR.gris,
  })));
  ponerTexto("f-g10", "Los destinos tradicionales fueron Cuba, Estados Unidos, España y Reino Unido, que todavía no están en el catálogo.");

  const g11 = a.g11_provincias;
  const cont11 = limpiar(document.getElementById("g11"));
  const maxG11 = Math.max(...g11.flatMap((p) => [p.poblacion_pct, p.becas_pct]));
  g11.forEach((p) => {
    const bloque = el("div", null, "barra-fila");
    bloque.style.gridTemplateColumns = "minmax(90px, 130px) 1fr";
    const etiqueta = el("span", p.provincia);
    const barras = el("div");
    [[p.poblacion_pct, COLOR.gris, "% población"], [p.becas_pct, COLOR.azul, "% becas"]].forEach(([valor, color, nombre]) => {
      const fila = el("div", null, "barra-fila");
      fila.style.gridTemplateColumns = "1fr 70px";
      fila.style.margin = "2px 0";
      const fondo = el("div", null, "barra-fondo");
      const barra = el("div", null, "barra-valor");
      barra.style.width = `${(valor / maxG11) * 100}%`;
      barra.style.background = color;
      fondo.append(barra);
      fila.append(fondo, el("span", `${fmt(valor, 1)} %`, "barra-etiqueta"));
      fila.title = nombre;
      barras.append(fila);
    });
    bloque.append(etiqueta, barras);
    cont11.append(bloque);
  });
  const guayas = g11.find((p) => p.provincia === "Guayas");
  const pichincha = g11.find((p) => p.provincia === "Pichincha");
  ponerTexto("t-g11", `Guayas tiene el ${fmt(guayas.poblacion_pct, 1)} % de la población, pero recibió el ${fmt(guayas.becas_pct, 1)} % de las becas`);
  ponerTexto("f-g11", `Pichincha recibió ${fmt(pichincha.representacion, 2)} veces lo que le correspondería por población; ` +
    `Guayas, ${fmt(guayas.representacion, 2)}. Datos del Censo 2022 de las tres provincias más pobladas.`);
}

// ---------- Brújula ----------

function tarjetaPrograma(p) {
  const tarjeta = el("article", null, "tarjeta-programa");
  tarjeta.append(el("h4", p.nombre));
  tarjeta.append(el("p", `${p.institucion}`, "meta"));
  tarjeta.append(el("p", `${p.ciudad} · ${p.pais} · ${p.nivel}`, "meta"));
  tarjeta.append(el("p", `${p.tipo_costo}${p.costo_minimo_primer_anio_usd !== null
    ? ` · mínimo primer año ${fmt(p.costo_minimo_primer_anio_usd)} USD` : ""}`, "meta"));
  const indice = el("span", `Índice ${fmt(p.indice_accesibilidad, 1)} / 100`, "indice");
  tarjeta.append(indice);
  if (p.virtual_disponible) tarjeta.append(el("p", "Modalidad virtual disponible", "meta"));
  if (p.enlace_oficial) {
    const enlace = el("a", "Ver programa oficial");
    enlace.href = p.enlace_oficial;
    enlace.target = "_blank";
    enlace.rel = "noopener noreferrer";
    tarjeta.append(enlace);
  }
  return tarjeta;
}

async function buscarBrujula(evento) {
  if (evento) evento.preventDefault();
  const formulario = document.getElementById("form-brujula");
  const datos = new FormData(formulario);
  const presupuesto = datos.get("presupuesto");
  const parametros = {
    nivel: datos.get("nivel"),
    solo_tecnologia: formulario.tecnologia.checked,
    max_resultados: 12,
    presupuesto_max_usd: presupuesto || null,
  };
  const estado = document.getElementById("estado-brujula");
  estado.textContent = "Buscando…";
  try {
    const { resultados } = await pedir("/api/brujula", parametros);
    const cont = limpiar(document.getElementById("resultados-brujula"));
    if (!resultados.length) {
      // sin resultados: se mantiene vacío el contenedor de tarjetas
      estado.textContent = "No hay programas con esos filtros. Prueba con más presupuesto o sin filtro de tecnología.";
      return;
    }
    estado.textContent = `Mostrando ${resultados.length} programas, del más accesible al menos accesible.`;
    resultados.forEach((p) => cont.append(tarjetaPrograma(p)));
  } catch (error) {
    estado.textContent = `No se pudo buscar: ${error.message}`;
  }
}

// ---------- Arranque ----------

async function iniciar() {
  try {
    const [resumen, analisis, convocatorias] = await Promise.all([
      pedir("/api/resumen"),
      pedir("/api/analisis"),
      pedir("/api/convocatorias"),
    ]);
    pintarKpis(resumen);
    pintarDiagnostico(analisis);
    pintarConvocatorias(convocatorias);
    pintarBecas(analisis);
    await buscarBrujula();
  } catch (error) {
    document.getElementById("estado-brujula").textContent =
      `No se pudieron cargar los datos. Revisa que el servidor esté activo. (${error.message})`;
  }
}

document.getElementById("form-brujula").addEventListener("submit", buscarBrujula);
iniciar();
