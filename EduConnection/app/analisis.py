"""Lógica de limpieza, transformación y análisis del notebook
Brujula_Oportunidades_EC.ipynb, reescrita como funciones reutilizables.

Los datos se leen de data/raw/ (no se modifican). Los resultados se
calculan una sola vez y se guardan en memoria (ver cargar_datos()).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
RUTA_DATOS = RAIZ / "data" / "raw"

# Parámetros (mismos valores que la celda de parámetros del notebook)
FECHA_REFERENCIA = pd.Timestamp(os.getenv("FECHA_REFERENCIA", "2026-11-28"))
TASA_EUR_USD = 1.0957
FONDOS_VISA_EUR_MES = {"Alemania": 992.00, "Francia": 877.50}
SBU_ECUADOR_USD = 482.0
POBLACION_PCT_CENSO_2022 = {"Guayas": 25.9, "Pichincha": 18.2, "Manabí": 9.4}

NIVELES_COMUNES = ["Pregrado", "Maestría", "Doctorado"]


@dataclass
class Datos:
    df: pd.DataFrame          # catálogo + convocatorias, limpio y transformado
    becas: pd.DataFrame      # base SENESCYT limpia (solo para agregados)


# ---------------------------------------------------------------------------
# Etapa 1 y 2: carga y limpieza del catálogo
# ---------------------------------------------------------------------------
def _cargar_catalogo() -> pd.DataFrame:
    archivos = {
        "catalogo_europa": "catalogo_europa.csv",
        "catalogo_tecnologia": "catalogo_tecnologia.csv",
        "convocatorias_ec": "convocatorias_ec.csv",
    }
    tablas = []
    for nombre, archivo in archivos.items():
        tabla = pd.read_csv(RUTA_DATOS / archivo, encoding="utf-8-sig")
        tabla["archivo_origen"] = nombre
        tablas.append(tabla)
    return pd.concat(tablas, ignore_index=True)


def _limpiar_catalogo(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # 2.2 Faltantes con etiqueta explícita (no se imputan costos)
    df["area"] = df["area"].fillna("No informado")
    df["idioma"] = df["idioma"].fillna("No informado")
    df["modalidad"] = df["modalidad"].fillna("No indicada")
    df["ciudad"] = df["ciudad"].fillna("Varias o no aplica")

    # 2.3 Duplicados: catalogo_tecnologia es copia de un subconjunto de catalogo_europa
    ids_tecnologia = set(df.loc[df["archivo_origen"] == "catalogo_tecnologia", "id"])
    df["es_tecnologia"] = df["id"].isin(ids_tecnologia)
    df = df.drop_duplicates(subset="id", keep="first").reset_index(drop=True)

    # 2.4 Tipos y textos
    for col in ["fecha_cierre", "fecha_apertura", "fecha_consulta"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    for col in ["nombre", "institucion", "ciudad", "pais_o_alcance"]:
        df[col] = df[col].str.strip()

    # 2.5 a) Notas internas pegadas al nombre (fichas de Campus France desactualizadas)
    marca_nota = df["nombre"].str.contains("METTRE A JOUR|A REVOIR", regex=True)
    df["ficha_desactualizada"] = marca_nota
    df.loc[marca_nota, "nombre"] = df.loc[marca_nota, "nombre"].str.replace(
        r"^.*?(?:DEPUIS|DATE DE)\s+(?:[A-Z]+\s+)?\d{4}!*\s*", "", regex=True
    )
    return df


# ---------------------------------------------------------------------------
# Etapa 3: normalización y transformación
# ---------------------------------------------------------------------------
def _transformar_catalogo(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    es_catalogo = df["clase_registro"] == "catalogo"
    df["fuente_corta"] = np.select(
        [df["fuente"].fillna("").str.startswith("DAAD"),
         df["fuente"].fillna("").str.startswith("Campus France")],
        ["DAAD", "Campus France"],
        default="Convocatoria verificada",
    )

    # 3.x Nivel académico
    mapa_nivel = {
        "pregrado": "Pregrado", "maestria": "Maestría", "doctorado": "Doctorado",
        "escuela_de_investigacion": "Doctorado", "curso_corto": "Curso corto / otro",
        "curso_de_idiomas": "Curso corto / otro", "preparatorio": "Curso corto / otro",
    }
    df["nivel"] = df["nivel_academico"].map(mapa_nivel)

    reglas_nivel = {
        "Doctorado": r"\bph\.?d\b|doctora",
        "Maestría": r"\bmaster|\bmastère|\bmsc\b|\bmba\b|\bemba\b|\bll\.?m\b|\bms\b|\bma\b|\bmeng\b",
        "Pregrado": r"\bbachelor|\bbba\b|\bbsc\b|\bba\b|\bll\.?b\b|\blicence\b",
        "Curso corto / otro": r"summer|winter|school|course|certificate|diploma|workshop|semester|program|introduction|training",
    }
    es_campus_france = df["fuente_corta"] == "Campus France"
    for nivel, patron in reglas_nivel.items():
        coincide = (es_campus_france & df["nivel"].isna()
                    & df["nombre"].str.contains(patron, case=False, regex=True))
        df.loc[coincide, "nivel"] = nivel

    nivel_convocatoria = (
        df["nivel_academico"].str.replace("maestria", "maestría", regex=False)
        .str.replace(" | ", " / ", regex=False)
        .str.capitalize()
    )
    df["nivel"] = df["nivel"].mask(~es_catalogo, nivel_convocatoria)
    df["nivel"] = df["nivel"].fillna("No informado")

    # Idioma -> barrera
    idioma = df["idioma"].str.lower()
    en_ingles_o_espanol = idioma.str.contains("english|inglés|spanish|español", regex=True)
    otros_idiomas = idioma.str.replace(
        r"english|inglés|spanish|español|\(total\)|\(total o parcial\)|\|", "", regex=True
    ).str.strip()
    tiene_otro_idioma = (otros_idiomas != "") | idioma.str.contains("parcial", regex=False)
    df["barrera_idioma"] = np.select(
        [idioma == "no informado",
         en_ingles_o_espanol & ~tiene_otro_idioma,
         en_ingles_o_espanol & tiene_otro_idioma],
        ["No informado", "Sin barrera", "Barrera parcial"],
        default="Barrera alta",
    )
    df["n_idiomas"] = np.where(
        idioma == "no informado", np.nan,
        idioma.str.count(r"\|") + 1 + idioma.str.contains("parcial", regex=False).astype(int),
    )

    # Costo: tipo + monto numérico (EUR por semestre)
    costo_texto = df["costo_o_beneficio"].fillna("")
    es_monto = costo_texto.str.fullmatch(r"[\d,]+")
    df["tipo_costo"] = np.select(
        [~es_catalogo,
         costo_texto == "No tuition fees",
         es_monto,
         costo_texto.isin(["Tuition varies", "Price only on request"])],
        ["No aplica (convocatoria)", "Sin matrícula", "Con matrícula publicada", "Varía o bajo consulta"],
        default="No informado",
    )
    df["matricula_semestral_eur"] = np.where(
        costo_texto == "No tuition fees", 0.0,
        pd.to_numeric(costo_texto.where(es_monto).str.replace(",", "", regex=False), errors="coerce"),
    )
    df["matricula_anual_eur"] = df["matricula_semestral_eur"] * 2

    # Costo mínimo del primer año (solo grado): matrícula + fondos de la visa
    es_grado = es_catalogo & df["nivel"].isin(NIVELES_COMUNES)
    df["fondos_visa_anual_eur"] = df["pais_o_alcance"].map(FONDOS_VISA_EUR_MES) * 12
    df["costo_minimo_primer_anio_usd"] = np.where(
        es_grado,
        (df["matricula_anual_eur"] + df["fondos_visa_anual_eur"]) * TASA_EUR_USD,
        np.nan,
    )
    df["costo_minimo_primer_anio_usd"] = df["costo_minimo_primer_anio_usd"].round(2)
    df["costo_en_sbu"] = (df["costo_minimo_primer_anio_usd"] / SBU_ECUADOR_USD).round(1)

    # Convocatorias: plazos y estado calculado
    df["dias_para_cierre"] = (df["fecha_cierre"] - FECHA_REFERENCIA).dt.days
    df["duracion_ventana_dias"] = (df["fecha_cierre"] - df["fecha_apertura"]).dt.days
    df["estado_calculado"] = np.select(
        [es_catalogo,
         df["estado_convocatoria"] == "sin_verificar",
         df["dias_para_cierre"] < 0],
        ["No aplica (catálogo)", "Por verificar", "Cerrada"],
        default="Abierta",
    )
    df["n_paises"] = df["pais_o_alcance"].str.count(r"\|") + 1
    df["requiere_preseleccion_nacional"] = df["via_postulacion"].eq("preseleccion_minedec")
    df["virtual_disponible"] = df["modalidad"].isin(["virtual_disponible", "virtual"])

    # Respuesta a la pregunta principal
    df["sin_barreras"] = (
        es_catalogo
        & (df["tipo_costo"] == "Sin matrícula")
        & (df["barrera_idioma"] == "Sin barrera")
        & ~df["ficha_desactualizada"]
    )

    # 3.1 Índice de accesibilidad (0-100)
    con_costo = df["costo_minimo_primer_anio_usd"].notna()
    minimo = df.loc[con_costo, "costo_minimo_primer_anio_usd"].min()
    maximo = df.loc[con_costo, "costo_minimo_primer_anio_usd"].max()
    df["costo_minimo_primer_anio_usd_minmax"] = np.nan
    df.loc[con_costo, "costo_minimo_primer_anio_usd_minmax"] = (
        (df.loc[con_costo, "costo_minimo_primer_anio_usd"] - minimo) / (maximo - minimo)
    )
    puntaje_idioma = df["barrera_idioma"].map(
        {"Sin barrera": 1.0, "Barrera parcial": 0.5, "Barrera alta": 0.0, "No informado": 0.0}
    )
    df["indice_accesibilidad"] = (
        100 * (0.6 * (1 - df["costo_minimo_primer_anio_usd_minmax"])
               + 0.3 * puntaje_idioma
               + 0.1 * df["virtual_disponible"].astype(float))
    ).round(1)
    df["nivel_accesibilidad"] = pd.cut(
        df["indice_accesibilidad"], bins=[0, 60, 85, 100],
        labels=["Baja (0-60)", "Media (60-85)", "Alta (85-100)"], include_lowest=True,
    )
    return df


# ---------------------------------------------------------------------------
# Base SENESCYT (Etapa 2.6 y 3.2): solo se usan agregados, nunca datos personales
# ---------------------------------------------------------------------------
def _limpiar_becas() -> pd.DataFrame:
    becas = pd.read_csv(RUTA_DATOS / "base_anonim_becas.csv", encoding="utf-8",
                        encoding_errors="replace", low_memory=False)
    becas = becas.rename(columns=lambda c: "anio_suscripcion" if "suscripcion" in c else c)

    # a) Filas basura y b) texto en mayúsculas
    filas_basura = becas.drop(columns="cod_final").isna().all(axis=1)
    becas = becas[~filas_basura].copy()
    columnas_texto = [c for c in becas.columns if not pd.api.types.is_numeric_dtype(becas[c])]
    for col in columnas_texto:
        becas[col] = becas[col].str.replace("\xa0", " ", regex=False).str.strip().str.upper()

    # c) Marcas de "sin dato" -> vacío real
    marcas_vacio = ["-", "N/D", "NO REGISTRADO", "NO EXISTE", ""]
    for col in columnas_texto:
        becas[col] = becas[col].mask(becas[col].isin(marcas_vacio))

    # d) Duplicados exactos
    becas = becas.drop_duplicates().reset_index(drop=True)

    # e) Fechas: número de serie de Excel o texto AAAA-MM-DD
    def convertir_fecha(serie):
        numero = pd.to_numeric(serie, errors="coerce")
        desde_excel = pd.to_datetime(numero, unit="D", origin="1899-12-30")
        desde_texto = pd.to_datetime(serie.where(numero.isna()), format="%Y-%m-%d", errors="coerce")
        return desde_excel.fillna(desde_texto)

    columnas_fecha = ["fecha_nacimiento", "fecha_inicio_financiamiento", "fecha_fin_financiamiento",
                      "fecha_inicio_estudios", "fecha_fin_estudios"]
    for col in columnas_fecha:
        becas[col] = convertir_fecha(becas[col])

    # f) Incoherencias
    dias_edad = (becas["fecha_inicio_estudios"] - becas["fecha_nacimiento"]).dt.days
    es_escolar = becas["nivel_detallado"] == "EDUCACION BASICA Y BACHILLERATO"
    edad_imposible = (dias_edad / 365.25 < 15) & ~es_escolar
    dias_estudio = (becas["fecha_fin_estudios"] - becas["fecha_inicio_estudios"]).dt.days
    dias_financiamiento = (becas["fecha_fin_financiamiento"] - becas["fecha_inicio_financiamiento"]).dt.days
    becas["dato_inconsistente"] = edad_imposible | (dias_estudio <= 0) | (dias_financiamiento < 0)

    # 3.2 Variables numéricas y armonización
    becas["anio"] = becas["anio_suscripcion"].astype("Int64")
    becas["edad_inicio_estudios"] = (dias_edad / 365.25).round(1).where(~edad_imposible)
    becas["duracion_estudios_meses"] = (dias_estudio / 30.44).round(1).where(dias_estudio > 0)
    becas["duracion_financiamiento_meses"] = (dias_financiamiento / 30.44).round(1).where(dias_financiamiento >= 0)

    mapa_nivel_becas = {
        "PREGRADO": "Pregrado", "MAESTRIA": "Maestría", "DOCTORADO": "Doctorado",
        "POSTDOCTORADO": "Doctorado", "ESPECIALIZACION": "Especialización",
        "TECNICO / TECNOLOGICO": "Técnico o tecnológico", "NIVELACION": "Nivelación o capacitación",
        "CAPACITACION": "Nivelación o capacitación", "EDUCACION BASICA Y BACHILLERATO": "Básica o bachillerato",
        "INVESTIGACION": "Investigación",
    }
    becas["nivel"] = becas["nivel_detallado"].map(mapa_nivel_becas).fillna("No informado")

    tildes_pais = {"Paises Bajos": "Países Bajos", "Canada": "Canadá", "Mexico": "México", "Belgica": "Bélgica",
                   "Hungria": "Hungría", "Peru": "Perú", "Japon": "Japón", "Panama": "Panamá"}
    becas["pais"] = becas["pais_estudios"].str.title().replace(tildes_pais)

    tildes_provincia = {"Manabi": "Manabí", "Bolivar": "Bolívar", "Los Rios": "Los Ríos", "Sucumbios": "Sucumbíos",
                        "Galapagos": "Galápagos", "Santo Domingo De Los Tsachilas": "Santo Domingo de los Tsáchilas"}
    becas["provincia"] = becas["provincia_residencia"].str.title().replace(tildes_provincia)
    becas["es_internacional"] = becas["destino"] == "INTERNACIONAL"
    return becas


@lru_cache(maxsize=1)
def cargar_datos() -> Datos:
    """Ejecuta una sola vez las etapas 1 a 3 y devuelve las tablas listas."""
    df = _transformar_catalogo(_limpiar_catalogo(_cargar_catalogo()))
    becas = _limpiar_becas()
    paises_catalogo = sorted(df.loc[df["clase_registro"] == "catalogo", "pais_o_alcance"].unique())
    becas["pais_en_catalogo"] = becas["pais"].isin(paises_catalogo)
    return Datos(df=df, becas=becas)


def _catalogo(datos: Datos) -> pd.DataFrame:
    return datos.df[datos.df["clase_registro"] == "catalogo"]


def _convocatorias(datos: Datos) -> pd.DataFrame:
    return datos.df[datos.df["clase_registro"] != "catalogo"]


def _redondear(valor, decimales=1):
    return None if valor is None or pd.isna(valor) else round(float(valor), decimales)


# ---------------------------------------------------------------------------
# Resumen y análisis (Etapa 4 y 5), en forma de datos para la página
# ---------------------------------------------------------------------------
def resumen() -> dict:
    datos = cargar_datos()
    cat = _catalogo(datos)
    n = len(cat)
    sin_matricula = (cat["tipo_costo"] == "Sin matrícula").sum()
    sin_barreras = int(cat["sin_barreras"].sum())
    becas_int = datos.becas[datos.becas["es_internacional"]]
    fondos_de = FONDOS_VISA_EUR_MES["Alemania"] * 12 * TASA_EUR_USD
    return {
        "fecha_referencia": FECHA_REFERENCIA.strftime("%Y-%m-%d"),
        "tasa_eur_usd": TASA_EUR_USD,
        "sbu_usd": SBU_ECUADOR_USD,
        "programas": int(n),
        "paises": sorted(cat["pais_o_alcance"].unique().tolist()),
        "pct_sin_matricula": _redondear(sin_matricula / n * 100),
        "sin_barreras": sin_barreras,
        "pct_sin_barreras": _redondear(sin_barreras / n * 100),
        "costo_visa_alemania_usd": _redondear(fondos_de, 0),
        "costo_visa_alemania_sbu": _redondear(fondos_de / SBU_ECUADOR_USD, 1),
        "becas_internacionales": int(len(becas_int)),
        "pct_becas_en_catalogo": _redondear(becas_int["pais_en_catalogo"].mean() * 100),
        "convocatorias_abiertas": int((_convocatorias(datos)["estado_calculado"] == "Abierta").sum()),
    }


def brujula(nivel: str | None = None, solo_tecnologia: bool = False,
            presupuesto_max_usd: float | None = None, max_resultados: int = 10) -> list[dict]:
    """Filtra el catálogo según el perfil y ordena por índice de accesibilidad (igual que el notebook)."""
    datos = cargar_datos()
    df = datos.df
    res = df[(df["clase_registro"] == "catalogo")
             & ~df["ficha_desactualizada"]
             & (df["barrera_idioma"] == "Sin barrera")]
    if nivel:
        res = res[res["nivel"] == nivel]
    if solo_tecnologia:
        res = res[res["es_tecnologia"]]
    if presupuesto_max_usd is not None:
        res = res[res["costo_minimo_primer_anio_usd"] <= presupuesto_max_usd]

    columnas = ["id", "nombre", "institucion", "ciudad", "pais_o_alcance", "nivel", "tipo_costo",
                "costo_minimo_primer_anio_usd", "indice_accesibilidad", "virtual_disponible", "enlace_oficial"]
    res = (res.sort_values(["indice_accesibilidad", "costo_minimo_primer_anio_usd"],
                           ascending=[False, True])[columnas].head(max_resultados))
    salida = []
    for fila in res.to_dict(orient="records"):
        salida.append({
            "id": fila["id"],
            "nombre": fila["nombre"],
            "institucion": fila["institucion"],
            "ciudad": fila["ciudad"],
            "pais": fila["pais_o_alcance"],
            "nivel": fila["nivel"],
            "tipo_costo": fila["tipo_costo"],
            "costo_minimo_primer_anio_usd": _redondear(fila["costo_minimo_primer_anio_usd"], 0),
            "indice_accesibilidad": _redondear(fila["indice_accesibilidad"], 1),
            "virtual_disponible": bool(fila["virtual_disponible"]),
            "enlace_oficial": fila["enlace_oficial"],
        })
    return salida


def convocatorias() -> list[dict]:
    datos = cargar_datos()
    conv = _convocatorias(datos).sort_values("fecha_cierre")
    salida = []
    for fila in conv.to_dict(orient="records"):
        cierre = fila["fecha_cierre"]
        salida.append({
            "nombre": fila["nombre"],
            "tipo": fila["tipo"],
            "pais": fila["pais_o_alcance"],
            "nivel": fila["nivel"],
            "fecha_cierre": None if pd.isna(cierre) else cierre.strftime("%Y-%m-%d"),
            "dias_para_cierre": None if pd.isna(fila["dias_para_cierre"]) else int(fila["dias_para_cierre"]),
            "estado": fila["estado_calculado"],
            "via_postulacion": fila["via_postulacion"],
            "enlace_oficial": fila["enlace_oficial"],
        })
    return salida


def analisis() -> dict:
    """Todos los datos que necesita la página para dibujar las gráficas del notebook."""
    datos = cargar_datos()
    df = datos.df
    cat = _catalogo(datos)
    daad = cat[cat["fuente_corta"] == "DAAD"]
    pagan = cat[cat["tipo_costo"] == "Con matrícula publicada"]
    becas = datos.becas
    becas_int = becas[becas["es_internacional"]]
    paises = ["Alemania", "Francia"]

    # G1 (P1): oferta por nivel y país
    orden_niveles = ["Maestría", "Pregrado", "Curso corto / otro", "Doctorado", "No informado"]
    tabla_g1 = pd.crosstab(cat["nivel"], cat["pais_o_alcance"]).reindex(orden_niveles).fillna(0).astype(int)
    g1 = [{"nivel": nivel, **{p: int(tabla_g1.loc[nivel, p]) if p in tabla_g1.columns else 0 for p in paises}}
          for nivel in orden_niveles]
    tecnologia_pct = _redondear(cat["es_tecnologia"].mean() * 100)

    # G2 (P2): tipo de costo por nivel en el DAAD (100 %)
    orden_costo = ["Sin matrícula", "Varía o bajo consulta", "Con matrícula publicada", "No informado"]
    niveles_g2 = ["Doctorado", "Maestría", "Pregrado", "Curso corto / otro"]
    tabla_g2 = (pd.crosstab(daad["nivel"], daad["tipo_costo"], normalize="index").mul(100)
                .reindex(index=niveles_g2, columns=orden_costo).fillna(0))
    n_nivel = daad["nivel"].value_counts()
    g2 = [{"nivel": nivel, "n": int(n_nivel.get(nivel, 0)),
           "valores": {c: _redondear(tabla_g2.loc[nivel, c], 1) for c in orden_costo}}
          for nivel in niveles_g2]

    # G3 (P2): matrícula de los programas que cobran
    matricula = pagan["matricula_semestral_eur"]
    q1, q3 = matricula.quantile([0.25, 0.75])
    limite = q3 + 1.5 * (q3 - q1)
    conteos, bordes = np.histogram(matricula, bins=20)
    g3 = {
        "n": int(matricula.count()),
        "mediana": _redondear(matricula.median(), 0),
        "media": _redondear(matricula.mean(), 0),
        "q1": _redondear(q1, 0),
        "q3": _redondear(q3, 0),
        "asimetria": _redondear(matricula.skew(), 2),
        "limite_atipicos": _redondear(limite, 0),
        "n_atipicos": int((matricula > limite).sum()),
        "histograma": [{"desde": _redondear(bordes[i], 0), "hasta": _redondear(bordes[i + 1], 0),
                        "n": int(conteos[i])} for i in range(len(conteos))],
        "por_nivel": [
            {"nivel": nivel, "n": int((pagan["nivel"] == nivel).sum()),
             "mediana": _redondear(pagan.loc[pagan["nivel"] == nivel, "matricula_semestral_eur"].median(), 0),
             "max": _redondear(pagan.loc[pagan["nivel"] == nivel, "matricula_semestral_eur"].max(), 0)}
            for nivel in ["Pregrado", "Maestría"]
        ],
    }

    # G4 (P3): costo mínimo del primer año por escenario
    fondos_de = FONDOS_VISA_EUR_MES["Alemania"] * 12 * TASA_EUR_USD
    fondos_fr = FONDOS_VISA_EUR_MES["Francia"] * 12 * TASA_EUR_USD
    mat_maestria = pagan.loc[pagan["nivel"] == "Maestría", "matricula_anual_eur"].median() * TASA_EUR_USD
    mat_pregrado = pagan.loc[pagan["nivel"] == "Pregrado", "matricula_anual_eur"].median() * TASA_EUR_USD
    escenarios = [
        ("Alemania · programa sin matrícula", fondos_de, 0.0),
        ("Alemania · maestría con matrícula (mediana)", fondos_de, mat_maestria),
        ("Alemania · pregrado con matrícula (mediana)", fondos_de, mat_pregrado),
        ("Francia · solo fondos para la visa*", fondos_fr, 0.0),
    ]
    g4 = [{"escenario": e, "fondos_usd": _redondear(f, 0), "matricula_usd": _redondear(m, 0),
           "total_usd": _redondear(f + m, 0), "total_sbu": _redondear((f + m) / SBU_ECUADOR_USD, 1)}
          for e, f, m in escenarios]

    # G5 (P4): barrera de idioma por país
    orden_idioma = ["Sin barrera", "Barrera parcial", "Barrera alta", "No informado"]
    tabla_g5 = (pd.crosstab(cat["pais_o_alcance"], cat["barrera_idioma"], normalize="index")
                .mul(100).reindex(columns=orden_idioma).fillna(0))
    n_pais = cat["pais_o_alcance"].value_counts()
    g5 = [{"pais": pais, "n": int(n_pais[pais]),
           "valores": {c: _redondear(tabla_g5.loc[pais, c], 1) for c in orden_idioma}}
          for pais in tabla_g5.index]
    pct_solo_ingles = _redondear((cat["barrera_idioma"] == "Sin barrera").mean() * 100)

    # G6 (P5): ciudades con más programas
    top10 = cat["ciudad"].value_counts().head(10)
    pais_de_ciudad = cat.groupby("ciudad")["pais_o_alcance"].agg(lambda s: s.mode().iloc[0])
    g6 = [{"ciudad": c, "n": int(v), "pais": pais_de_ciudad[c]} for c, v in top10.items()]
    g6_pct_top10 = _redondear(top10.sum() / len(cat) * 100)

    # G7 (P6): convocatorias
    g7 = [c for c in convocatorias() if c["estado"] != "Cerrada"]

    # G8: embudo de la Brújula (perfil: maestría en tecnología, sin matrícula, solo inglés)
    paso_1 = cat
    paso_2 = paso_1[paso_1["tipo_costo"] == "Sin matrícula"]
    paso_3 = paso_2[(paso_2["barrera_idioma"] == "Sin barrera") & ~paso_2["ficha_desactualizada"]]
    paso_4 = paso_3[paso_3["nivel"] == "Maestría"]
    paso_5 = paso_4[paso_4["es_tecnologia"]]
    etapas = ["Catálogo completo", "Sin matrícula", "Sin barrera de idioma", "Nivel maestría", "Área tecnológica"]
    g8 = [{"paso": p, "programas": int(len(d)), "pct": _redondear(len(d) / len(cat) * 100, 1)}
          for p, d in zip(etapas, [paso_1, paso_2, paso_3, paso_4, paso_5])]

    # G9 (P7): becas por año de firma y destino (desde 2007, como en el notebook)
    por_anio = pd.crosstab(becas["anio"], becas["destino"])
    serie = por_anio.loc[por_anio.index >= 2007]
    g9 = [{"anio": int(a), "nacional": int(serie.loc[a].get("NACIONAL", 0)),
           "internacional": int(serie.loc[a].get("INTERNACIONAL", 0))} for a in serie.index]
    pico = max(g9, key=lambda r: r["internacional"])

    # G10 (P8): países de estudio de los becarios internacionales
    conteo = becas_int["pais"].value_counts()
    puestos = [conteo.index.get_loc(p) + 1 for p in paises if p in conteo.index]
    n_mostrar = max(12, max(puestos))
    g10 = [{"pais": p, "n": int(v), "en_catalogo": p in paises}
           for p, v in conteo.head(n_mostrar).items()]
    pct_becas_catalogo = _redondear(becas_int["pais_en_catalogo"].mean() * 100)

    # G11 (P7): provincias: peso en población frente a peso en becas
    en_ecuador = becas["provincia"].notna() & (becas["provincia"] != "Exterior")
    pct_becas = becas.loc[en_ecuador, "provincia"].value_counts(normalize=True).mul(100)
    g11 = []
    for prov, pob in POBLACION_PCT_CENSO_2022.items():
        becas_pct = float(pct_becas.get(prov, 0))
        g11.append({"provincia": prov, "poblacion_pct": pob, "becas_pct": _redondear(becas_pct, 1),
                    "representacion": _redondear(becas_pct / pob, 2)})

    return {
        "resumen": resumen(),
        "g1_oferta_nivel_pais": g1,
        "tecnologia_pct": tecnologia_pct,
        "g2_costo_nivel_daad": g2,
        "g3_matricula": g3,
        "g4_costo_primer_anio": g4,
        "g5_idioma_pais": g5,
        "pct_solo_ingles": pct_solo_ingles,
        "g6_top_ciudades": g6,
        "g6_pct_top10": g6_pct_top10,
        "g7_convocatorias": g7,
        "g8_embudo": g8,
        "g9_becas_anio": {"serie": g9, "pico": pico},
        "g10_destinos": g10,
        "pct_becas_en_catalogo": pct_becas_catalogo,
        "g11_provincias": g11,
        "becas_totales": int(len(becas)),
        "becas_nacionales": int((becas["destino"] == "NACIONAL").sum()),
    }
