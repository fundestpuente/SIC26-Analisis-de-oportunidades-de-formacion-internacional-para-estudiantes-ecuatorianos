# Brújula de Oportunidades EC

Proyecto final del Módulo Python · Samsung Innovation Campus 2025 · Aula EC-A

Brújula de Oportunidades EC es una aplicación web que ayuda a un estudiante ecuatoriano a encontrar las oportunidades de estudio en el extranjero que de verdad puede aprovechar. Consolida catálogos oficiales y convocatorias, calcula el costo real del primer año y ordena los programas según qué tan accesibles son para cada perfil.

Está construida con **Python (FastAPI, pandas)** en el backend y **HTML, CSS y JavaScript** en el frontend. La lógica de limpieza y análisis viene del notebook `Brujula_Oportunidades_EC.ipynb`.

## Planteamiento

Cada vez que buscábamos becas o programas para estudiar afuera nos pasaba lo mismo. Información hay de sobra, pero está repartida en decenas de páginas, casi todo en inglés, y casi nunca dice cuánto cuesta en realidad. Mucha gente se cansa de buscar y termina sin postular a nada.

Según la UNESCO, apenas el 3,4 % de los universitarios ecuatorianos estudia en el extranjero (2023). Por eso quisimos responder con datos tres preguntas: qué opciones existen, cuáles son realmente accesibles y cuánto cuestan.

## Objetivos

**General:** crear una herramienta que muestre a cada estudiante las oportunidades internacionales que de verdad puede aprovechar.

**Específicos:**

1. Integrar fuentes oficiales en una sola base de datos.
2. Limpiar y transformar los datos para poder comparar costos, idiomas y plazos.
3. Analizar con estadística descriptiva la oferta de programas y el acceso a becas públicas en Ecuador.
4. Construir la Brújula, un filtro que entrega una lista corta según el perfil del estudiante.

## Herramientas

- Python 3.12 o superior
- FastAPI y Uvicorn, para la API y el servidor web
- pandas y NumPy, para cargar, limpiar, unir y calcular
- HTML, CSS y JavaScript, para la página (sin librerías externas)
- Jupyter Notebook o Google Colab, para el análisis original
- Matplotlib, Seaborn y scikit-learn, para los gráficos y el índice de accesibilidad en el notebook
- Git y GitHub, para el control de versiones

## Datos

| Archivo | De dónde viene | Registros |
|---|---|---:|
| `catalogo_europa.csv` | Catálogos oficiales del DAAD (Alemania) y Campus France (Francia) | 3.819 |
| `catalogo_tecnologia.csv` | Programas de tecnología del mismo catálogo | 411 |
| `convocatorias_ec.csv` | Convocatorias con financiamiento revisadas en sus sitios oficiales (Erasmus Mundus, CERN, UOC y MINEDEC, AUIP, entre otras) | 9 |
| `base_anonim_becas.csv` | Becarios de SENESCYT, Datos Abiertos Ecuador (2001-2022) | 53.325 |

Los datos originales están en `data/raw/` y no se modifican. Al iniciar, la aplicación los lee y los procesa en memoria; no escribe archivos nuevos.

## Qué hicimos

Las dos fuentes miden cosas distintas: el catálogo describe programas y la base de SENESCYT registra becas otorgadas. Por eso limpiamos cada una por separado y solo al final las cruzamos por país y nivel de estudios.

En la limpieza quitamos duplicados, unificamos textos y fechas, tratamos los valores vacíos y convertimos a número los montos que venían como texto. Como el catálogo casi no traía números, creamos nuestras propias variables:

- el costo mínimo del primer año, en dólares y en salarios básicos (matrícula + fondos que exige la visa);
- los días que faltan para el cierre de cada convocatoria;
- un índice de accesibilidad de 0 a 100, que pondera costo (60 %), idioma (30 %) y opción virtual (10 %).

Con eso respondimos 8 preguntas sobre oferta, costos, idioma, plazos y becas, y armamos 11 gráficos. La aplicación muestra esos resultados en una página y permite buscar programas según el perfil.

## Resultados

- Solo 1.178 de 3.819 programas (30,8 %) se pueden cursar sin pagar matrícula y sin saber alemán o francés.
- "Sin matrícula" no significa gratis. Para la visa alemana hay que demostrar 11.904 euros al año, unos 13.043 USD, que equivalen a 27 salarios básicos.
- El 37,6 % de los programas no publica su costo.
- Las becas internacionales de SENESCYT pasaron de 4.146 en 2013 a 3 en 2022. Además, se concentraron en Pichincha, que recibió el 26,6 % de las becas teniendo el 18,2 % de la población.

La Brújula pone todo esto en práctica. Por ejemplo, para un estudiante que busca una maestría en tecnología, sin pagar matrícula, en inglés y con un presupuesto de 14.000 USD para el primer año, quedan 130 programas de 3.819, ordenados por el índice de accesibilidad y con su enlace oficial para verificarlos.

## Cómo ejecutar la aplicación

Los comandos son para PowerShell, desde la carpeta del proyecto.

1. Crear el entorno virtual (solo la primera vez):

   ```powershell
   python -m venv .venv
   ```

2. Instalar las dependencias dentro del entorno virtual (solo la primera vez):

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Iniciar el servidor:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
   ```

4. Abrir en el navegador: http://localhost:8000

Para detener el servidor presiona `Ctrl+C`. La documentación interactiva de la API está en http://localhost:8000/docs.

La fecha de referencia para contar los días de cierre es 28-11-2026. Para cambiarla, define la variable de entorno `FECHA_REFERENCIA` (formato `AAAA-MM-DD`) antes de iniciar el servidor. Los valores externos (tipo de cambio, fondos para la visa, salario básico) están en `app/analisis.py`.

### Notebook

El análisis completo, con cada etapa comentada, está en `Brujula_Oportunidades_EC.ipynb`. Para ejecutarlo en Google Colab, abre el archivo desde GitHub (*Archivo → Abrir cuaderno → GitHub*) y usa *Entorno de ejecución → Ejecutar todas*. En una computadora local, instala las dependencias del entorno virtual y ejecuta `jupyter notebook Brujula_Oportunidades_EC.ipynb`.

## API

| Ruta | Descripción |
|---|---|
| `GET /` | Página principal |
| `GET /api/resumen` | Cifras clave de la pregunta principal |
| `GET /api/analisis` | Datos de las gráficas y estadísticas del notebook |
| `GET /api/brujula` | Búsqueda por perfil. Parámetros: `nivel` (Pregrado, Maestría o Doctorado), `solo_tecnologia`, `presupuesto_max_usd` y `max_resultados` |
| `GET /api/convocatorias` | Convocatorias ordenadas por fecha de cierre |

## Estructura del repositorio

```
├── Brujula_Oportunidades_EC.ipynb   # notebook con todo el proceso de análisis
├── app/
│   ├── main.py                      # API FastAPI y ruta de la página
│   └── analisis.py                  # limpieza, transformación y cálculos
├── web/
│   ├── index.html                   # página
│   └── static/
│       ├── styles.css               # estilos
│       └── app.js                   # consumo de la API y gráficas
├── data/
│   └── raw/                         # datos originales (no se modifican)
├── requirements.txt
└── README.md
```

## Limitaciones

- Por ahora solo cubre Alemania, Francia y 9 convocatorias. Nos gustaría sumar España y Estados Unidos, que son los destinos donde más han estudiado los becarios ecuatorianos.
- Campus France no publica el costo de la matrícula.
- Los fondos para la visa son el mínimo legal, no el costo de vida real.
- La base de SENESCYT llega hasta 2022 y está anonimizada: no permite contar personas distintas.
- Los resultados describen los datos disponibles; no explican por sí solos por qué un estudiante no postula.

## Equipo

- Danny Tiupul
- Ivan Vargas
- Jose Vallejos
- Luis Ayala
- Roberto Carlos Barrera Guaranda
