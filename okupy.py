import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO
import numpy as np
import re, time
import requests
import xml.etree.ElementTree as ET
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.units import cm

st.set_page_config(page_title="OKUPRO v9.0", layout="wide", page_icon="🏠")

# ─── CSS personalizado ───────────────────────────────────────────────────────
st.markdown("""
<style>
.semaforo-verde  { background:#d4edda; color:#155724; padding:4px 10px; border-radius:6px; font-weight:600; font-size:13px; }
.semaforo-naranja{ background:#fff3cd; color:#856404; padding:4px 10px; border-radius:6px; font-weight:600; font-size:13px; }
.semaforo-rojo   { background:#f8d7da; color:#721c24; padding:4px 10px; border-radius:6px; font-weight:600; font-size:13px; }
.semaforo-gris   { background:#e2e3e5; color:#383d41; padding:4px 10px; border-radius:6px; font-weight:600; font-size:13px; }
.metric-card { background:#f8f9fa; border-radius:10px; padding:16px; text-align:center; border:1px solid #dee2e6; }
.metric-label { font-size:13px; color:#6c757d; margin-bottom:4px; }
.metric-value { font-size:26px; font-weight:700; color:#212529; }
.badge-npl { background:#1a1a2e; color:#e0e0ff; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:600; }
.badge-okup { background:#1565c0; color:#fff; padding:4px 12px; border-radius:20px; font-size:12px; font-weight:600; }
</style>
""", unsafe_allow_html=True)

# ─── 1. PRECIOS DE MERCADO BASE ───────────────────────────────────────────────
PRECIOS_BASE = {
    "Barcelona": {"venta": 5000, "alquiler": 18.0},
    "Hospitalet de Llobregat": {"venta": 2800, "alquiler": 17.0},
    "Badalona": {"venta": 2400, "alquiler": 15.0},
    "Sabadell": {"venta": 2200, "alquiler": 12.0},
    "Mollet del Vallès": {"venta": 2100, "alquiler": 11.5},
    "Terrassa": {"venta": 2100, "alquiler": 11.5},
    "Mataró": {"venta": 2400, "alquiler": 13.0},
    "Santa Coloma de Gramenet": {"venta": 2300, "alquiler": 13.5},
    "Rubí": {"venta": 2300, "alquiler": 12.0},
    "Cornellà de Llobregat": {"venta": 2600, "alquiler": 14.0},
    "Sant Boi de Llobregat": {"venta": 2400, "alquiler": 13.0},
    "Castelldefels": {"venta": 3000, "alquiler": 16.0},
    "Granollers": {"venta": 2400, "alquiler": 12.0},
    "Berga": {"venta": 1300, "alquiler": 8.0},
    "Pineda de Mar": {"venta": 2000, "alquiler": 11.0},
    "Manresa": {"venta": 1400, "alquiler": 9.0},
    "Ripollet": {"venta": 2100, "alquiler": 12.0},
    "Olesa de Bonesvalls": {"venta": 1800, "alquiler": 10.0},
    "Olèrdola": {"venta": 1700, "alquiler": 9.5},
    "Manlleu": {"venta": 1200, "alquiler": 8.0},
    # NPL — provincias principales
    "Madrid": {"venta": 4500, "alquiler": 17.0},
    "Valencia": {"venta": 2800, "alquiler": 13.0},
    "Sevilla": {"venta": 2000, "alquiler": 11.0},
    "Málaga": {"venta": 3500, "alquiler": 15.0},
    "Zaragoza": {"venta": 1800, "alquiler": 10.5},
    "Alicante": {"venta": 2200, "alquiler": 12.0},
    "Murcia": {"venta": 1500, "alquiler": 9.0},
    "Bilbao": {"venta": 3200, "alquiler": 14.0},
    "Palma": {"venta": 3800, "alquiler": 16.0},
    "Las Palmas de Gran Canaria": {"venta": 2500, "alquiler": 13.0},
    "Córdoba": {"venta": 1600, "alquiler": 9.0},
    "Valladolid": {"venta": 1700, "alquiler": 9.5},
    "Vigo": {"venta": 1900, "alquiler": 10.0},
    "Granada": {"venta": 2000, "alquiler": 10.5},
    "Santander": {"venta": 2200, "alquiler": 11.0},
}


# ─── 1b. BARCELONA: €/m² POR CÓDIGO POSTAL (RealAdvisor, pisos, jul-oct 2026) ──
# Solo CP verificados. Un CP que no esté aquí usa el valor de ciudad y se marca "⚠️ CP sin dato".
PRECIOS_CP = {
    "08001": 4107, "08004": 4266, "08016": 3627, "08018": 5058, "08020": 3499,
    "08023": 4399, "08027": 3848, "08031": 3574, "08033": 2092, "08040": 3301,
    "08042": 2732,
    # Badalona (pisos, RealAdvisor ago-2026)
    "08914": 1860, "08918": 1881, "08917": 2357,
    "08911": 3301, "08912": 3228, "08913": 2114, "08916": 2598,
    # Santa Coloma de Gramenet
    "08922": 2117, "08924": 2332,
    # L'Hospitalet de Llobregat
    "08906": 2574,
    # Sabadell
    "08201": 3081, "08206": 2252, "08208": 2154,
    # Terrassa
    "08221": 2682, "08222": 2318,
}

# Ciudades con barrios muy desiguales: si no hay CP en la tabla, se aplica este factor
# conservador sobre la media del municipio (ajustable). Criterio: p. ej. Badalona 08914 = 0,81 de
# la media; Nou Barris = 0,42. Es un juicio prudente, no un dato: mejor rellenar PRECIOS_CP.
FACTOR_SIN_CP = {
    "BARCELONA": 0.85, "BADALONA": 0.85, "SANTA COLOMA DE GRAMENET": 0.85,
    "HOSPITALET DE LLOBREGAT": 0.85, "SABADELL": 0.90, "TERRASSA": 0.90,
    "MATARÓ": 0.90, "SEVILLA": 0.90, "MURCIA": 0.90,
}


# ─── 1c. CATASTRO: dirección, CP y uso a partir de la referencia catastral ────
CATASTRO_URL = ("https://ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/"
                "OVCCallejero.asmx/Consulta_DNPRC")

@st.cache_data(ttl=60*60*24*30, show_spinner=False)
def _catastro_raw(rc):
    """Consulta pública y gratuita de la Sede del Catastro. Lanza excepción si falla (no se cachea)."""
    r = requests.get(CATASTRO_URL, params={"Provincia": "", "Municipio": "", "RC": rc}, timeout=10)
    r.raise_for_status()
    time.sleep(0.3)  # cortesía con el servicio
    return r.text

def consultar_catastro(ref):
    """Devuelve {'cp','direccion','uso','superficie','anio','varios'} o {} si no hay dato."""
    ref = re.sub(r"\s+", "", str(ref or "")).upper()
    if len(ref) < 14 or ref in ("NAN", "NONE"):
        return {}
    try:
        txt = _catastro_raw(ref)
        root = ET.fromstring(re.sub(r' xmlns="[^"]+"', "", txt, count=1))
    except Exception:
        return {}
    def first(tag):
        el = next(root.iter(tag), None)
        return el.text.strip() if el is not None and el.text else ""
    if next(root.iter("err"), None) is not None and not first("dp"):
        return {}
    cp = first("dp")
    dire = " ".join(x for x in (first("tv") or first("cv"), first("nv"), first("pnp")) if x)
    usos = [e.text.strip() for e in root.iter("luso") if e.text]
    sup = first("sfc")
    n_unidades = len(list(root.iter("rcdnp")))
    return {"cp": cp, "direccion": dire, "uso": usos[0] if usos else "",
            "superficie": float(sup) if sup.replace(".", "", 1).isdigit() else None,
            "anio": first("ant"), "varios": n_unidades > 1}

# ─── 2. MAPA CP → BARRIO ──────────────────────────────────────────────────────
CP_BARRIOS = {
    "08001": "EL RAVAL", "08002": "GÒTIC", "08003": "LA BARCELONETA",
    "08004": "SANTS-MONTJUÏC", "08005": "SANT MARTÍ", "08006": "GRÀCIA",
    "08007": "L'AMPLE", "08008": "LES CORTS", "08009": "LA DRETA DE L'EIXAMPLE",
    "08010": "LA SAGRERA", "08011": "SANT ANTONI", "08012": "VALLVIDRERA",
    "08013": "CLOT", "08014": "HOSTAFRANCS", "08015": "LA BORDETA",
    "08016": "NOU BARRIS", "08017": "SARRIÀ", "08018": "EL POBLENOU",
    "08019": "EL BESÒS", "08020": "SANT ANDREU", "08021": "LES CORTS",
    "08022": "LA TEIXONERA", "08023": "VALLVIDRERA", "08024": "EL CARMEL",
    "08025": "LA SAGRADA FAMÍLIA", "08026": "EL GUINARDÓ", "08027": "SANT ANDREU",
    "08028": "SANTS", "08029": "LES CORTS", "08030": "SANT ANDREU",
    "08031": "SANT ANDREU", "08032": "NOU BARRIS", "08033": "NOU BARRIS",
    "08034": "LES CORTS", "08035": "HORTA", "08036": "L'AMPLE",
    "08037": "LA DRETA DE L'EIXAMPLE", "08038": "SANTS", "08039": "SANTS",
    "08040": "SANT MARTÍ", "08041": "SANT MARTÍ", "08042": "SANT MARTÍ",
    "08901": "CENTRE", "08902": "SANFELIU", "08903": "COLLBLANC",
    "08904": "LA TORRASSA", "08905": "LA FLORIDA", "08906": "PUBILLA CASAS",
    "08907": "BELLVITGE", "08908": "GRAN VIA",
    "08911": "CENTRE", "08912": "LA SALUT", "08913": "LLEFIÀ",
    "08914": "SANT ROC", "08915": "SANT CRIST", "08916": "MORA",
    "08917": "SANT ADRIÀ", "08918": "LA SALUT - ALFONSO XII",
    "08921": "CENTRE", "08922": "EL RAVAL", "08923": "SANTA ROSA", "08924": "SANT JORDI",
    "08191": "CENTRE", "08192": "CAN BOSCH",
    "08221": "CENTRE", "08222": "CAN BOSCH", "08223": "LA PAU",
    "08224": "CA N'ANGEL", "08225": "MONTPELLIER", "08226": "SANT PERE",
    "08201": "CENTRE", "08202": "CREU DE BARBERÀ", "08203": "CAN RULL",
    "08204": "GRÀCIA", "08205": "EL VAPOR", "08206": "LA SALUT",
    "08207": "SOL I PADRIS", "08208": "CAN FEU",
}

BARRIOS_RIESGO_ALTO = [
    "FLORIDA", "LA SALUT", "ALFONSO XII", "CIUTAT VELLA", "RAVAL",
    "EL BESÒS", "LA MINA", "SANT ROC", "LLEFIÀ", "COLLBLANC",
    "PUBILLA CASAS", "LA TORRASSA", "CAN RULL", "CAN BOSCH", "NOU BARRIS",
    "BELLVITGE", "SANFELIU",
]

COSTE_DESAHUCIO = {
    "BAJA":    {"coste": 3000,  "meses": 8},
    "MEDIA":   {"coste": 6000,  "meses": 14},
    "ALTA":    {"coste": 10000, "meses": 22},
    "REVISAR": {"coste": 6000,  "meses": 14},
}

# ─── 3. FASES JUDICIALES NPL ──────────────────────────────────────────────────
SCORE_FASE = {
    "subasta_convocatoria":          100,
    "subasta_notificacion_edicto":    90,
    "subasta_pago_tasa":              80,
    "vista_celebrada":                70,
    "vista":                          60,
    "requerimiento_pago":             40,
    "admision_demanda":               30,
    "presentacion_demanda":           20,
    "preparacion_doc":                10,
    "obtencion_tasa":                  5,
}

EMOJI_FASE = {
    "subasta_convocatoria":          "🔥 Subasta convocada",
    "subasta_notificacion_edicto":   "🔔 Notificación edicto",
    "subasta_pago_tasa":             "💶 Pago tasa subasta",
    "vista_celebrada":               "⚖️ Vista celebrada",
    "vista":                         "⚖️ Vista judicial",
    "requerimiento_pago":            "📋 Requerimiento pago",
    "admision_demanda":              "📄 Admisión demanda",
    "presentacion_demanda":          "📝 Presentación demanda",
    "preparacion_doc":               "🗂️ Preparación doc.",
    "obtencion_tasa":                "📌 Obtención tasa",
}

# ─── 4. HELPERS ───────────────────────────────────────────────────────────────
def encontrar_columna(df, posibles):
    for col in df.columns:
        for nombre in posibles:
            if nombre.lower() in col.lower().strip():
                return col
    return None


def encontrar_columna_cp(df):
    """Busca la columna de código postal con nombres variados: CP, C.P., C.P, Cód. Postal,
    Codigo Postal, Zip, Zip Code, Postcode, Postal Code... Evita falsos positivos ('cp' dentro de otra palabra)."""
    import unicodedata
    def norm(t):
        t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
        return re.sub(r"[^a-z0-9 ]", " ", t.replace(".", ""))   # 'C.P.' -> 'cp'
    exactos = {"cp", "c p", "cod postal", "codigo postal", "cod post", "postal", "zip", "zipcode",
               "zip code", "postcode", "post code", "postal code", "codigopostal", "codpostal"}
    cand = []
    for col in df.columns:
        n = re.sub(r"\s+", " ", norm(col)).strip()
        if n in exactos or n.replace(" ", "") in {e.replace(" ", "") for e in exactos}:
            cand.append(col)
        elif re.search(r"\b(cp|postal|zip|postcode)\b", n):
            cand.append(col)
    # preferir la que tenga valores tipo CP (4-5 cifras)
    for col in cand:
        v = df[col].dropna().astype(str).str.replace(r"\.0$", "", regex=True).str.strip()
        if len(v) and v.str.fullmatch(r"\d{4,5}").mean() > 0.5:
            return col
    return cand[0] if cand else None

def calcular_descuento(precio):
    if precio < 70000:    return 0.25
    elif precio < 150000: return 0.225
    elif precio < 200000: return 0.20
    else:                 return 0.19

def calcular_precio_ofertado(precio):
    return precio * (1 - calcular_descuento(precio))

def obtener_tipo_inmueble(superficie):
    return "PISO" if superficie < 150 else "CASA"

def obtener_precios_mercado(poblacion, tipo, superficie, precios_usuario=None, cp=None):
    fuente = precios_usuario if precios_usuario else PRECIOS_BASE
    base = fuente.get(poblacion, None)
    if base is None:
        # Buscar por nombre parcial
        pob_up = poblacion.upper()
        for k, v in fuente.items():
            if k.upper() in pob_up or pob_up in k.upper():
                base = v
                break
    if base is None:
        return None  # Sin datos de mercado — se usará tasación si existe
    _p = poblacion.strip().upper()
    cpv = PRECIOS_CP.get(str(cp or "").strip())
    if cpv and not precios_usuario:
        r = cpv / base["venta"]
        base = {"venta": cpv, "alquiler": round(base["alquiler"] * r, 2), "_cp": True}
    elif _p in FACTOR_SIN_CP and not precios_usuario:
        f = FACTOR_SIN_CP[_p]
        base = {"venta": base["venta"] * f, "alquiler": round(base["alquiler"] * f, 2), "_cp": False, "_f": f}
    if tipo == "PISO":
        return {"venta": base["venta"], "alquiler": base["alquiler"], "_cp": base.get("_cp", False), "_f": base.get("_f")}
    else:
        fv = 0.5 if superficie > 500 else 0.6 if superficie > 300 else 0.7
        fa = 0.6 if superficie > 500 else 0.7 if superficie > 300 else 0.8
        return {"venta": base["venta"] * fv, "alquiler": base["alquiler"] * fa}

def extraer_barrio(direccion, codigo_postal):
    cp = str(codigo_postal).strip()
    if cp in CP_BARRIOS:
        return CP_BARRIOS[cp], "CÓDIGO POSTAL"
    if isinstance(direccion, str):
        du = direccion.upper()
        for b in BARRIOS_RIESGO_ALTO:
            if b in du:
                return b, "DIRECCIÓN"
    return "default", "DEFAULT"

@st.cache_data
def cargar_vulnerabilidad(ruta="1_0_BD_Municipios_1991_2001_2006_2011.xlsx"):
    try:
        df = pd.read_excel(ruta, sheet_name="BD")
        df.columns = df.columns.str.strip()
        vuln = {}
        for _, row in df.iterrows():
            mun = str(row.get("MUNICIPIO", "")).upper().strip()
            if not mun or mun == "NAN":
                continue
            v = row.get("PORPOB_BBVV_11", 0)
            vuln[mun] = float(v) if not pd.isna(v) else 0.0
        return vuln
    except:
        return {}

def obtener_riesgo(municipio, direccion, codigo_postal, vuln_dict):
    mun_up = municipio.upper().strip()
    barrio, origen_barrio = extraer_barrio(direccion, codigo_postal)
    porc = vuln_dict.get(mun_up, None)

    if porc is None:
        return "REVISAR", -0.25, "⚠️ Sin datos oficiales — revisar manualmente", 10.0, "DEFAULT", barrio, origen_barrio

    if barrio.upper() in BARRIOS_RIESGO_ALTO:
        return "ALTA", -0.5, f"🔴 Barrio vulnerable detectado: {barrio}", porc, "MITMA", barrio, origen_barrio
    elif porc > 20:
        return "ALTA", -0.5, f"🔴 {porc:.1f}% población vulnerable — Solo para expertos", porc, "MITMA", barrio, origen_barrio
    elif porc > 10:
        return "MEDIA", -0.25, f"🟡 {porc:.1f}% población vulnerable — Evaluar con precaución", porc, "MITMA", barrio, origen_barrio
    else:
        return "BAJA", 0, f"🟢 Zona consolidada ({porc:.1f}% vulnerable)", porc, "MITMA", barrio, origen_barrio

def semaforo_html(nivel):
    colores = {
        "BAJA":    ("semaforo-verde",   "🟢 BAJA"),
        "MEDIA":   ("semaforo-naranja", "🟡 MEDIA"),
        "ALTA":    ("semaforo-rojo",    "🔴 ALTA"),
        "REVISAR": ("semaforo-gris",    "⚪ REVISAR"),
    }
    cls, texto = colores.get(nivel, ("semaforo-gris", nivel))
    return f'<span class="{cls}">{texto}</span>'

def link_catastro(ref):
    """Genera URL al Catastro para una referencia catastral dada."""
    if not ref or str(ref).strip() in ("", "nan", "None"):
        return ""
    ref_clean = str(ref).strip().replace(" ", "")
    if len(ref_clean) >= 14:
        rc1 = ref_clean[:7]
        rc2 = ref_clean[7:14]
        return f"https://www1.sedecatastro.gob.es/CYCBienInmueble/OVCListaBienes.aspx?rc1={rc1}&rc2={rc2}"
    return ""

# ─── 5. DETECCIÓN MODO NPL ────────────────────────────────────────────────────
def detectar_modo_npl(df):
    """
    Detecta si el Excel es un portfolio NPL.
    Busca columnas características de NPL: deuda, tasación oficial, fase judicial.
    """
    cols_npl = [
        "cutoff_opb", "legalphase", "internal_appraisal", "hv_ownership",
        "auction_base", "dossier", "portfolio", "claim", "legalphase"
    ]
    matches = sum(1 for c in cols_npl if encontrar_columna(df, [c]) is not None)
    return matches >= 2

# ─── 6. SCORING ───────────────────────────────────────────────────────────────
def calcular_score(roi_flip, rent_alquiler, precio_oferta, precio_mercado, nivel_riesgo,
                   w_roi, w_alq, w_mercado, w_riesgo):
    """Score OKUPRO estándar 0-100 para carteras de pisos okupados."""
    score_roi     = min(100, max(0, roi_flip / 0.5 * 100))
    score_alq     = min(100, max(0, rent_alquiler / 0.15 * 100))
    score_mercado = min(100, max(0, (1 - precio_oferta / max(precio_mercado, 1)) * 200))
    riesgo_pts    = {"BAJA": 100, "MEDIA": 50, "ALTA": 0, "REVISAR": 40}.get(nivel_riesgo, 40)
    total = (score_roi * w_roi + score_alq * w_alq +
             score_mercado * w_mercado + riesgo_pts * w_riesgo)
    return round(min(100, max(0, total)), 1)

def calcular_score_npl(deuda, tasacion, reclamacion, base_subasta, fase):
    """
    Score NPL especializado 0-100.
    Fórmula: descuento_tasacion*0.40 + score_ltv*0.35 + score_fase*0.25
    """
    if tasacion <= 0:
        return 0

    # Componente 1: descuento sobre tasación (usando precio de entrada = base subasta o deuda)
    precio_entrada = base_subasta if base_subasta > 0 else deuda
    descuento_pct  = max(0, (tasacion - precio_entrada) / tasacion * 100)
    score_descuento = min(100, descuento_pct / 60 * 100)  # 60% descuento = 100 pts

    # Componente 2: LTV (deuda / tasación)
    ltv = deuda / tasacion if tasacion > 0 else 1
    if ltv <= 0.5:
        score_ltv = 100
    elif ltv <= 0.7:
        score_ltv = 75
    elif ltv <= 0.9:
        score_ltv = 40
    elif ltv <= 1.1:
        score_ltv = 15
    else:
        score_ltv = 0

    # Componente 3: fase judicial
    score_fase = SCORE_FASE.get(str(fase).lower().strip(), 20)

    score_total = (score_descuento * 0.40 + score_ltv * 0.35 + score_fase * 0.25)
    return round(min(100, max(0, score_total)), 1)

# ─── 7. CASHFLOW ──────────────────────────────────────────────────────────────
def calcular_cashflow(precio_oferta, alquiler_mensual, vacancia_pct,
                      ibi_anual, comunidad_mensual, seguro_anual,
                      reforma_total, coste_desahucio, nivel_riesgo):
    ingresos_anuales = alquiler_mensual * 12 * (1 - vacancia_pct / 100)
    gastos_anuales = ibi_anual + comunidad_mensual * 12 + seguro_anual
    coste_des = COSTE_DESAHUCIO.get(nivel_riesgo, COSTE_DESAHUCIO["MEDIA"])["coste"] if coste_desahucio else 0
    inversion_total = precio_oferta + reforma_total + coste_des
    cashflow_neto_anual = ingresos_anuales - gastos_anuales
    rentabilidad_neta = (cashflow_neto_anual / inversion_total * 100) if inversion_total > 0 else 0
    payback = (inversion_total / cashflow_neto_anual) if cashflow_neto_anual > 0 else 999
    return {
        "ingresos_anuales": round(ingresos_anuales, 0),
        "gastos_anuales": round(gastos_anuales, 0),
        "cashflow_neto_anual": round(cashflow_neto_anual, 0),
        "cashflow_mensual": round(cashflow_neto_anual / 12, 0),
        "rentabilidad_neta": round(rentabilidad_neta, 2),
        "payback_anios": round(payback, 1),
        "inversion_total": round(inversion_total, 0),
        "coste_desahucio": coste_des,
    }

# ─── 8. PROCESADO EXCEL ESTÁNDAR (Pisos Okupados) ────────────────────────────
def validar_datos(df):
    alertas = []
    if df.duplicated().sum() > 0:
        alertas.append(f"⚠️ **{df.duplicated().sum()} filas duplicadas exactas** detectadas")

    col_precio = encontrar_columna(df, ["pvp", "precio", "importe", "valor", "euros"])
    col_sup    = encontrar_columna(df, ["superficie", "metros", "m2", "construidos"])

    if col_precio:
        precios = pd.to_numeric(df[col_precio], errors="coerce").dropna()
        if len(precios) > 5:
            mean, std = precios.mean(), precios.std()
            outliers = ((precios - mean).abs() > 3 * std).sum()
            if outliers > 0:
                alertas.append(f"⚠️ **{outliers} inmuebles con precio fuera de rango** (>3σ)")
        ceros = (pd.to_numeric(df[col_precio], errors="coerce") <= 0).sum()
        if ceros > 0:
            alertas.append(f"⚠️ **{ceros} filas con precio 0 o negativo** — serán ignoradas")

    if col_sup:
        ceros_sup = (pd.to_numeric(df[col_sup], errors="coerce") <= 0).sum()
        if ceros_sup > 0:
            alertas.append(f"⚠️ **{ceros_sup} filas con superficie 0** — serán ignoradas")

    col_mun = encontrar_columna(df, ["municipio", "poblacion", "población", "ciudad", "localidad"])
    if col_mun:
        nulos = df[col_mun].isna().sum() + (df[col_mun].astype(str) == "nan").sum()
        if nulos > 0:
            alertas.append(f"⚠️ **{nulos} filas sin municipio** — serán ignoradas")

    return alertas

def procesar_excel(df, tipo_filtro, precios_usuario, vuln_dict,
                   vacancia_pct, reforma_m2, incluir_desahucio,
                   ibi_anual, comunidad_mensual, seguro_anual,
                   w_roi, w_alq, w_mercado, w_riesgo):

    col_id  = encontrar_columna(df, ["id", "prinex", "expediente", "inmueble"])
    col_mun = encontrar_columna(df, ["municipio", "poblacion", "población", "ciudad", "localidad"])
    col_dir = encontrar_columna(df, ["direccion", "dirección", "domicilio", "calle", "address"])
    col_cp  = encontrar_columna_cp(df)
    col_sup = encontrar_columna(df, ["superficie", "metros", "m2", "construidos"])
    col_pre = encontrar_columna(df, ["pvp", "precio", "importe", "valor", "euros"])
    col_ref = encontrar_columna(df, ["catastral", "ref. catastral", "referencia catastral"])
    col_fase_sae = encontrar_columna(df, ["fase sae", "fase_sae", "OCUPADO - FASE SAE", "fase ocupado"])

    if not col_mun:
        st.error(f"❌ No se encontró columna de municipio. Columnas: {', '.join(df.columns[:20])}")
        return pd.DataFrame()
    if not col_pre:
        st.error("❌ No se encontró columna de precio.")
        return pd.DataFrame()

    resultados = []
    for _, row in df.iterrows():
        try:
            municipio   = str(row.get(col_mun, "")).strip()
            precio_orig = float(row.get(col_pre, 0)) if pd.notna(row.get(col_pre)) else 0
            superficie  = float(row.get(col_sup, 0)) if col_sup and pd.notna(row.get(col_sup)) else 0
            direccion   = str(row.get(col_dir, "")) if col_dir else ""
            cp          = str(row.get(col_cp, "")).strip() if col_cp else ""
            if cp.endswith(".0"): cp = cp[:-2]          # Excel guarda 8800.0
            if cp.isdigit() and len(cp) < 5: cp = cp.zfill(5)   # Excel pierde el 0 inicial: 8800 -> 08800
            id_inmueble = str(row.get(col_id, "")) if col_id else ""
            ref_cat     = str(row.get(col_ref, "")) if col_ref else ""
            fase_sae    = str(row.get(col_fase_sae, "")) if col_fase_sae else ""

            aviso_cat = ""
            if USAR_CATASTRO and ref_cat and ref_cat != "nan":
                cat = consultar_catastro(ref_cat)
                if cat:
                    if not cp or cp == "nan":
                        cp = cat["cp"]
                    if (not direccion or direccion == "nan") and cat["direccion"]:
                        direccion = cat["direccion"]
                    uso = cat["uso"].upper()
                    if uso and "RESIDENCIAL" not in uso and "VIVIENDA" not in uso:
                        aviso_cat = f"⚠️ Catastro: uso {cat['uso']} (no vivienda)"
                    elif cat["varios"]:
                        aviso_cat = "ℹ️ Referencia de finca con varias unidades: confirmar piso"
                    if cat["superficie"] and superficie > 0 and abs(cat["superficie"] - superficie) / superficie > 0.25:
                        aviso_cat += f" ⚠️ Superficie Catastro {cat['superficie']:.0f} m² vs {superficie:.0f} m²"
                else:
                    aviso_cat = "ℹ️ Catastro sin respuesta"

            if superficie <= 0 or precio_orig <= 0 or not municipio or municipio == "nan":
                continue

            tipo = obtener_tipo_inmueble(superficie)
            if tipo_filtro == "Solo pisos" and tipo != "PISO": continue
            if tipo_filtro == "Solo casas" and tipo != "CASA": continue

            precio_oferta  = calcular_precio_ofertado(precio_orig)
            descuento_pct  = round(calcular_descuento(precio_orig) * 100, 1)

            mercado = obtener_precios_mercado(municipio, tipo, superficie, precios_usuario, cp)
            if mercado is None:
                # Sin datos de municipio — usar precio original como referencia
                mercado = {"venta": precio_orig / superficie if superficie > 0 else 2000,
                           "alquiler": 10.0}
                origen_precio = "⚠️ Estimado"
            else:
                origen_precio = "✅ Base datos (CP)" if mercado.get("_cp") else "✅ Base datos"
                if mercado.get("_f"):
                    origen_precio = f"⚠️ Sin CP: media municipal ×{mercado['_f']} (zonas desiguales)"

            precio_mercado_total   = superficie * mercado["venta"]
            alquiler_mensual_bruto = superficie * mercado["alquiler"]
            roi_flip  = (precio_mercado_total - precio_oferta) / precio_oferta if precio_oferta > 0 else 0
            rent_bruta = (alquiler_mensual_bruto * 12) / precio_oferta if precio_oferta > 0 else 0

            # Ajustar riesgo desahucio según FASE SAE si existe
            nivel_riesgo_sae = None
            if fase_sae and fase_sae != "nan":
                fase_up = fase_sae.upper()
                if any(x in fase_up for x in ["ALTA", "LANZAMIENTO", "RESISTENCIA"]):
                    nivel_riesgo_sae = "ALTA"
                elif any(x in fase_up for x in ["MEDIA", "ACUERDO"]):
                    nivel_riesgo_sae = "MEDIA"
                elif any(x in fase_up for x in ["BAJA", "VOLUNTARIO"]):
                    nivel_riesgo_sae = "BAJA"

            nivel_riesgo, penaliz, recomendacion, porc_vuln, origen_riesgo, barrio, origen_barrio = obtener_riesgo(
                municipio, direccion, cp, vuln_dict
            )
            if nivel_riesgo_sae:
                nivel_riesgo = nivel_riesgo_sae
                recomendacion = f"[Fase SAE: {fase_sae}] " + recomendacion

            reforma_total = superficie * reforma_m2
            cf = calcular_cashflow(
                precio_oferta, alquiler_mensual_bruto, vacancia_pct,
                ibi_anual, comunidad_mensual, seguro_anual,
                reforma_total, incluir_desahucio, nivel_riesgo
            )

            score = calcular_score(
                roi_flip, rent_bruta, precio_oferta, precio_mercado_total,
                nivel_riesgo, w_roi, w_alq, w_mercado, w_riesgo
            )

            meses_desahucio = COSTE_DESAHUCIO.get(nivel_riesgo, {}).get("meses", 14) if incluir_desahucio else 0
            dir_corta = (direccion[:45] + "...") if len(str(direccion)) > 45 else direccion
            url_catastro = link_catastro(ref_cat)

            resultados.append({
                "Score OKUPRO": score,
                "ID": id_inmueble,
                "Ref. Catastral": ref_cat,
                "🔗 Catastro": url_catastro,
                "Municipio": municipio,
                "Dirección": dir_corta,
                "Barrio": barrio,
                "Tipo": tipo,
                "Superficie (m²)": superficie,
                "Precio original (€)": precio_orig,
                "Descuento %": descuento_pct,
                "Precio oferta (€)": round(precio_oferta, 0),
                "Precio mercado (€)": round(precio_mercado_total, 0),
                "Origen precio": origen_precio,
                "Aviso Catastro": aviso_cat,
                "CP": cp,
                "ROI Flip (%)": round(roi_flip * 100, 1),
                "Rent. bruta (%)": round(rent_bruta * 100, 1),
                "Cashflow mensual (€)": cf["cashflow_mensual"],
                "Rent. neta (%)": cf["rentabilidad_neta"],
                "Payback (años)": cf["payback_anios"],
                "Inversión total (€)": cf["inversion_total"],
                "Riesgo zona": nivel_riesgo,
                "% Vulnerable": round(porc_vuln, 1),
                "Recomendación": recomendacion,
                "Meses desahucio est.": meses_desahucio,
                "_alquiler_bruto_mensual": round(alquiler_mensual_bruto, 0),
                "_gastos_anuales": cf["gastos_anuales"],
                "_ingresos_anuales": cf["ingresos_anuales"],
                "_coste_desahucio": cf["coste_desahucio"],
                "_reforma_total": round(reforma_total, 0),
            })
        except:
            continue

    df_res = pd.DataFrame(resultados)
    if len(df_res) > 0:
        df_res = df_res.sort_values("Score OKUPRO", ascending=False).reset_index(drop=True)
    return df_res

# ─── 9. PROCESADO NPL ─────────────────────────────────────────────────────────
def procesar_npl(df, fondos_sel, fases_sel, min_score, max_ltv, tipo_filtro_npl):
    """
    Procesado específico para carteras NPL / Banco Malo.
    Detecta columnas automáticamente y aplica score NPL especializado.
    """
    # Mapeo de columnas NPL
    col_id      = encontrar_columna(df, ["dossier_id", "dossier", "id"])
    col_ref_cod = encontrar_columna(df, ["reference_code", "cod_fondo", "codigo fondo"])
    col_fondo   = encontrar_columna(df, ["portfolio", "cartera", "fondo", "cartera detalle"])
    col_mun     = encontrar_columna(df, ["municipality", "municipio", "ciudad", "localidad", "city"])
    col_prov    = encontrar_columna(df, ["provinc", "province", "provincia"])
    col_dir     = encontrar_columna(df, ["address", "direccion", "domicilio", "calle"])
    col_tipo    = encontrar_columna(df, ["asset_type", "tipo_inmueble", "tipo inmueble", "tipo"])
    col_sup     = encontrar_columna(df, ["surface", "superficie", "metros", "m2", "construidos"])
    col_deuda   = encontrar_columna(df, ["cutoff_opb", "deuda", "opb", "saldo"])
    col_tasacion= encontrar_columna(df, ["internal_appraisal_value", "hv_ownership", "tasacion", "valor tasacion", "appraisal"])
    col_reclam  = encontrar_columna(df, ["claim", "reclamacion", "importe reclamado"])
    col_subasta = encontrar_columna(df, ["auction_base", "base subasta", "valor subasta"])
    col_fase    = encontrar_columna(df, ["legalphase", "fase judicial", "fase", "legal phase"])
    col_fecha   = encontrar_columna(df, ["auction_date", "fecha subasta"])
    col_ref_cat = encontrar_columna(df, ["ref. catastral", "catastral", "referencia catastral"])
    col_estado  = encontrar_columna(df, ["estado gestion", "estado", "status"])

    missing = []
    if not col_deuda:    missing.append("deuda (cutoff_opb)")
    if not col_tasacion: missing.append("tasación (internal_appraisal_value)")
    if missing:
        st.error(f"❌ Columnas NPL no encontradas: {', '.join(missing)}")
        return pd.DataFrame()

    # Eliminar duplicados por dossier_id
    if col_id:
        antes = len(df)
        df = df.drop_duplicates(subset=[col_id])
        if len(df) < antes:
            st.info(f"ℹ️ {antes - len(df)} duplicados eliminados por ID de dossier")

    resultados = []
    n_sin_tasacion = 0

    for _, row in df.iterrows():
        try:
            id_val     = str(row.get(col_id, "")) if col_id else ""
            ref_cod    = str(row.get(col_ref_cod, "")) if col_ref_cod else ""
            fondo      = str(row.get(col_fondo, "")) if col_fondo else ""
            municipio  = str(row.get(col_mun, "")).strip() if col_mun else ""
            provincia  = str(row.get(col_prov, "")).strip() if col_prov else ""
            direccion  = str(row.get(col_dir, "")) if col_dir else ""
            tipo_act   = str(row.get(col_tipo, "")).strip() if col_tipo else "Desconocido"
            superficie = float(row.get(col_sup, 0)) if col_sup and pd.notna(row.get(col_sup)) else 0
            deuda      = float(row.get(col_deuda, 0)) if pd.notna(row.get(col_deuda)) else 0
            tasacion   = float(row.get(col_tasacion, 0)) if pd.notna(row.get(col_tasacion)) else 0
            reclam     = float(row.get(col_reclam, 0)) if col_reclam and pd.notna(row.get(col_reclam)) else 0
            base_sub   = float(row.get(col_subasta, 0)) if col_subasta and pd.notna(row.get(col_subasta)) else 0
            fase       = str(row.get(col_fase, "")).strip().lower() if col_fase else ""
            fecha_sub  = str(row.get(col_fecha, "")) if col_fecha else ""
            ref_cat    = str(row.get(col_ref_cat, "")) if col_ref_cat else ""
            estado     = str(row.get(col_estado, "")) if col_estado else ""

            # Filtrar sin tasación válida
            if tasacion <= 0:
                n_sin_tasacion += 1
                continue
            if deuda <= 0:
                continue

            # Filtros de sidebar
            if fondos_sel and fondo not in fondos_sel:
                continue
            if fases_sel:
                fase_emoji = EMOJI_FASE.get(fase, fase)
                if fase not in fases_sel:
                    continue

            # Filtro tipo inmueble NPL
            tipo_up = tipo_act.upper()
            if tipo_filtro_npl == "Solo pisos" and not any(x in tipo_up for x in ["PISO", "APART", "ESTUDIO", "FLAT"]):
                continue
            if tipo_filtro_npl == "Solo casas" and not any(x in tipo_up for x in ["CASA", "CHALET", "UNIFAM", "VILLA"]):
                continue

            # Métricas financieras NPL
            ltv_real = round(deuda / tasacion * 100, 1) if tasacion > 0 else 999
            if max_ltv < 100 and ltv_real > max_ltv:
                continue

            precio_entrada = base_sub if base_sub > 0 else deuda * 0.75
            descuento_tasacion = round((tasacion - precio_entrada) / tasacion * 100, 1) if tasacion > 0 else 0
            precio_m2 = round(tasacion / superficie, 0) if superficie > 0 else 0

            # LTV etiqueta
            if ltv_real <= 60:    nivel_ltv = "🟢 Óptimo"
            elif ltv_real <= 80:  nivel_ltv = "🟡 Moderado"
            elif ltv_real <= 100: nivel_ltv = "🟠 Elevado"
            else:                 nivel_ltv = "🔴 Crítico"

            # Fase legible
            fase_legible = EMOJI_FASE.get(fase, fase.replace("_", " ").title() if fase else "Desconocida")

            # Recomendación por fase
            if SCORE_FASE.get(fase, 0) >= 80:
                recom_fase = "⚡ ACTUAR URGENTE — Subasta próxima"
            elif SCORE_FASE.get(fase, 0) >= 60:
                recom_fase = "⚠️ Proceso avanzado — Monitorizar"
            elif SCORE_FASE.get(fase, 0) >= 30:
                recom_fase = "📋 Proceso en curso — Tiempo disponible"
            else:
                recom_fase = "🗂️ Fase inicial — Largo plazo"

            # Score NPL
            score = calcular_score_npl(deuda, tasacion, reclam, precio_entrada, fase)

            # Filtro mínimo score
            if score < min_score:
                continue

            url_catastro = link_catastro(ref_cat)
            dir_corta = (direccion[:50] + "...") if len(str(direccion)) > 50 else direccion

            resultados.append({
                "Score NPL": score,
                "ID Dossier": id_val,
                "Código Fondo": ref_cod,
                "Fondo/Cartera": fondo,
                "Ref. Catastral": ref_cat,
                "🔗 Catastro": url_catastro,
                "Provincia": provincia,
                "Municipio": municipio,
                "Dirección": dir_corta,
                "Tipo activo": tipo_act,
                "Superficie (m²)": superficie,
                "Deuda OPB (€)": round(deuda, 0),
                "Tasación (€)": round(tasacion, 0),
                "Reclamación (€)": round(reclam, 0),
                "Base subasta (€)": round(base_sub, 0),
                "LTV real (%)": ltv_real,
                "Nivel LTV": nivel_ltv,
                "Descuento s/tasación (%)": descuento_tasacion,
                "Precio/m² (€)": precio_m2,
                "Fase judicial": fase_legible,
                "Fecha subasta": fecha_sub,
                "Estado gestión": estado,
                "Recom. fase": recom_fase,
            })
        except:
            continue

    if n_sin_tasacion > 0:
        st.info(f"ℹ️ {n_sin_tasacion} activos sin tasación válida fueron excluidos del análisis.")

    df_res = pd.DataFrame(resultados)
    if len(df_res) > 0:
        df_res = df_res.sort_values("Score NPL", ascending=False).reset_index(drop=True)
    return df_res

# ─── 10. GENERADOR PDF ────────────────────────────────────────────────────────
def generar_pdf_inmueble(row, modo_npl=False):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    version = "NPL" if modo_npl else "v9.0"
    title_style = ParagraphStyle("title", fontSize=18, textColor=colors.HexColor("#1a1a2e"),
                                  spaceAfter=6, fontName="Helvetica-Bold")
    sub_style   = ParagraphStyle("sub", fontSize=11, textColor=colors.HexColor("#6c757d"), spaceAfter=16)
    label_style = ParagraphStyle("label", fontSize=9,  textColor=colors.HexColor("#6c757d"), fontName="Helvetica")
    value_style = ParagraphStyle("value", fontSize=12, textColor=colors.HexColor("#212529"), fontName="Helvetica-Bold")
    body_style  = ParagraphStyle("body", fontSize=10, textColor=colors.HexColor("#343a40"), leading=14)
    footer_style= ParagraphStyle("footer", fontSize=8, textColor=colors.HexColor("#adb5bd"), alignment=1)

    story.append(Paragraph(f"🏠 OKUPRO {version} — Ficha de inmueble", title_style))

    if modo_npl:
        municipio = row.get("Municipio", row.get("Ciudad", "N/A"))
        story.append(Paragraph(
            f"{row.get('Dirección','N/A')} · {municipio} · {row.get('Provincia','N/A')}", sub_style))
        # Identificadores NPL
        story.append(Paragraph(f"ID Dossier: {row.get('ID Dossier','—')} | Código Fondo: {row.get('Código Fondo','—')} | Fondo: {row.get('Fondo/Cartera','—')}", body_style))
        ref = row.get("Ref. Catastral","")
        url = link_catastro(ref)
        if ref and ref != "nan":
            story.append(Paragraph(f"Ref. Catastral: {ref}", body_style))
        if url:
            story.append(Paragraph(f"Catastro: {url}", body_style))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#dee2e6")))
        story.append(Spacer(1, 0.4*cm))

        def fila(label, val):
            return [Paragraph(label, label_style), Paragraph(str(val), value_style)]

        score = row.get("Score NPL", 0)
        data_tabla = [
            ["", ""],
            fila("Tipo de activo", f"{row.get('Tipo activo','N/A')} · {row.get('Superficie (m²)',0):.0f} m²"),
            fila("Deuda OPB", f"€ {row.get('Deuda OPB (€)',0):,.0f}"),
            fila("Tasación oficial", f"€ {row.get('Tasación (€)',0):,.0f}"),
            fila("Reclamación judicial", f"€ {row.get('Reclamación (€)',0):,.0f}"),
            fila("Base subasta", f"€ {row.get('Base subasta (€)',0):,.0f}"),
            fila("LTV real", f"{row.get('LTV real (%)',0):.1f}%  ({row.get('Nivel LTV','')})"),
            fila("Descuento s/tasación", f"{row.get('Descuento s/tasación (%)',0):.1f}%"),
            fila("Precio/m²", f"€ {row.get('Precio/m² (€)',0):,.0f}"),
            fila("Fase judicial", str(row.get("Fase judicial",""))),
            fila("Fecha subasta", str(row.get("Fecha subasta",""))),
            fila("Estado gestión", str(row.get("Estado gestión",""))),
            fila("Recomendación fase", str(row.get("Recom. fase",""))),
            fila("Score NPL", f"{score:.0f} / 100"),
        ]
    else:
        story.append(Paragraph(
            f"{row.get('Dirección','N/A')} · {row.get('Municipio','N/A')} · {row.get('Barrio','N/A')}", sub_style))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#dee2e6")))
        story.append(Spacer(1, 0.4*cm))

        riesgo = row.get("Riesgo zona", "REVISAR")
        colores_r = {"BAJA":"#28a745","MEDIA":"#ffc107","ALTA":"#dc3545","REVISAR":"#6c757d"}
        color_r = colores_r.get(riesgo, "#6c757d")
        riesgo_style = ParagraphStyle("riesgo", fontSize=13, textColor=colors.HexColor(color_r),
                                       fontName="Helvetica-Bold", spaceAfter=12)
        iconos = {"BAJA":"● ZONA DE RIESGO BAJO","MEDIA":"● ZONA DE RIESGO MEDIO",
                  "ALTA":"● ZONA DE RIESGO ALTO","REVISAR":"● ZONA SIN DATOS — REVISAR"}
        story.append(Paragraph(iconos.get(riesgo, riesgo), riesgo_style))
        story.append(Paragraph(str(row.get("Recomendación", "")), body_style))
        story.append(Spacer(1, 0.4*cm))

        def fila(label, val):
            return [Paragraph(label, label_style), Paragraph(str(val), value_style)]

        # Ref Catastral + link
        ref = row.get("Ref. Catastral", "")
        url = row.get("🔗 Catastro","")
        ref_text = f"{ref}" + (f" → {url}" if url else "")

        score = row.get("Score OKUPRO", 0)
        data_tabla = [
            ["", ""],
            fila("Ref. Catastral", ref_text),
            fila("Tipo de inmueble", f"{row.get('Tipo','N/A')} · {row.get('Superficie (m²)',0):.0f} m²"),
            fila("Precio original", f"€ {row.get('Precio original (€)',0):,.0f}"),
            fila("Precio oferta (con descuento)", f"€ {row.get('Precio oferta (€)',0):,.0f}  ({row.get('Descuento %',0):.1f}% dto.)"),
            fila("Precio de mercado estimado", f"€ {row.get('Precio mercado (€)',0):,.0f}"),
            fila("ROI Flip estimado", f"{row.get('ROI Flip (%)',0):.1f}%"),
            fila("Rentabilidad bruta (alquiler)", f"{row.get('Rent. bruta (%)',0):.1f}%"),
            fila("Rentabilidad neta (alquiler)", f"{row.get('Rent. neta (%)',0):.2f}%"),
            fila("Cashflow mensual neto", f"€ {row.get('Cashflow mensual (€)',0):,.0f}"),
            fila("Payback estimado", f"{row.get('Payback (años)',0):.1f} años"),
            fila("Inversión total estimada", f"€ {row.get('Inversión total (€)',0):,.0f}"),
            fila("Coste desahucio estimado", f"€ {row.get('_coste_desahucio',0):,.0f}  (~{row.get('Meses desahucio est.',0)} meses)"),
            fila("Score OKUPRO", f"{score:.0f} / 100"),
        ]

    tabla = Table(data_tabla, colWidths=[7*cm, 10*cm])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#f8f9fa")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f8f9fa")]),
        ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#dee2e6")),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
    ]))
    story.append(tabla)
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#dee2e6")))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph("OKUPRO v9.0 · Uso exclusivamente informativo · No constituye asesoramiento financiero", footer_style))

    doc.build(story)
    buf.seek(0)
    return buf

# ─── 11. SIDEBAR ──────────────────────────────────────────────────────────────
st.sidebar.header("⚙️ Configuración")
tipo_filtro = st.sidebar.radio("Tipo de inmueble:", ["Todos", "Solo pisos", "Solo casas"])
USAR_CATASTRO = st.sidebar.checkbox("🏛️ Completar CP y dirección con Catastro (lento: ~0,5 s por inmueble)", value=False,
                                    help="Consulta la Sede del Catastro con cada referencia catastral para sacar código postal, dirección y uso. Mejora el precio por zona.")
top_n = st.sidebar.slider("Top resultados a mostrar", 10, 200, 50, step=5)

st.sidebar.markdown("---")
st.sidebar.subheader("💶 Parámetros de cashflow")
vacancia_pct      = st.sidebar.slider("Vacancia estimada (%)", 0, 25, 8)
reforma_m2        = st.sidebar.slider("Coste reforma (€/m²)", 0, 500, 80)
ibi_anual         = st.sidebar.number_input("IBI anual (€)", 0, 5000, 400)
comunidad_mensual = st.sidebar.number_input("Comunidad mensual (€)", 0, 500, 60)
seguro_anual      = st.sidebar.number_input("Seguro anual (€)", 0, 2000, 250)
incluir_desahucio = st.sidebar.checkbox("Incluir coste de desahucio", value=True)

st.sidebar.markdown("---")
st.sidebar.subheader("⚖️ Pesos del Score OKUPRO")
st.sidebar.caption("Solo para carteras estándar. Deben sumar 1.0")
w_roi     = st.sidebar.slider("Peso ROI Flip",          0.0, 1.0, 0.30, 0.05)
w_alq     = st.sidebar.slider("Peso Rent. alquiler",    0.0, 1.0, 0.25, 0.05)
w_mercado = st.sidebar.slider("Peso precio vs mercado", 0.0, 1.0, 0.20, 0.05)
w_riesgo  = st.sidebar.slider("Peso zona de riesgo",    0.0, 1.0, 0.25, 0.05)
total_w = round(w_roi + w_alq + w_mercado + w_riesgo, 2)
if abs(total_w - 1.0) > 0.01:
    st.sidebar.warning(f"⚠️ Los pesos suman {total_w:.2f} — deberían sumar 1.0")

st.sidebar.markdown("---")
st.sidebar.subheader("📊 Precios de mercado personalizados")
archivo_precios = st.sidebar.file_uploader("Excel con precios (opcional)", type=["xlsx","xls"],
                                            help="Columnas: Municipio, PrecioVenta (€/m²), PrecioAlquiler (€/m²)")
precios_usuario = None
if archivo_precios:
    try:
        df_precios = pd.read_excel(archivo_precios)
        precios_usuario = {}
        for _, r in df_precios.iterrows():
            mun = str(r.iloc[0]).strip()
            precios_usuario[mun] = {"venta": float(r.iloc[1]), "alquiler": float(r.iloc[2])}
        st.sidebar.success(f"✅ {len(precios_usuario)} municipios cargados")
    except Exception as e:
        st.sidebar.error(f"Error: {e}")

st.sidebar.markdown("---")
st.sidebar.subheader("🔍 Filtros de alerta")
umbral_roi  = st.sidebar.slider("ROI Flip mínimo (%)", 0, 80, 0)
umbral_rent = st.sidebar.slider("Rent. bruta mínima (%)", 0, 20, 0)
solo_riesgo_bajo = st.sidebar.checkbox("Solo riesgo BAJO")
solo_revisar     = st.sidebar.checkbox("Solo requieren revisión manual")

# ─── 12. HEADER ───────────────────────────────────────────────────────────────
st.title("🏠 OKUPRO v9.0")
st.subheader("Analizador de carteras inmobiliarias · Pisos ocupados · NPL · Banco Malo · SAREB")

# ─── 13. CARGA PRINCIPAL ──────────────────────────────────────────────────────
archivo = st.file_uploader("📂 Sube tu archivo Excel con la cartera", type=["xlsx", "xls"])
vuln_dict = cargar_vulnerabilidad()

if archivo is not None:
    try:
        df_raw = pd.read_excel(archivo)
        st.success(f"✅ Archivo cargado: **{len(df_raw):,} filas** · {len(df_raw.columns)} columnas")

        # ── Detectar modo ──────────────────────────────────────────────────────
        modo_npl = detectar_modo_npl(df_raw)

        if modo_npl:
            st.markdown(
                '<span class="badge-npl">📊 MODO NPL DETECTADO — Cartera de préstamos / Banco malo</span>',
                unsafe_allow_html=True)
            st.markdown("")

            # Filtros NPL en sidebar dinámico
            col_fondo_col = encontrar_columna(df_raw, ["portfolio","cartera","fondo"])
            fondos_disponibles = []
            if col_fondo_col:
                fondos_disponibles = sorted(df_raw[col_fondo_col].dropna().astype(str).unique().tolist())

            col_fase_col = encontrar_columna(df_raw, ["legalphase","fase judicial","fase"])
            fases_disponibles = []
            if col_fase_col:
                fases_disponibles = sorted(df_raw[col_fase_col].dropna().astype(str).unique().tolist())

            with st.expander("🎯 Filtros NPL avanzados", expanded=True):
                c1, c2 = st.columns(2)
                fondos_sel = c1.multiselect("Filtrar por fondo/cartera", fondos_disponibles)
                fases_sel  = c2.multiselect("Filtrar por fase judicial", fases_disponibles)
                c3, c4 = st.columns(2)
                min_score_npl = c3.slider("Score NPL mínimo", 0, 100, 0)
                max_ltv       = c4.slider("LTV máximo (%)", 50, 200, 120)
                tipo_filtro_npl = st.radio("Tipo de activo:", ["Todos","Solo pisos","Solo casas"], horizontal=True)

            with st.spinner("⏳ Analizando cartera NPL..."):
                df_res = procesar_npl(
                    df_raw,
                    fondos_sel=fondos_sel,
                    fases_sel=fases_sel,
                    min_score=min_score_npl,
                    max_ltv=max_ltv,
                    tipo_filtro_npl=tipo_filtro_npl
                )

            if len(df_res) == 0:
                st.warning("⚠️ No se encontraron activos NPL válidos con los filtros seleccionados.")
                st.stop()

            # ── MÉTRICAS NPL ──────────────────────────────────────────────────
            st.subheader("📊 Resumen del portfolio NPL")
            m = st.columns(6)
            m[0].metric("Total analizados", f"{len(df_res):,}")
            m[1].metric("Score NPL medio", f"{df_res['Score NPL'].mean():.0f}/100")
            m[2].metric("LTV medio", f"{df_res['LTV real (%)'].mean():.0f}%")
            m[3].metric("Descuento medio", f"{df_res['Descuento s/tasación (%)'].mean():.0f}%")
            fondos_unicos = df_res["Fondo/Cartera"].nunique() if "Fondo/Cartera" in df_res.columns else 0
            m[4].metric("Fondos", fondos_unicos)
            subastas = (df_res["Fase judicial"].str.contains("Subasta", na=False)).sum()
            m[5].metric("🔥 En subasta", subastas)

            # ── TABLA NPL ─────────────────────────────────────────────────────
            st.subheader(f"🏆 Top {min(top_n, len(df_res))} Oportunidades NPL")

            cols_mostrar_npl = [
                "Score NPL", "ID Dossier", "Código Fondo", "Fondo/Cartera",
                "Ref. Catastral", "Provincia", "Municipio", "Dirección",
                "Tipo activo", "Superficie (m²)",
                "Deuda OPB (€)", "Tasación (€)", "Reclamación (€)", "Base subasta (€)",
                "LTV real (%)", "Nivel LTV", "Descuento s/tasación (%)", "Precio/m² (€)",
                "Fase judicial", "Fecha subasta", "Recom. fase"
            ]
            cols_mostrar_npl = [c for c in cols_mostrar_npl if c in df_res.columns]
            df_display = df_res[cols_mostrar_npl].head(top_n).copy()

            def color_score_npl(val):
                if val >= 70: return "background-color:#d4edda;color:#155724"
                elif val >= 40: return "background-color:#fff3cd;color:#856404"
                else: return "background-color:#f8d7da;color:#721c24"

            def color_ltv(val):
                try:
                    v = float(val)
                    if v <= 60:   return "background-color:#d4edda;color:#155724"
                    elif v <= 80: return "background-color:#fff3cd;color:#856404"
                    elif v <= 100:return "background-color:#ffe5b0;color:#7a4800"
                    else:         return "background-color:#f8d7da;color:#721c24"
                except: return ""

            fmt_npl = {
                "Deuda OPB (€)": "€ {:,.0f}",
                "Tasación (€)": "€ {:,.0f}",
                "Reclamación (€)": "€ {:,.0f}",
                "Base subasta (€)": "€ {:,.0f}",
                "LTV real (%)": "{:.1f}%",
                "Descuento s/tasación (%)": "{:.1f}%",
                "Precio/m² (€)": "€ {:,.0f}",
            }
            # Solo formatear columnas que existen
            fmt_npl = {k: v for k, v in fmt_npl.items() if k in df_display.columns}

            styled = df_display.style.format(fmt_npl)
            if "Score NPL" in df_display.columns:
                styled = styled.map(color_score_npl, subset=["Score NPL"])
            if "LTV real (%)" in df_display.columns:
                styled = styled.map(color_ltv, subset=["LTV real (%)"])

            st.dataframe(styled, use_container_width=True, height=480)

            # ── LINK CATASTRO ──────────────────────────────────────────────────
            if "Ref. Catastral" in df_res.columns:
                st.markdown("#### 🔍 Localizar finca en el Catastro")
                refs_validas = df_res.head(top_n)[["ID Dossier","Código Fondo","Ref. Catastral","🔗 Catastro"]].copy()
                refs_validas = refs_validas[refs_validas["Ref. Catastral"].notna() &
                                            (refs_validas["Ref. Catastral"] != "") &
                                            (refs_validas["Ref. Catastral"] != "nan")]
                if len(refs_validas) > 0:
                    for _, r_row in refs_validas.head(10).iterrows():
                        url = r_row.get("🔗 Catastro", "")
                        ref = r_row.get("Ref. Catastral", "")
                        idd = r_row.get("ID Dossier","")
                        if url:
                            st.markdown(f"**{idd}** · `{ref}` → [Ver en Catastro]({url})")
                else:
                    st.info("No se encontraron referencias catastrales en este dataset.")

            # ── PDF NPL ───────────────────────────────────────────────────────
            st.subheader("📄 Informe PDF por activo NPL")
            ids_npl = df_res["ID Dossier"].astype(str).tolist()
            id_sel = st.selectbox("Selecciona activo por ID Dossier", ids_npl)
            if id_sel:
                row_sel = df_res[df_res["ID Dossier"].astype(str) == id_sel].iloc[0]
                c1, c2 = st.columns([2,1])
                with c1:
                    st.markdown(f"**Fondo:** {row_sel.get('Fondo/Cartera','—')} | **Código:** {row_sel.get('Código Fondo','—')}")
                    st.markdown(f"**LTV:** `{row_sel.get('LTV real (%)','—')}%` {row_sel.get('Nivel LTV','')}")
                    st.markdown(f"**Descuento s/tasación:** `{row_sel.get('Descuento s/tasación (%)','—')}%`")
                    st.markdown(f"**Fase judicial:** {row_sel.get('Fase judicial','—')}")
                    st.markdown(f"**Recomendación:** {row_sel.get('Recom. fase','—')}")
                    st.markdown(f"**Score NPL:** `{row_sel.get('Score NPL',0):.0f} / 100`")
                    ref = row_sel.get("Ref. Catastral","")
                    url = row_sel.get("🔗 Catastro","")
                    if url:
                        st.markdown(f"**Ref. Catastral:** `{ref}` → [🔍 Ver en Catastro]({url})")
                with c2:
                    pdf_buf = generar_pdf_inmueble(row_sel, modo_npl=True)
                    st.download_button(
                        "📥 Descargar PDF ficha NPL",
                        pdf_buf,
                        file_name=f"NPL_{id_sel}.pdf",
                        mime="application/pdf"
                    )

            # ── GRÁFICOS NPL ──────────────────────────────────────────────────
            st.subheader("📈 Análisis visual NPL")
            tab1, tab2, tab3, tab4 = st.tabs(["Score vs LTV", "Por fondo", "Por fase", "Distribución"])

            df_plot = df_res.head(top_n)

            with tab1:
                if "LTV real (%)" in df_plot.columns and "Descuento s/tasación (%)" in df_plot.columns:
                    fig1 = px.scatter(
                        df_plot,
                        x="LTV real (%)", y="Descuento s/tasación (%)",
                        color="Score NPL",
                        color_continuous_scale="RdYlGn",
                        size="Superficie (m²)" if "Superficie (m²)" in df_plot.columns else None,
                        hover_data=["ID Dossier","Fondo/Cartera","Fase judicial","Municipio"],
                        title="LTV vs Descuento sobre tasación (tamaño = superficie)",
                    )
                    st.plotly_chart(fig1, use_container_width=True)

            with tab2:
                if "Fondo/Cartera" in df_plot.columns:
                    fondo_stats = (df_res.groupby("Fondo/Cartera")
                                   .agg(n=("Score NPL","count"),
                                        score_medio=("Score NPL","mean"),
                                        ltv_medio=("LTV real (%)","mean"),
                                        descuento_medio=("Descuento s/tasación (%)","mean"))
                                   .reset_index().sort_values("score_medio", ascending=False))
                    fig2 = px.bar(fondo_stats, x="Fondo/Cartera", y="score_medio",
                                  color="n", title="Score NPL medio por fondo",
                                  labels={"score_medio":"Score NPL medio","n":"Nº activos"},
                                  color_continuous_scale="Blues",
                                  hover_data=["ltv_medio","descuento_medio"])
                    fig2.update_xaxes(tickangle=45)
                    st.plotly_chart(fig2, use_container_width=True)

            with tab3:
                if "Fase judicial" in df_plot.columns:
                    fase_stats = (df_res.groupby("Fase judicial")
                                  .agg(n=("Score NPL","count"),
                                       score_medio=("Score NPL","mean"))
                                  .reset_index().sort_values("score_medio", ascending=False))
                    fig3 = px.bar(fase_stats, x="Fase judicial", y="n",
                                  color="score_medio", title="Activos por fase judicial",
                                  labels={"n":"Nº activos","score_medio":"Score medio"},
                                  color_continuous_scale="RdYlGn")
                    fig3.update_xaxes(tickangle=45)
                    st.plotly_chart(fig3, use_container_width=True)

            with tab4:
                fig4 = px.histogram(df_res, x="Score NPL", nbins=20,
                                    color_discrete_sequence=["#1a1a2e"],
                                    title="Distribución Score NPL")
                fig4.add_vline(x=df_res["Score NPL"].mean(), line_dash="dash",
                               annotation_text="Media", line_color="#e74c3c")
                st.plotly_chart(fig4, use_container_width=True)

            # ── DESCARGA EXCEL NPL ────────────────────────────────────────────
            st.subheader("📥 Exportar resultados NPL")
            cols_export = [c for c in df_res.columns if c != "🔗 Catastro"]
            output = BytesIO()
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                df_res[cols_export].to_excel(writer, index=False, sheet_name="NPL_Top_Resultados")
            st.download_button(
                "📥 Descargar Excel NPL",
                output.getvalue(),
                f"ocupro_v9_npl_top{top_n}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        else:
            # ── MODO ESTÁNDAR (Pisos Okupados) ────────────────────────────────
            st.markdown(
                '<span class="badge-okup">🏠 MODO ESTÁNDAR — Cartera de pisos okupados</span>',
                unsafe_allow_html=True)
            st.markdown("")

            alertas = validar_datos(df_raw)
            if alertas:
                with st.expander("⚠️ Informe de calidad de datos", expanded=True):
                    for a in alertas:
                        st.markdown(a)

            with st.expander("🔍 Columnas detectadas"):
                cols_check = {
                    "ID": ["id","prinex","expediente","inmueble"],
                    "Municipio": ["municipio","poblacion","población","ciudad","localidad"],
                    "Dirección": ["direccion","domicilio","calle","address"],
                    "CP": ["postal","cp","codigo postal","código postal"],
                    "Superficie": ["superficie","metros","m2","construidos"],
                    "Precio": ["pvp","precio","importe","valor","euros"],
                    "Ref. Catastral": ["catastral","ref. catastral","referencia catastral"],
                    "Fase SAE": ["fase sae","fase_sae","OCUPADO - FASE SAE","fase ocupado"],
                }
                for nombre, posibles in cols_check.items():
                    col = encontrar_columna_cp(df_raw) if nombre == "CP" else encontrar_columna(df_raw, posibles)
                    st.write(f"**{nombre}:** {col or '❌ No encontrada'}")

            with st.spinner("⏳ Analizando cartera..."):
                df_res = procesar_excel(
                    df_raw, tipo_filtro, precios_usuario, vuln_dict,
                    vacancia_pct, reforma_m2, incluir_desahucio,
                    ibi_anual, comunidad_mensual, seguro_anual,
                    w_roi, w_alq, w_mercado, w_riesgo
                )

            if len(df_res) == 0:
                st.warning("⚠️ No se encontraron inmuebles con los filtros seleccionados.")
                st.stop()

            # Filtros de alerta
            df_filtrado = df_res.copy()
            if umbral_roi  > 0: df_filtrado = df_filtrado[df_filtrado["ROI Flip (%)"] >= umbral_roi]
            if umbral_rent > 0: df_filtrado = df_filtrado[df_filtrado["Rent. bruta (%)"] >= umbral_rent]
            if solo_riesgo_bajo: df_filtrado = df_filtrado[df_filtrado["Riesgo zona"] == "BAJA"]
            if solo_revisar:     df_filtrado = df_filtrado[df_filtrado["Riesgo zona"] == "REVISAR"]

            # Métricas
            st.subheader("📊 Resumen de la cartera")
            cols = st.columns(6)
            cols[0].metric("Total analizados", len(df_filtrado))
            cols[1].metric("🟢 Riesgo BAJO",  (df_filtrado["Riesgo zona"]=="BAJA").sum())
            cols[2].metric("🟡 Riesgo MEDIO", (df_filtrado["Riesgo zona"]=="MEDIA").sum())
            cols[3].metric("🔴 Riesgo ALTO",  (df_filtrado["Riesgo zona"]=="ALTA").sum())
            cols[4].metric("ROI Flip medio",  f"{df_filtrado['ROI Flip (%)'].mean():.1f}%")
            cols[5].metric("Score medio",     f"{df_filtrado['Score OKUPRO'].mean():.0f}/100")

            st.subheader(f"🏆 Top {min(top_n, len(df_filtrado))} Oportunidades")
            cols_mostrar = [
                "Score OKUPRO", "ID", "Ref. Catastral", "Municipio", "Barrio", "Tipo",
                "Superficie (m²)", "Precio oferta (€)", "Precio mercado (€)", "Origen precio",
                "ROI Flip (%)", "Rent. bruta (%)", "Rent. neta (%)",
                "Cashflow mensual (€)", "Payback (años)", "Inversión total (€)",
                "Riesgo zona", "% Vulnerable", "Recomendación"
            ]
            cols_mostrar = [c for c in cols_mostrar if c in df_filtrado.columns]
            df_display = df_filtrado[cols_mostrar].head(top_n).copy()

            def color_score(val):
                if val >= 70: return "background-color:#d4edda;color:#155724"
                elif val >= 40: return "background-color:#fff3cd;color:#856404"
                else: return "background-color:#f8d7da;color:#721c24"

            def color_riesgo(val):
                m = {"BAJA":"background-color:#d4edda;color:#155724",
                     "MEDIA":"background-color:#fff3cd;color:#856404",
                     "ALTA":"background-color:#f8d7da;color:#721c24",
                     "REVISAR":"background-color:#e2e3e5;color:#383d41"}
                return m.get(val,"")

            fmt_std = {k: v for k, v in {
                "Precio oferta (€)": "€ {:,.0f}",
                "Precio mercado (€)": "€ {:,.0f}",
                "Inversión total (€)": "€ {:,.0f}",
                "Cashflow mensual (€)": "€ {:,.0f}",
                "ROI Flip (%)": "{:.1f}%",
                "Rent. bruta (%)": "{:.1f}%",
                "Rent. neta (%)": "{:.2f}%",
            }.items() if k in df_display.columns}

            styled = df_display.style.format(fmt_std)
            if "Score OKUPRO" in df_display.columns:
                styled = styled.map(color_score, subset=["Score OKUPRO"])
            if "Riesgo zona" in df_display.columns:
                styled = styled.map(color_riesgo, subset=["Riesgo zona"])

            st.dataframe(styled, use_container_width=True, height=420)

            # Links Catastro
            if "Ref. Catastral" in df_filtrado.columns:
                refs_ok = df_filtrado.head(top_n)[["ID","Ref. Catastral","🔗 Catastro"]].copy()
                refs_ok = refs_ok[refs_ok["Ref. Catastral"].notna() &
                                  (refs_ok["Ref. Catastral"] != "") &
                                  (refs_ok["Ref. Catastral"] != "nan")]
                if len(refs_ok) > 0:
                    with st.expander("🔍 Links directos al Catastro"):
                        for _, r_row in refs_ok.head(15).iterrows():
                            url = r_row.get("🔗 Catastro","")
                            ref = r_row.get("Ref. Catastral","")
                            idd = r_row.get("ID","")
                            if url:
                                st.markdown(f"**{idd}** · `{ref}` → [Ver en Catastro]({url})")

            # PDF
            st.subheader("📄 Informe PDF por inmueble")
            ids_disp = df_filtrado["ID"].astype(str).tolist()
            id_sel = st.selectbox("Selecciona un inmueble por ID", ids_disp)
            if id_sel:
                row_sel = df_filtrado[df_filtrado["ID"].astype(str) == id_sel].iloc[0]
                c1, c2 = st.columns([2,1])
                with c1:
                    nivel = row_sel["Riesgo zona"]
                    st.markdown(f"**Semáforo zona:** {semaforo_html(nivel)}", unsafe_allow_html=True)
                    st.markdown(f"**Recomendación:** {row_sel['Recomendación']}")
                    st.markdown(f"**Score OKUPRO:** `{row_sel['Score OKUPRO']:.0f} / 100`")
                    st.markdown(f"**Cashflow mensual:** `€ {row_sel['Cashflow mensual (€)']:,.0f}`")
                    st.markdown(f"**Payback:** `{row_sel['Payback (años)']:.1f} años`")
                    ref = row_sel.get("Ref. Catastral","")
                    url = row_sel.get("🔗 Catastro","")
                    if url:
                        st.markdown(f"**Ref. Catastral:** `{ref}` → [🔍 Ver en Catastro]({url})")
                with c2:
                    pdf_buf = generar_pdf_inmueble(row_sel, modo_npl=False)
                    st.download_button(
                        "📥 Descargar PDF ficha",
                        pdf_buf,
                        file_name=f"OKUPRO_{id_sel}.pdf",
                        mime="application/pdf"
                    )

            # Gráficos
            st.subheader("📈 Análisis visual interactivo")
            tab1, tab2, tab3, tab4 = st.tabs(["ROI vs Riesgo", "Cashflow", "Municipios", "Distribución Score"])

            with tab1:
                fig1 = px.scatter(
                    df_filtrado.head(top_n),
                    x="ROI Flip (%)", y="Rent. neta (%)",
                    color="Riesgo zona",
                    color_discrete_map={"BAJA":"#28a745","MEDIA":"#ffc107","ALTA":"#dc3545","REVISAR":"#6c757d"},
                    size="Superficie (m²)", hover_data=["ID","Municipio","Barrio","Score OKUPRO"],
                    title="ROI Flip vs Rentabilidad neta (tamaño = superficie)",
                )
                st.plotly_chart(fig1, use_container_width=True)

            with tab2:
                fig2 = px.bar(
                    df_filtrado.head(top_n).sort_values("Cashflow mensual (€)", ascending=True),
                    x="Cashflow mensual (€)", y="ID", orientation="h",
                    color="Riesgo zona",
                    color_discrete_map={"BAJA":"#28a745","MEDIA":"#ffc107","ALTA":"#dc3545","REVISAR":"#6c757d"},
                    title="Cashflow mensual neto por inmueble",
                    hover_data=["Municipio","Score OKUPRO","Payback (años)"]
                )
                st.plotly_chart(fig2, use_container_width=True)

            with tab3:
                muni_stats = (df_filtrado.groupby("Municipio")
                              .agg(n=("Score OKUPRO","count"),
                                   score_medio=("Score OKUPRO","mean"),
                                   roi_medio=("ROI Flip (%)","mean"))
                              .reset_index()
                              .sort_values("score_medio", ascending=False).head(15))
                fig3 = px.bar(muni_stats, x="Municipio", y="score_medio",
                              color="n", title="Score medio por municipio (Top 15)",
                              labels={"score_medio":"Score medio OKUPRO","n":"Nº inmuebles"},
                              color_continuous_scale="Greens")
                fig3.update_xaxes(tickangle=45)
                st.plotly_chart(fig3, use_container_width=True)

            with tab4:
                fig4 = px.histogram(df_filtrado, x="Score OKUPRO", nbins=20,
                                    color_discrete_sequence=["#4a90d9"],
                                    title="Distribución del Score OKUPRO")
                fig4.add_vline(x=df_filtrado["Score OKUPRO"].mean(), line_dash="dash",
                               annotation_text="Media", line_color="red")
                st.plotly_chart(fig4, use_container_width=True)

            # Descarga
            st.subheader("📥 Exportar resultados")
            cols_export = [c for c in df_filtrado.columns if not c.startswith("_")]
            output = BytesIO()
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                df_filtrado[cols_export].to_excel(writer, index=False, sheet_name="OKUPRO_Resultados")
            st.download_button(
                "📥 Descargar Excel completo",
                output.getvalue(),
                "ocupro_v9_resultados.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

    except Exception as e:
        st.error(f"❌ Error: {str(e)}")
        import traceback
        st.code(traceback.format_exc())
else:
    st.info("📂 Sube un archivo Excel para comenzar el análisis")
    with st.expander("ℹ️ Tipos de Excel aceptados"):
        st.markdown("""
        **🏠 Cartera pisos okupados** (detectado automáticamente):

        | Columna | Nombres aceptados |
        |---------|------------------|
        | Identificador | id, prinex, expediente, inmueble |
        | Municipio | municipio, poblacion, ciudad, localidad |
        | Dirección | direccion, domicilio, calle, address |
        | Código Postal | postal, cp, codigo postal |
        | Superficie | superficie, metros, m2, construidos |
        | Precio | pvp, precio, importe, valor, euros |
        | Ref. Catastral | catastral, ref. catastral |
        | Fase SAE | fase sae, OCUPADO - FASE SAE |

        ---

        **📊 Cartera NPL / Banco Malo** (detectado automáticamente):

        | Columna | Nombres aceptados |
        |---------|------------------|
        | ID Dossier | dossier_id, dossier, id |
        | Código fondo | reference_code, cod_fondo |
        | Fondo/Cartera | portfolio, cartera, fondo |
        | Municipio | municipality, municipio, ciudad |
        | Dirección | address, direccion, calle |
        | Superficie | surface, superficie, m2 |
        | **Deuda OPB** | **cutoff_opb, deuda, opb, saldo** |
        | **Tasación** | **internal_appraisal_value, hv_ownership, tasacion** |
        | Reclamación | claim, reclamacion |
        | Base subasta | auction_base, base subasta |
        | **Fase judicial** | **legalphase, fase judicial** |
        | Fecha subasta | auction_date, fecha subasta |
        | Ref. Catastral | ref. catastral, catastral |
        """)

st.markdown("---")
st.caption("OKUPRO v9.0 · Modo NPL automático · Score NPL especializado · Ref. Catastral + Link Catastro · Deduplicación · Fase judicial")
