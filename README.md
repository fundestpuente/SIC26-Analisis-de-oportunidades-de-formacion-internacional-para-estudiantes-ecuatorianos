# EduConnection

Proyecto final del Módulo Python · Samsung Innovation Campus 2025 · Aula EC-A

EduConnection es una herramienta en Python que ayuda a un estudiante ecuatoriano a encontrar las oportunidades de estudio en el extranjero que de verdad puede aprovechar.

## Planteamiento

Cada vez que buscábamos becas o programas para estudiar afuera nos pasaba lo mismo. Información hay de sobra, pero está repartida en decenas de páginas, casi todo en inglés, y casi nunca dice cuánto cuesta en realidad. Mucha gente se cansa de buscar y termina sin postular a nada.

Según la UNESCO, apenas el 3,4 % de los universitarios ecuatorianos estudia en el extranjero (2023). Por eso quisimos responder con datos tres preguntas: qué opciones existen, cuáles son realmente accesibles y cuánto cuestan.

## Objetivos

**General:** crear en Python una herramienta que muestre a cada estudiante las oportunidades internacionales que de verdad puede aprovechar.

**Específicos:**

1. Integrar fuentes oficiales en una sola base de datos.
2. Limpiar y transformar los datos para poder comparar costos, idiomas y plazos.
3. Analizar con estadística descriptiva la oferta de programas y el acceso a becas públicas en Ecuador.
4. Construir la Brújula, un filtro que entrega una lista corta según el perfil del estudiante.

## Herramientas

- Python 3, en Jupyter Notebook y Google Colab
- pandas, para cargar, limpiar, unir y agrupar los datos
- NumPy, para cálculos y condiciones
- Matplotlib y Seaborn, para los gráficos
- scikit-learn (`MinMaxScaler`), para el índice de accesibilidad
- Git y GitHub, para el control de versiones

## Datos

| Archivo | De dónde viene | Registros |
|---|---|---:|
| `catalogo_europa.csv` | Catálogos oficiales del DAAD (Alemania) y Campus France (Francia) | 3.819 |
| `catalogo_tecnologia.csv` | Programas de tecnología del mismo catálogo | 411 |
| `convocatorias_ec.csv` | Convocatorias con financiamiento revisadas en sus sitios oficiales (Erasmus Mundus, CERN, UOC y MINEDEC, AUIP, entre otras) | 9 |
| `base_anonim_becas.csv` | Becarios de SENESCYT, Datos Abiertos Ecuador (2001-2022) | 53.325 |

Los datos originales están en `data/raw/` y no se modifican. En [`data/README.md`](data/README.md) se explica cada tabla y sus columnas.

## Qué hicimos

Las dos fuentes miden cosas distintas: el catálogo describe programas y la base de SENESCYT registra becas otorgadas. Por eso limpiamos cada una por separado y solo al final las cruzamos por país y nivel de estudios.

En la limpieza quitamos duplicados, unificamos textos y fechas y tratamos los valores vacíos. Como el catálogo casi no traía números, creamos nuestras propias variables:

- el costo mínimo del primer año, en dólares y en salarios básicos (matrícula + fondos que exige la visa);
- los días que faltan para el cierre de cada convocatoria;
- un índice de accesibilidad de 0 a 100, que pondera costo (60 %), idioma (30 %) y opción virtual (10 %).

Con eso respondimos 8 preguntas sobre oferta, costos, idioma, plazos y becas, y armamos 11 gráficos.

## Resultados

- Solo 1.178 de 3.819 programas (30,8 %) se pueden cursar sin pagar matrícula y sin saber alemán o francés.
- "Sin matrícula" no significa gratis. Para la visa alemana hay que demostrar 11.904 euros al año, unos 13.043 USD, que equivalen a 27 salarios básicos.
- El 37,6 % de los programas no publica su costo.
- Las becas internacionales de SENESCYT pasaron de 4.146 en 2013 a 3 en 2022. Además, se concentraron en Pichincha, que recibió el 26,6 % de las becas teniendo el 18,2 % de la población.

La Brújula pone todo esto en práctica. Por ejemplo, para un estudiante que busca una maestría en tecnología, sin pagar matrícula y en inglés:

```python
brujula(df_limpio, nivel="Maestría", solo_tecnologia=True, presupuesto_max_usd=14000)
```

De 3.819 programas quedan 130, ordenados por el índice de accesibilidad y con su enlace oficial para verificarlos.

![Filtros de la Brújula](img/g8_embudo_brujula.png)

## Estructura del repositorio

```
├── Brujula_Oportunidades_EC.ipynb   # notebook con todo el proceso
├── README.md
├── requirements.txt
├── data/
│   ├── README.md                    # descripción de las tablas
│   ├── raw/                         # datos originales
│   └── processed/                   # datos limpios y tablas de resultados
└── img/                             # gráficos del análisis
```

## Cómo ejecutarlo

En Google Colab: abrir el notebook desde GitHub (*Archivo → Abrir cuaderno → GitHub*) y ejecutar todo (*Entorno de ejecución → Ejecutar todas*).

En la computadora:

```bash
pip install -r requirements.txt
jupyter notebook Brujula_Oportunidades_EC.ipynb
```

Los valores externos (tipo de cambio, fondos para la visa, salario básico y fecha de referencia) están juntos en una celda al inicio del notebook, por si hay que actualizarlos.

## Limitaciones

- Por ahora solo cubre Alemania, Francia y 9 convocatorias. Nos gustaría sumar España y Estados Unidos, que son los destinos donde más han estudiado los becarios ecuatorianos.
- Campus France no publica el costo de la matrícula.
- Los fondos para la visa son el mínimo legal, no el costo de vida real.
- La base de SENESCYT llega hasta 2022.

## Equipo

- Danny Tiupul
- Ivan Vargas
- Jose Vallejos
- Luis Ayala
- Roberto Carlos Barrera Guaranda
