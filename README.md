# EduConnection
**Análisis de oportunidades de formación internacional para estudiantes ecuatorianos**

**Curso:** Samsung Innovation Campus – Módulo de Python (Ecuador 2026)
**Sección:** EC - A

---

## 👥 Integrantes del Grupo
- Danny Tiupul (líder)
- Luis Ayala
- Roberto Barrera
- Josue Vargas
- Jose Vallejos

---

## 📝 Descripción del Proyecto

### Planteamiento del problema
Los estudiantes universitarios en Ecuador que buscan oportunidades de formación internacional (becas, intercambios académicos, cursos, programas de investigación y capacitaciones) tienen dificultades para encontrar, organizar y comparar la información disponible. Estas oportunidades están dispersas en distintas páginas web, instituciones y plataformas, lo que complica conocer sus requisitos, costos, idiomas, modalidades y fechas límite de postulación. Además, no existe un diagnóstico consolidado que indique qué tipo de formación predomina, qué proporción ofrece financiamiento completo y cuánto pesa el idioma como filtro de acceso.

### Propuesta
Como proyecto del Módulo de Python se desarrolla un prototipo de análisis estadístico sobre un catálogo recopilado de oportunidades educativas internacionales disponibles para estudiantes ecuatorianos. La información se limpia, se procesa y se analiza para caracterizar la oferta según su tipo, región, idioma, modalidad, financiamiento y calendario de cierre.

### Objetivo general
Analizar un catálogo verificado de oportunidades de formación internacional para caracterizar la oferta disponible para estudiantes ecuatorianos y orientar sus estrategias de postulación y preparación.

### Objetivos específicos
1. Recopilar y unificar en un solo dataset oportunidades de Europa, América y otras regiones, citando la fuente oficial de cada registro.
2. Limpiar y estandarizar los datos (categorías, idiomas, fechas y tipos de financiamiento) con `pandas`.
3. Aplicar estadística descriptiva, principalmente sobre variables categóricas y variables derivadas, para identificar qué tipos de oportunidad, idiomas y modalidades predominan.
4. Visualizar los resultados con gráficos que faciliten la comparación entre regiones, financiamiento y fechas de cierre.
5. Permitir filtrar oportunidades por país, idioma, tipo o modalidad según el perfil del estudiante.

### Variables del dataset
| Variable | Descripción |
|---|---|
| `id` | Identificador único |
| `nombre` | Nombre de la oportunidad |
| `institucion` | Institución u organismo que la ofrece |
| `tipo` | Beca, intercambio, curso, investigación, capacitación, etc. |
| `pais_o_alcance` | País o región |
| `modalidad` | Presencial, virtual o híbrida |
| `idioma` | Idioma requerido |
| `requisitos` | Requisitos principales |
| `costo_o_beneficio` | Financiamiento total, parcial o pagado |
| `fecha_cierre` | Fecha límite de postulación |
| `estado_convocatoria` | Abierta, cerrada o recurrente |
| `enlace_oficial` | Fuente oficial |
| `fecha_consulta` | Fecha en que se verificó la información |

---

## 📊 Resultados
<!-- Completar con los hallazgos reales del notebook (main.ipynb) -->
- Distribución de oportunidades por tipo: _pendiente_
- Porcentaje con financiamiento total vs. parcial vs. pagado: _pendiente_
- Idiomas predominantes: _pendiente_
- Regiones con más oferta: _pendiente_
- Meses con más cierres de convocatoria: _pendiente_

Los gráficos generados se guardan en la carpeta `graphs/`.

---

## ⚙️ Instrucciones de Instalación y Ejecución

### Requisitos
- **Python 3.13+**
- **Librerías:** incluidas en `requirements.txt`
- **Jupyter Notebook** o **VS Code** con la extensión de Jupyter

### 🪜 Pasos de Ejecución

1. **Clonar el repositorio:**
```bash
git clone https://github.com/fundestpuente/SIC26-Analisis-de-oportunidades-de-formacion-internacional-para-estudiantes-ecuatorianos.git
cd SIC26-Analisis-de-oportunidades-de-formacion-internacional-para-estudiantes-ecuatorianos
```

2. **Instalar dependencias:**
```bash
pip install -r requirements.txt
```

3. **Abrir el notebook principal:**
```bash
jupyter notebook main.ipynb
```
o directamente desde VS Code con la extensión de Jupyter.

---

## 📂 Estructura del Código
```
SIC26-Analisis-de-oportunidades-de-formacion-internacional/
│
├── data/
│   ├── raw/               # Datos originales de cada fuente
│   └── processed/         # Dataset unificado y limpio (.csv)
│
├── graphs/                # Gráficos generados automáticamente (.png)
│
├── src/                   # Funciones de limpieza, análisis y gráficos (.py)
│
├── main.ipynb             # Notebook principal del proyecto
├── requirements.txt       # Dependencias del entorno
├── .gitignore
└── README.md
```

---

## ✅ Herramientas Implementadas
- **Lenguaje:** Python 3.13+
- **Librerías principales:** `pandas`, `numpy`, `matplotlib`, `seaborn`
- **Otras herramientas:** Jupyter Notebook / VS Code, Git + GitHub

---

## 🌱 Impacto del Proyecto
- **Inclusión y equidad:** reduce la brecha de información entre los estudiantes que ya conocen cómo postular al extranjero y los que no tienen orientación.
- **Para estudiantes:** les ayuda a identificar oportunidades acordes a su perfil, idioma y presupuesto, y a planificar con tiempo según las fechas de cierre.
- **Para universidades:** da a las áreas de relaciones internacionales y orientación académica un diagnóstico consolidado de la oferta.
- **Escalabilidad:** el dataset puede actualizarse periódicamente y el análisis puede convertirse en un buscador o una aplicación con interfaz gráfica en módulos posteriores.
