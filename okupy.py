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
CP_MUNICIPIOS_CAT = {  # INE, Callejero del Censo Electoral (CP -> municipios), solo Cataluña
    "08001": ['Barcelona'],
    "08002": ['Barcelona'],
    "08003": ['Barcelona'],
    "08004": ['Barcelona'],
    "08005": ['Barcelona'],
    "08006": ['Barcelona'],
    "08007": ['Barcelona'],
    "08008": ['Barcelona'],
    "08009": ['Barcelona'],
    "08010": ['Barcelona'],
    "08011": ['Barcelona'],
    "08012": ['Barcelona'],
    "08013": ['Barcelona'],
    "08014": ['Barcelona'],
    "08015": ['Barcelona'],
    "08016": ['Barcelona'],
    "08017": ['Barcelona'],
    "08018": ['Barcelona'],
    "08019": ['Barcelona'],
    "08020": ['Barcelona'],
    "08021": ['Barcelona'],
    "08022": ['Barcelona'],
    "08023": ['Barcelona'],
    "08024": ['Barcelona'],
    "08025": ['Barcelona'],
    "08026": ['Barcelona'],
    "08027": ['Barcelona'],
    "08028": ['Barcelona'],
    "08029": ['Barcelona'],
    "08030": ['Barcelona'],
    "08031": ['Barcelona'],
    "08032": ['Barcelona'],
    "08033": ['Barcelona'],
    "08034": ['Barcelona'],
    "08035": ['Barcelona'],
    "08036": ['Barcelona'],
    "08037": ['Barcelona'],
    "08038": ['Barcelona'],
    "08039": ['Barcelona'],
    "08040": ['Barcelona'],
    "08041": ['Barcelona'],
    "08042": ['Barcelona'],
    "08073": ['Cornellà de Llobregat'],
    "08100": ['Mollet del Vallès'],
    "08101": ['Piera'],
    "08104": ['Mollet del Vallès'],
    "08105": ['Sant Fost de Campsentelles'],
    "08106": ['Santa Maria de Martorelles'],
    "08107": ['Martorelles'],
    "08110": ['Montcada i Reixac'],
    "08120": ['La Llagosta'],
    "08130": ['Santa Perpètua de Mogoda'],
    "08140": ['Caldes de Montbui'],
    "08146": ['Gallifa'],
    "08148": ["L'Estany"],
    "08150": ['Parets del Vallès'],
    "08160": ['Montmeló'],
    "08170": ['Montornès del Vallès'],
    "08172": ['Sant Cugat del Vallès'],
    "08173": ['Sant Cugat del Vallès'],
    "08174": ['Sant Cugat del Vallès'],
    "08175": ['Sant Cugat del Vallès'],
    "08178": ['Collsuspina'],
    "08180": ['Moià'],
    "08181": ['Sentmenat'],
    "08182": ['Sant Feliu de Codines'],
    "08183": ['Castellcir', 'Castellterçol', 'Granera'],
    "08184": ['Palau-solità i Plegamans', 'Sabadell'],
    "08185": ['Lliçà de Vall'],
    "08186": ["Lliçà d'Amunt"],
    "08187": ['Santa Eulàlia de Ronçana'],
    "08188": ['Vallromanes'],
    "08189": ['Sant Quirze Safaja'],
    "08190": ['Sant Cugat del Vallès'],
    "08191": ['Rubí'],
    "08192": ['Sant Quirze del Vallès'],
    "08193": ['Cerdanyola del Vallès'],
    "08194": ['Sant Quirze del Vallès'],
    "08195": ['Sant Cugat del Vallès'],
    "08196": ['Sant Cugat del Vallès'],
    "08197": ['Sant Cugat del Vallès'],
    "08198": ['Sant Cugat del Vallès'],
    "08201": ['Sabadell'],
    "08202": ['Sabadell'],
    "08203": ['Sabadell'],
    "08204": ['Mataró', 'Sabadell'],
    "08205": ['Sabadell'],
    "08206": ['Sabadell'],
    "08207": ['Sabadell'],
    "08208": ['Sabadell'],
    "08210": ['Barberà del Vallès'],
    "08211": ['Castellar del Vallès'],
    "08212": ['Sant Llorenç Savall'],
    "08213": ['Polinyà'],
    "08214": ['Badia del Vallès'],
    "08220": ['Sant Boi de Llobregat'],
    "08221": ['Terrassa'],
    "08222": ['Terrassa'],
    "08223": ['Terrassa'],
    "08224": ['Terrassa'],
    "08225": ['Terrassa'],
    "08226": ['Terrassa'],
    "08227": ['Terrassa'],
    "08228": ['Terrassa'],
    "08230": ['Matadepera'],
    "08231": ['Ullastrell'],
    "08232": ['Viladecavalls'],
    "08233": ['Vacarisses'],
    "08240": ['Manresa'],
    "08241": ['Castellbell i el Vilar', 'Manresa'],
    "08242": ['Manresa'],
    "08243": ['Manresa'],
    "08250": ['Sant Joan de Vilatorrada'],
    "08251": ['Castellnou de Bages', 'Santpedor'],
    "08253": ['Sant Salvador de Guardiola'],
    "08254": ['El Pont de Vilomara i Rocafort'],
    "08255": ['Castellfollit del Boix'],
    "08256": ['Aguilar de Segarra', 'Rajadell'],
    "08257": ['Santa Eugènia de Berga'],
    "08259": ['Fonollosa'],
    "08260": ['Súria'],
    "08261": ['Cardona'],
    "08262": ['Callús'],
    "08263": ['Sant Mateu de Bages'],
    "08269": ['Navàs', 'Sant Mateu de Bages'],
    "08270": ['Navarcles'],
    "08271": ['Artés'],
    "08272": ['Sant Fruitós de Bages'],
    "08273": ["Santa Maria d'Oló"],
    "08274": ['Sant Feliu Sasserra'],
    "08275": ['Calders', 'Monistrol de Calders'],
    "08278": ['Mura', 'Talamanca'],
    "08279": ['Avinyó'],
    "08280": ['Calaf'],
    "08281": ['Calonge de Segarra', 'Els Prats de Rei', 'Sant Pere Sallavinera', 'La Molsosa'],
    "08282": ['Pujalt', 'Sant Martí Sesgueioles'],
    "08283": ['Castellfollit de Riubregós'],
    "08289": ['Copons', 'Veciana', 'Sant Guim de Freixenet'],
    "08290": ['Cerdanyola del Vallès'],
    "08291": ['Ripollet'],
    "08292": ['Esparreguera'],
    "08293": ['Collbató'],
    "08294": ['El Bruc'],
    "08295": ['Sant Vicenç de Castellet'],
    "08296": ['Castellbell i el Vilar'],
    "08297": ['Castellgalí'],
    "08298": ['Marganell'],
    "08299": ['Rellinars'],
    "08301": ['Mataró'],
    "08302": ['Mataró'],
    "08303": ['Mataró'],
    "08304": ['Mataró'],
    "08310": ['Argentona'],
    "08317": ['Òrrius'],
    "08318": ['Dosrius'],
    "08319": ['Dosrius'],
    "08320": ['El Masnou'],
    "08328": ['Alella'],
    "08329": ['Teià'],
    "08330": ['Premià de Mar'],
    "08338": ['Premià de Dalt'],
    "08339": ['Vilassar de Dalt'],
    "08340": ['Vilassar de Mar'],
    "08348": ['Cabrils'],
    "08349": ['Cabrera de Mar'],
    "08350": ['Arenys de Mar'],
    "08358": ['Arenys de Munt'],
    "08359": ['Sant Iscle de Vallalta'],
    "08360": ['Canet de Mar'],
    "08370": ['Calella'],
    "08380": ['Malgrat de Mar'],
    "08389": ['Palafolls'],
    "08390": ['Montgat'],
    "08391": ['Tiana'],
    "08392": ['Sant Andreu de Llavaneres'],
    "08393": ["Caldes d'Estrac"],
    "08394": ['Sant Vicenç de Montalt'],
    "08395": ['Sant Pol de Mar'],
    "08396": ['Sant Cebrià de Vallalta'],
    "08397": ['Pineda de Mar'],
    "08398": ['Santa Susanna'],
    "08401": ['Granollers'],
    "08402": ['Granollers'],
    "08403": ['Granollers'],
    "08410": ['Vilanova del Vallès'],
    "08415": ['Bigues i Riells'],
    "08416": ['Bigues i Riells'],
    "08420": ['Canovelles'],
    "08430": ['La Roca del Vallès'],
    "08440": ['Cardedeu'],
    "08445": ['Cànoves i Samalús'],
    "08450": ['Llinars del Vallès'],
    "08455": ['Vilalba Sasserra'],
    "08458": ['Sant Pere de Vilamajor'],
    "08459": ['Sant Antoni de Vilamajor'],
    "08460": ['Santa Maria de Palautordera'],
    "08461": ['Sant Esteve de Palautordera'],
    "08469": ['Fogars de Montclús', 'Montseny'],
    "08470": ['Sant Celoni'],
    "08471": ['Vallgorguina'],
    "08472": ['Campins'],
    "08474": ['Gualba'],
    "08476": ['Sant Celoni'],
    "08479": ['Fogars de Montclús'],
    "08480": ["L'Ametlla del Vallès"],
    "08490": ['Tordera'],
    "08495": ['Fogars de la Selva'],
    "08500": ['Vic'],
    "08503": ['Gurb', 'Sant Bartomeu del Grau'],
    "08504": ['Sant Julià de Vilatorta', "Sant Sadurní d'Osormort"],
    "08505": ['Santa Eulàlia de Riuprimer'],
    "08506": ['Calldetenes'],
    "08507": ['Santa Eugènia de Berga'],
    "08508": ['Les Masies de Voltregà'],
    "08509": ['Santa Cecília de Voltregà'],
    "08510": ['Les Masies de Roda', 'Roda de Ter'],
    "08511": ["L'Esquirol", 'Tavertet'],
    "08512": ['Sant Hipòlit de Voltregà'],
    "08513": ['Prats de Lluçanès'],
    "08514": ['Lluçà'],
    "08515": ["Sant Martí d'Albars"],
    "08516": ['Olost'],
    "08517": ['Sagàs', 'Santa Maria de Merlès'],
    "08518": ['Oristà'],
    "08519": ['Folgueroles', 'Tavèrnoles', 'Vic', 'Vilanova de Sau'],
    "08520": ['Les Franqueses del Vallès'],
    "08521": ['Les Franqueses del Vallès'],
    "08522": ['Malla'],
    "08529": ['Muntanyola'],
    "08530": ['La Garriga'],
    "08540": ['Centelles'],
    "08550": ['Balenyà'],
    "08551": ['Tona'],
    "08552": ['Taradell'],
    "08553": ['Seva'],
    "08554": ['Seva'],
    "08559": ['El Brull'],
    "08560": ['Manlleu'],
    "08569": ["L'Esquirol", 'Rupit i Pruit'],
    "08570": ['Torelló'],
    "08571": ['Sant Vicenç de Torelló'],
    "08572": ['Sant Pere de Torelló'],
    "08573": ['Orís'],
    "08580": ['Sant Quirze de Besora'],
    "08584": ['Santa Maria de Besora'],
    "08585": ['Montesquiu'],
    "08586": ['Sant Agustí de Lluçanès'],
    "08587": ['Alpens'],
    "08588": ['Sora'],
    "08589": ['Perafita', 'Sant Boi de Lluçanès', 'Sobremunt'],
    "08590": ['Figaró-Montmany'],
    "08591": ['Aiguafreda'],
    "08592": ['Sant Martí de Centelles'],
    "08593": ['Tagamanent'],
    "08600": ['Berga'],
    "08604": ["Castell de l'Areny"],
    "08605": ['Montclar'],
    "08607": ['Sant Jaume de Frontanyà'],
    "08610": ['Avià'],
    "08611": ['Olvan'],
    "08612": ['Montmajor'],
    "08613": ['Vilada'],
    "08614": ["L'Espunyola"],
    "08617": ['Capolat'],
    "08618": ['Castellar del Riu'],
    "08619": ['Borredà', 'La Quar'],
    "08620": ['Sant Vicenç dels Horts'],
    "08629": ['Torrelles de Llobregat'],
    "08630": ['Abrera'],
    "08635": ['Sant Esteve Sesrovires'],
    "08640": ['Olesa de Montserrat'],
    "08650": ['Sallent'],
    "08660": ['Balsareny', 'Sitges'],
    "08670": ['Navàs'],
    "08672": ['Gaià'],
    "08673": ['Viver i Serrateix'],
    "08680": ['Gironella'],
    "08690": ['Santa Coloma de Cervelló'],
    "08691": ['Monistrol de Montserrat'],
    "08692": ['Puig-reig'],
    "08693": ['Casserres'],
    "08694": ['Guardiola de Berguedà', 'Sant Julià de Cerdanyola'],
    "08695": ['Bagà', 'Gisclareny'],
    "08696": ["Castellar de n'Hug", 'La Pobla de Lillet'],
    "08697": ['Saldes', 'Josa i Tuixén'],
    "08698": ['Fígols', 'La Nou de Berguedà', 'Marganell', 'Cercs'],
    "08699": ['Vallcebre'],
    "08700": ['Igualada'],
    "08710": ['Santa Margarida de Montbui'],
    "08711": ['Òdena'],
    "08712": ['Sant Martí de Tous'],
    "08717": ['Argençola', 'Montmaneu', 'Talavera'],
    "08718": ["Cabrera d'Anoia"],
    "08719": ['Castellolí', 'Jorba', 'Rubió'],
    "08720": ['Vilafranca del Penedès'],
    "08729": ['Castellet i la Gornal'],
    "08730": ['Santa Margarida i els Monjos'],
    "08731": ['Sant Martí Sarroca'],
    "08732": ['Castellet i la Gornal', 'Castellví de la Marca'],
    "08733": ['El Pla del Penedès'],
    "08734": ['Avinyonet del Penedès', 'Olèrdola'],
    "08735": ['Vilobí del Penedès'],
    "08736": ['Font-rubí'],
    "08737": ['Torrelles de Foix'],
    "08738": ['Pontons'],
    "08739": ['Subirats'],
    "08740": ['Sant Andreu de la Barca'],
    "08750": ['Molins de Rei'],
    "08753": ['Pallejà'],
    "08754": ['El Papiol'],
    "08755": ['Castellbisbal'],
    "08756": ['La Palma de Cervelló'],
    "08757": ['Corbera de Llobregat'],
    "08758": ['Cervelló'],
    "08759": ['Vallirana'],
    "08760": ['Martorell'],
    "08769": ['Castellví de Rosanes'],
    "08770": ["Sant Sadurní d'Anoia"],
    "08773": ['Mediona'],
    "08775": ['Torrelavit'],
    "08776": ['Sant Pere de Riudebitlles'],
    "08777": ['Sant Quintí de Mediona'],
    "08779": ['La Llacuna'],
    "08780": ['Pallejà'],
    "08781": ['Els Hostalets de Pierola'],
    "08782": ['Masquefa'],
    "08783": ['Masquefa'],
    "08784": ['Piera'],
    "08785": ["Vallbona d'Anoia"],
    "08786": ['Capellades'],
    "08787": ['Carme', 'Orpí', 'La Pobla de Claramunt', 'Santa Maria de Miralles'],
    "08788": ['Vilanova del Camí'],
    "08789": ['La Torre de Claramunt'],
    "08790": ['Gelida'],
    "08791": ["Sant Llorenç d'Hortons"],
    "08792": ['La Granada', 'Santa Fe del Penedès'],
    "08793": ['Avinyonet del Penedès'],
    "08794": ['Les Cabanyes'],
    "08795": ['Olesa de Bonesvalls'],
    "08796": ['Pacs del Penedès'],
    "08797": ['Puigdàlber'],
    "08798": ['Avinyonet del Penedès', 'Sant Cugat Sesgarrigues'],
    "08799": ['Olèrdola'],
    "08800": ['Vilanova i la Geltrú'],
    "08801": ['Terrassa'],
    "08810": ['Sant Pere de Ribes'],
    "08811": ['Canyelles'],
    "08812": ['Sant Pere de Ribes'],
    "08818": ['Olivella'],
    "08820": ['El Prat de Llobregat'],
    "08830": ['Sant Boi de Llobregat'],
    "08840": ['Viladecans'],
    "08849": ['Sant Climent de Llobregat'],
    "08850": ['Gavà'],
    "08859": ['Begues'],
    "08860": ['Castelldefels', 'Sitges'],
    "08870": ['Sitges'],
    "08871": ['Sitges'],
    "08872": ['Sitges'],
    "08880": ['Cubelles'],
    "08901": ["L'Hospitalet de Llobregat"],
    "08902": ["L'Hospitalet de Llobregat"],
    "08903": ["L'Hospitalet de Llobregat"],
    "08904": ["L'Hospitalet de Llobregat"],
    "08905": ["L'Hospitalet de Llobregat"],
    "08906": ["L'Hospitalet de Llobregat"],
    "08907": ["L'Hospitalet de Llobregat"],
    "08908": ["L'Hospitalet de Llobregat"],
    "08911": ['Badalona'],
    "08912": ['Badalona'],
    "08913": ['Badalona'],
    "08914": ['Badalona'],
    "08915": ['Badalona'],
    "08916": ['Badalona'],
    "08917": ['Badalona'],
    "08918": ['Badalona'],
    "08921": ['Santa Coloma de Gramenet'],
    "08922": ['Santa Coloma de Gramenet'],
    "08923": ['Santa Coloma de Gramenet'],
    "08924": ['Santa Coloma de Gramenet'],
    "08930": ['Sant Adrià de Besòs'],
    "08940": ['Cornellà de Llobregat'],
    "08950": ['Esplugues de Llobregat'],
    "08960": ['Sant Just Desvern'],
    "08970": ['Sant Joan Despí'],
    "08980": ['Sant Feliu de Llobregat'],
    "17001": ['Girona'],
    "17002": ['Girona'],
    "17003": ['Girona'],
    "17004": ['Girona'],
    "17005": ['Girona'],
    "17006": ['Girona'],
    "17007": ['Girona'],
    "17100": ["La Bisbal d'Empordà"],
    "17110": ['Forallac'],
    "17111": ['Forallac'],
    "17113": ['Forallac'],
    "17114": ['Ullastret'],
    "17116": ["Cruïlles, Monells i Sant Sadurní de l'Heura"],
    "17117": ["Cruïlles, Monells i Sant Sadurní de l'Heura"],
    "17118": ["Cruïlles, Monells i Sant Sadurní de l'Heura"],
    "17120": ['La Pera'],
    "17121": ['Corçà', "Cruïlles, Monells i Sant Sadurní de l'Heura"],
    "17123": ['Torrent'],
    "17124": ['Palafrugell'],
    "17130": ["L'Escala", 'Torroella de Montgrí'],
    "17131": ['Rupià'],
    "17132": ['Foixà'],
    "17133": ['Foixà', 'Parlavà', 'Serra de Daró', 'Ultramort'],
    "17134": ["La Tallada d'Empordà"],
    "17136": ['Albons'],
    "17137": ['Viladamat'],
    "17140": ['Ullà'],
    "17141": ["Bellcaire d'Empordà", 'Torroella de Montgrí'],
    "17142": ['Verges'],
    "17143": ['Jafre'],
    "17144": ['Colomers', 'Vilopriu'],
    "17150": ['Sant Gregori'],
    "17151": ['Sant Gregori'],
    "17152": ['Sant Martí de Llémena'],
    "17153": ['Sant Martí de Llémena'],
    "17154": ['Sant Aniol de Finestres'],
    "17160": ['Anglès'],
    "17161": ['Osor'],
    "17162": ['Bescanó'],
    "17164": ['Sant Gregori', 'Sant Martí de Llémena', 'Sant Julià del Llor i Bonmatí'],
    "17165": ['La Cellera de Ter'],
    "17166": ['La Cellera de Ter', 'Susqueda'],
    "17170": ['Amer'],
    "17171": ['Sant Aniol de Finestres', 'Susqueda'],
    "17172": ["Les Planes d'Hostoles"],
    "17173": ["Les Planes d'Hostoles"],
    "17174": ['Sant Feliu de Pallerols'],
    "17176": ["La Vall d'en Bas"],
    "17177": ["La Vall d'en Bas"],
    "17178": ['Les Preses', "La Vall d'en Bas"],
    "17179": ['Riudaura', "La Vall d'en Bas"],
    "17180": ['Vilablareix'],
    "17181": ['Aiguaviva'],
    "17182": ['Bescanó'],
    "17183": ["Vilobí d'Onyar"],
    "17184": ["Vilobí d'Onyar"],
    "17185": ["Vilobí d'Onyar"],
    "17190": ['Salt'],
    "17199": ["Canet d'Adri", 'Sant Gregori'],
    "17200": ['Palafrugell'],
    "17210": ['Palafrugell'],
    "17211": ['Palafrugell'],
    "17212": ['Palafrugell'],
    "17213": ['Begur'],
    "17214": ['Regencós'],
    "17220": ['Sant Feliu de Guíxols'],
    "17227": ['Vilamaniscle'],
    "17230": ['Palamós'],
    "17240": ['Llagostera', "Santa Cristina d'Aro"],
    "17241": ['Quart'],
    "17242": ['Quart'],
    "17243": ['Llambilles'],
    "17244": ['Cassà de la Selva', "Cruïlles, Monells i Sant Sadurní de l'Heura"],
    "17245": ["Santa Cristina d'Aro"],
    "17246": ["Santa Cristina d'Aro"],
    "17248": ["Castell-Platja d'Aro", 'Sant Feliu de Guíxols'],
    "17249": ["Castell-Platja d'Aro"],
    "17250": ["Castell-Platja d'Aro"],
    "17251": ['Calonge'],
    "17252": ['Calonge'],
    "17253": ['Mont-ras', 'Vall-llobrega'],
    "17255": ['Begur'],
    "17256": ['Palau-sator', 'Pals'],
    "17257": ['Fontanilles', 'Gualta', 'Torroella de Montgrí'],
    "17258": ['Torroella de Montgrí'],
    "17300": ['Blanes'],
    "17310": ['Lloret de Mar'],
    "17320": ['Palamós', 'Tossa de Mar'],
    "17400": ['Breda'],
    "17401": ['Arbúcies'],
    "17402": ['Arbúcies'],
    "17403": ['Sant Hilari Sacalm'],
    "17404": ['Riells i Viabrea'],
    "17405": ['Espinelves'],
    "17406": ['Viladrau'],
    "17410": ['Sils'],
    "17411": ['Vidreres'],
    "17412": ['Maçanet de la Selva'],
    "17420": ['Sils'],
    "17421": ['Riudarenes'],
    "17430": ['Lloret de Mar', 'Santa Coloma de Farners'],
    "17441": ['Brunyola'],
    "17450": ['Hostalric'],
    "17451": ['Sant Feliu de Buixalleu'],
    "17452": ['Massanes'],
    "17454": ['Sant Andreu Salou'],
    "17455": ['Caldes de Malavella'],
    "17456": ['Caldes de Malavella'],
    "17457": ['Riudellots de la Selva'],
    "17458": ['Fornells de la Selva'],
    "17459": ['Campllong'],
    "17460": ['Celrà'],
    "17461": ['Girona'],
    "17462": ['Bordils', 'Juià', 'Madremanya', 'Sant Martí Vell'],
    "17463": ['Flaçà', 'Foixà', 'Sant Joan de Mollet'],
    "17464": ['Cervià de Ter', 'Sant Jordi Desvalls', 'Viladasens'],
    "17465": ['Saus, Camallera i Llampaies'],
    "17466": ['Garrigoles', 'Vilopriu'],
    "17467": ['Sant Mori', 'Saus, Camallera i Llampaies'],
    "17468": ['Bàscara', 'Vilademuls'],
    "17469": ["El Far d'Empordà", 'Siurana', 'Fortià', 'Riumors', 'Vilamalla'],
    "17470": ['Sant Pere Pescador'],
    "17472": ["L'Armentera"],
    "17473": ['Ventalló'],
    "17474": ['Torroella de Fluvià', 'Vilamacolum'],
    "17475": ['Sant Miquel de Fluvià', 'Ventalló'],
    "17476": ['Garrigàs', 'Palau de Santa Eulàlia'],
    "17480": ['Roses'],
    "17481": ['Sant Julià de Ramis'],
    "17482": ['Sant Julià de Ramis'],
    "17483": ['Bàscara', 'Vilaür'],
    "17484": ['Figueres'],
    "17485": ['Vila-sacra'],
    "17486": ["Castelló d'Empúries", 'Figueres'],
    "17487": ["Castelló d'Empúries"],
    "17488": ['Cadaqués'],
    "17489": ['El Port de la Selva', 'La Selva de Mar'],
    "17490": ['Llançà'],
    "17491": ['Peralada'],
    "17492": ['Peralada'],
    "17493": ['Pedret i Marzà', 'Vilajuïga'],
    "17494": ['Pau'],
    "17495": ['Palau-saverdera'],
    "17496": ['Colera'],
    "17497": ['Portbou'],
    "17500": ['Ripoll'],
    "17512": ['Les Llosses'],
    "17513": ['Les Llosses'],
    "17515": ['Vidrà'],
    "17520": ['Puigcerdà'],
    "17527": ['Llívia'],
    "17528": ['Guils de Cerdanya'],
    "17529": ['Puigcerdà'],
    "17530": ['Campdevànol'],
    "17531": ['Campdevànol', 'Gombrèn'],
    "17532": ['Les Llosses'],
    "17534": ['Campelles', 'Queralbs', 'Pardines', 'Ribes de Freser'],
    "17535": ['Planoles'],
    "17536": ['Toses'],
    "17537": ['Alp'],
    "17538": ['Alp', 'Das', 'Fontanals de Cerdanya', 'Urús'],
    "17539": ['Bolvir', 'Ger', 'Isòvol', 'Meranges'],
    "17600": ['Figueres'],
    "17700": ['Borrassà', 'La Jonquera'],
    "17706": ['Pont de Molins'],
    "17707": ['Agullana', 'La Vajol'],
    "17708": ['Cantallops'],
    "17709": ['La Jonquera'],
    "17720": ['Maçanet de Cabrenys'],
    "17721": ['Maçanet de Cabrenys'],
    "17722": ['Darnius'],
    "17723": ['Boadella i les Escaules', 'Biure'],
    "17730": ['Llers'],
    "17731": ['Terrades'],
    "17732": ['Sant Llorenç de la Muga'],
    "17733": ['Albanyà'],
    "17734": ['Albanyà'],
    "17740": ['Vilafant'],
    "17741": ['Cistella', 'Vilanant'],
    "17742": ['Avinyonet de Puigventós'],
    "17743": ['Vilanant'],
    "17744": ['Navata'],
    "17745": ['Lladó'],
    "17746": ['Cabanelles'],
    "17747": ['Cabanelles'],
    "17750": ['Capmany'],
    "17751": ['Sant Climent Sescebes'],
    "17752": ['Mollet de Peralada'],
    "17753": ['Espolla'],
    "17754": ['Rabós'],
    "17755": ['Rabós'],
    "17760": ['Vilabertran'],
    "17761": ['Cabanes'],
    "17762": ['Masarac'],
    "17763": ['Masarac'],
    "17770": ['Borrassà'],
    "17771": ["Santa Llogaia d'Àlguema"],
    "17772": ['Ordis'],
    "17773": ['Pontós'],
    "17780": ['Garriguella'],
    "17781": ['Vilamaniscle'],
    "17800": ['Olot'],
    "17810": ['Olot'],
    "17811": ['Santa Pau'],
    "17812": ['Olot'],
    "17813": ['La Vall de Bianya'],
    "17820": ['Banyoles'],
    "17830": ['Mieres', 'Sant Ferriol'],
    "17831": ['Sant Miquel de Campmajor'],
    "17832": ['Crespià', 'Esponellà'],
    "17833": ['Fontcoberta', 'Vilademuls'],
    "17834": ['Camós', 'Porqueres'],
    "17840": ['Sarrià de Ter'],
    "17843": ['Palol de Revardit'],
    "17844": ['Cornellà del Terri'],
    "17846": ['Porqueres'],
    "17850": ['Besalú', 'Beuda', 'Sant Ferriol'],
    "17851": ['Beuda', 'Maià de Montcal'],
    "17852": ['Serinyà'],
    "17853": ['Argelaguer', 'Sales de Llierca', 'Tortellà'],
    "17854": ['Camós', 'Sant Jaume de Llierca'],
    "17855": ['Montagut i Oix'],
    "17856": ['Castellfollit de la Roca', 'Montagut i Oix'],
    "17857": ['Sant Joan les Fonts'],
    "17858": ['La Vall de Bianya'],
    "17860": ['Sant Joan de les Abadesses'],
    "17861": ['Ogassa'],
    "17862": ['Vallfogona de Ripollès'],
    "17864": ['Sant Pau de Segúries'],
    "17865": ['Sant Pau de Segúries'],
    "17867": ['Camprodon'],
    "17868": ['Molló'],
    "17869": ['Llanars', 'Setcases', 'Vilallonga de Ter'],
    "25001": ['Lleida'],
    "25002": ['Lleida'],
    "25003": ['Lleida'],
    "25004": ['Lleida'],
    "25005": ['Lleida'],
    "25006": ['Lleida'],
    "25007": ['Lleida'],
    "25008": ['Lleida'],
    "25100": ['Almacelles'],
    "25110": ['Alpicat', 'Lleida', 'Torrefarrera'],
    "25111": ['Lleida'],
    "25112": ['Gimenells i el Pla de la Font'],
    "25113": ['Lleida'],
    "25114": ['Gimenells i el Pla de la Font'],
    "25120": ['Alfarràs'],
    "25122": ['Ivars de Noguera'],
    "25123": ['Torrefarrera'],
    "25124": ['Rosselló'],
    "25125": ['Alguaire'],
    "25126": ['Almenar', 'Torrefarrera'],
    "25130": ['Algerri'],
    "25131": ['Torre-serona'],
    "25132": ['Benavent de Segrià'],
    "25133": ['Vilanova de Segrià'],
    "25134": ['La Portella'],
    "25135": ['Albesa'],
    "25136": ['Castelló de Farfanya'],
    "25137": ['Corbins'],
    "25138": ['Torrelameu'],
    "25139": ['Menàrguens'],
    "25140": ['Arbeca'],
    "25141": ['Torregrossa'],
    "25142": ['Bellvís'],
    "25143": ['El Poal'],
    "25144": ['Bellvís'],
    "25150": ['Artesa de Lleida'],
    "25151": ['Aspa'],
    "25152": ['El Cogul'],
    "25153": ['Puigverd de Lleida'],
    "25154": ['Castelldans'],
    "25155": ["L'Albagés"],
    "25160": ['Granyena de les Garrigues'],
    "25161": ['Alfés'],
    "25162": ['Alcanó'],
    "25163": ['El Soleràs'],
    "25164": ['Els Torms'],
    "25165": ['Juncosa'],
    "25170": ['Torres de Segre'],
    "25171": ['Albatàrrec'],
    "25172": ['Montoliu de Lleida'],
    "25173": ['Sudanell'],
    "25174": ['Sunyer'],
    "25175": ['Sarroca de Lleida'],
    "25176": ['Torrebesses'],
    "25177": ['La Granadella', 'Bellaguarda'],
    "25178": ['Bovera'],
    "25179": ['Maials'],
    "25180": ['Alcarràs'],
    "25181": ['Soses'],
    "25182": ['Aitona'],
    "25183": ['Seròs'],
    "25184": ['Massalcoreig'],
    "25185": ["La Granja d'Escarp"],
    "25186": ['Llardecans'],
    "25187": ['Almatret'],
    "25191": ['Lleida'],
    "25192": ['Lleida'],
    "25193": ['Alcarràs', 'Lleida', 'Sant Llorenç de Morunys'],
    "25194": ['Lleida'],
    "25195": ['Lleida'],
    "25196": ['Lleida'],
    "25197": ['Lleida'],
    "25198": ['Lleida', 'Castell de Mur'],
    "25199": ['Lleida'],
    "25200": ['Cervera'],
    "25210": ['Guissona'],
    "25211": ['Massoteres', 'Sant Guim de la Plana', 'Tarroja de Segarra', 'Torrefeta i Florejacs'],
    "25212": ['Torrefeta i Florejacs', 'Els Plans de Sió'],
    "25213": ['Cervera', 'Talavera', "Ribera d'Ondara"],
    "25214": ['Cervera', 'Estaràs', 'Les Oluges', 'Senterada'],
    "25215": ['Estaràs', 'Sant Ramon'],
    "25216": ['Ivorra', 'Sant Ramon'],
    "25217": ['Baix Pallars', 'Granyena de Segarra', 'Montoliu de Segarra', "Ribera d'Ondara"],
    "25218": ['Cervera', 'Granyanella', 'Els Plans de Sió'],
    "25220": ["Bell-lloc d'Urgell"],
    "25221": ['Els Alamús'],
    "25222": ['Sidamon'],
    "25230": ['Mollerussa'],
    "25240": ['Linyola', 'Penelles'],
    "25241": ['Golmés'],
    "25242": ['Miralcamp'],
    "25243": ["El Palau d'Anglesola"],
    "25244": ['Fondarella'],
    "25245": ['Vila-sana'],
    "25250": ['Bellpuig'],
    "25260": ["Ivars d'Urgell"],
    "25261": ["Ivars d'Urgell", 'Penelles'],
    "25262": ['Barbens'],
    "25263": ['Preixana'],
    "25264": ['Vilanova de Bellpuig'],
    "25265": ['Castellnou de Seana'],
    "25266": ['Belianes', 'Maldà'],
    "25267": ['Sant Martí de Riucorb'],
    "25268": ['Els Omells de na Gaia', 'Vallbona de les Monges'],
    "25269": ['Vallbona de les Monges'],
    "25270": ['Sant Guim de Freixenet'],
    "25271": ['Estaràs', 'Sant Guim de Freixenet'],
    "25280": ['Olius', 'Solsona'],
    "25281": ['Llobera'],
    "25282": ['Sant Llorenç de Morunys'],
    "25283": ['Lladurs', 'Odèn'],
    "25284": ['La Coma i la Pedra'],
    "25285": ['Guixers'],
    "25286": ['Navès', 'Olius', 'Pinell de Solsonès'],
    "25287": ['Olius', 'Pinós', 'Riner'],
    "25288": ['Lladurs'],
    "25289": ['Bassella', 'Castellar de la Ribera'],
    "25290": ['Clariana de Cardener', 'Riner'],
    "25300": ['Tàrrega'],
    "25310": ['Agramunt'],
    "25315": ['Montgai'],
    "25316": ['Preixens'],
    "25317": ['Agramunt'],
    "25318": ['Agramunt', 'Oliola', 'Ossó de Sió', "Puigverd d'Agramunt"],
    "25320": ['Anglesola'],
    "25327": ['La Vall de Boí'],
    "25330": ['Vilagrassa'],
    "25331": ['Agramunt', 'Tornabous'],
    "25332": ['La Fuliola'],
    "25333": ['Penelles'],
    "25334": ['Castellserà', 'Sant Martí de Riucorb'],
    "25335": ['Penelles'],
    "25336": ["Bellmunt d'Urgell"],
    "25337": ["Bellcaire d'Urgell"],
    "25340": ['Montornès de Segarra', 'Verdú'],
    "25341": ['Ciutadilla', 'Guimerà', 'Nalec'],
    "25343": ['Sant Martí de Riucorb'],
    "25344": ['Sant Martí de Riucorb'],
    "25350": ['Tàrrega'],
    "25351": ['Tàrrega'],
    "25352": ['Tàrrega'],
    "25353": ['Tàrrega'],
    "25354": ['Tàrrega'],
    "25360": ['Tàrrega'],
    "25370": ['Artesa de Segre'],
    "25400": ['Les Borges Blanques'],
    "25410": ["L'Espluga Calba"],
    "25411": ['Fulleda'],
    "25412": ['Els Omellons'],
    "25413": ['La Floresta'],
    "25420": ['Puiggròs'],
    "25430": ['Juneda'],
    "25440": ['Vinaixa'],
    "25450": ["L'Albi"],
    "25457": ['El Vilosell'],
    "25460": ['Cervià de les Garrigues'],
    "25471": ['La Pobla de Cérvoles'],
    "25480": ['Tarrés'],
    "25500": ['La Pobla de Segur'],
    "25510": ['La Torre de Cabdella'],
    "25511": ['La Torre de Cabdella'],
    "25512": ['La Torre de Cabdella'],
    "25513": ['Baix Pallars', 'La Pobla de Segur', 'La Torre de Cabdella'],
    "25514": ['El Pont de Suert', 'Senterada'],
    "25515": ['La Torre de Cabdella'],
    "25516": ['Conca de Dalt', 'La Pobla de Segur'],
    "25517": ['Conca de Dalt'],
    "25518": ['Conca de Dalt'],
    "25520": ['El Pont de Suert'],
    "25526": ['La Vall de Boí', 'El Pont de Suert'],
    "25527": ['La Vall de Boí'],
    "25528": ['La Vall de Boí'],
    "25529": ['El Pont de Suert'],
    "25530": ['Vielha e Mijaran'],
    "25537": ['Vielha e Mijaran'],
    "25538": ['Vielha e Mijaran'],
    "25539": ['Naut Aran', 'Vielha e Mijaran'],
    "25540": ['Les'],
    "25547": ['El Vilosell'],
    "25548": ['Canejan'],
    "25549": ['Bausen'],
    "25550": ['Bossòst'],
    "25551": ['Arres', 'Es Bòrdes', 'Vilamòs'],
    "25552": ['El Pont de Suert', 'Vilaller'],
    "25553": ['Vilaller'],
    "25554": ['El Pont de Suert'],
    "25555": ['El Pont de Suert', 'Sarroca de Bellera', 'Senterada'],
    "25556": ['El Pont de Suert'],
    "25560": ['Alcoletge', 'Sort'],
    "25566": ['Soriguera'],
    "25567": ['Sort'],
    "25568": ['Sort'],
    "25569": ['Soriguera', 'Sort'],
    "25570": ['Vall de Cardós'],
    "25571": ['Esterri de Cardós', 'Lladorre', 'Vall de Cardós'],
    "25572": ['Vall de Cardós'],
    "25573": ['Alins'],
    "25574": ['Alins'],
    "25575": ['Alins'],
    "25576": ['Lladorre', 'Vall de Cardós'],
    "25577": ['Lladorre'],
    "25580": ["Esterri d'Àneu"],
    "25583": ['Tremp'],
    "25584": ['Tremp'],
    "25586": ['Alt Àneu'],
    "25587": ['Alt Àneu'],
    "25588": ["La Guingueta d'Àneu"],
    "25589": ['Alt Àneu'],
    "25590": ['Baix Pallars'],
    "25591": ['Baix Pallars'],
    "25592": ['Baix Pallars', 'Camarasa'],
    "25593": ['Soriguera'],
    "25594": ['Llavorsí', 'Rialp'],
    "25595": ['Farrera', 'Llavorsí', 'Tírvia', "La Guingueta d'Àneu"],
    "25596": ["La Guingueta d'Àneu"],
    "25597": ['Espot', "La Guingueta d'Àneu"],
    "25598": ['Naut Aran'],
    "25599": ['Naut Aran'],
    "25600": ['Balaguer'],
    "25610": ['Os de Balaguer'],
    "25611": ['Àger', 'Les Avellanes i Santa Linya', 'Os de Balaguer'],
    "25612": ['Les Avellanes i Santa Linya', 'Os de Balaguer'],
    "25613": ['Camarasa'],
    "25614": ['Os de Balaguer'],
    "25615": ['Camarasa'],
    "25616": ['Montgai'],
    "25617": ['La Sentiu de Sió', 'Vallfogona de Balaguer'],
    "25620": ['Tremp'],
    "25630": ['Talarn'],
    "25631": ['Castell de Mur'],
    "25632": ['Sant Esteve de la Sarga', 'Castell de Mur'],
    "25633": ['Tremp', 'Castell de Mur'],
    "25634": ['Tremp'],
    "25635": ['Tremp'],
    "25636": ['Tremp'],
    "25637": ['Tremp'],
    "25638": ['Gavet de la Conca', 'Llimiana'],
    "25639": ['Gavet de la Conca', 'Llimiana'],
    "25640": ['Tremp'],
    "25650": ['Isona i Conca Dellà'],
    "25651": ['Abella de la Conca', 'Isona i Conca Dellà'],
    "25652": ['Abella de la Conca'],
    "25653": ['Isona i Conca Dellà'],
    "25654": ['Tremp'],
    "25655": ['Isona i Conca Dellà'],
    "25656": ['Isona i Conca Dellà'],
    "25657": ['Isona i Conca Dellà'],
    "25658": ['Isona i Conca Dellà'],
    "25660": ['Alcoletge'],
    "25670": ['Térmens'],
    "25680": ['Vallfogona de Balaguer'],
    "25689": ['Gavet de la Conca'],
    "25690": ['Vilanova de la Barca'],
    "25691": ['Àger'],
    "25692": ['Àger', 'Camarasa'],
    "25693": ['Conca de Dalt', 'Salàs de Pallars'],
    "25700": ["La Seu d'Urgell"],
    "25710": ["La Seu d'Urgell"],
    "25711": ['Montferrer i Castellbò'],
    "25712": ['Montferrer i Castellbò'],
    "25713": ["Ribera d'Urgellet"],
    "25714": ['Montferrer i Castellbò', "Ribera d'Urgellet", "Les Valls d'Aguilar"],
    "25715": ['Alàs i Cerc'],
    "25716": ['Gósol'],
    "25717": ['Alàs i Cerc', 'La Vansa i Fórnols', 'Josa i Tuixén'],
    "25718": ['Alàs i Cerc'],
    "25719": ['Estamariu'],
    "25720": ['Bellver de Cerdanya'],
    "25721": ['Bellver de Cerdanya', 'Prats i Sansor', 'Riu de Cerdanya'],
    "25722": ['El Pont de Bar', 'Arsèguel', 'Cava'],
    "25723": ['El Pont de Bar'],
    "25724": ['Bellver de Cerdanya', 'Montellà i Martinet'],
    "25725": ['Montellà i Martinet'],
    "25726": ['Lles de Cerdanya'],
    "25727": ['Prullans'],
    "25730": ['Artesa de Segre'],
    "25735": ['Vilanova de Meià'],
    "25736": ['Artesa de Segre', 'Vilanova de Meià'],
    "25737": ['Alòs de Balaguer', 'Artesa de Segre', 'Bassella', 'Cubells', 'Foradada'],
    "25738": ['Artesa de Segre', 'Vilanova de Meià'],
    "25739": ['Artesa de Segre'],
    "25740": ['Ponts'],
    "25746": ['Ponts'],
    "25747": ['La Baronia de Rialb'],
    "25748": ['Cabanabona', 'Oliola', "Vilanova de l'Aguda"],
    "25749": ['Oliola', 'Ponts', "Vilanova de l'Aguda"],
    "25750": ['Torà'],
    "25751": ['Torà'],
    "25752": ['Biosca'],
    "25753": ['Biosca', 'Sanaüja'],
    "25790": ['Bassella', 'Coll de Nargó', 'Odèn', 'Oliana', 'Peramola'],
    "25791": ['Tiurana'],
    "25792": ['Bassella'],
    "25793": ['Coll de Nargó'],
    "25794": ['Cabó', 'Coll de Nargó', 'Organyà', 'Fígols i Alinyà'],
    "25795": ["Ribera d'Urgellet", "Les Valls d'Aguilar"],
    "25796": ["Ribera d'Urgellet"],
    "25797": ["Ribera d'Urgellet"],
    "25798": ['Les Valls de Valira'],
    "25799": ['El Pont de Bar'],
    "25969": ['Pizarra'],
    "43001": ['Tarragona'],
    "43002": ['Tarragona'],
    "43003": ['Tarragona'],
    "43004": ['Tarragona'],
    "43005": ['Tarragona'],
    "43006": ['Tarragona'],
    "43007": ['Tarragona'],
    "43008": ['Tarragona'],
    "43100": ['Tarragona'],
    "43110": ['La Canonja'],
    "43120": ['Constantí'],
    "43130": ['Tarragona'],
    "43140": ['La Pobla de Mafumet'],
    "43141": ['Vilallonga del Camp'],
    "43142": ['El Rourell'],
    "43143": ['La Masó', 'El Milà'],
    "43144": ['Vallmoll'],
    "43150": ['El Catllar'],
    "43151": ['Els Pallaresos'],
    "43152": ['Perafort'],
    "43153": ['Els Garidells'],
    "43154": ['La Secuita'],
    "43155": ['Perafort'],
    "43201": ['Reus'],
    "43202": ['Reus'],
    "43203": ['Reus'],
    "43204": ['Reus'],
    "43205": ['Reus'],
    "43206": ['Reus', 'Vila-seca'],
    "43207": ['Reus'],
    "43300": ['Mont-roig del Camp'],
    "43310": ['Colldejou'],
    "43311": ["Vilanova d'Escornalbou"],
    "43312": ["Vilanova d'Escornalbou"],
    "43320": ['Pratdip', 'Tivissa'],
    "43330": ['Riudoms'],
    "43340": ['Montbrió del Camp'],
    "43350": ['Les Borges del Camp'],
    "43360": ['Cornudella de Montsant'],
    "43361": ['La Morera de Montsant'],
    "43362": ['Cornudella de Montsant'],
    "43363": ['Ulldemolins'],
    "43364": ['Capafonts', 'La Febró', 'Mont-ral', 'Prades'],
    "43365": ['Alforja', 'Arbolí'],
    "43370": ["La Palma d'Ebre"],
    "43371": ['Margalef'],
    "43372": ['La Bisbal de Falset'],
    "43373": ['Cabacés'],
    "43374": ['La Vilella Baixa'],
    "43375": ['La Vilella Alta'],
    "43376": ['Poboleda'],
    "43379": ['La Morera de Montsant'],
    "43380": ['Vilaplana'],
    "43381": ["L'Aleixar"],
    "43382": ['Maspujols'],
    "43390": ['Riudecols'],
    "43391": ['Vinyols i els Arcs'],
    "43392": ['Castellvell del Camp'],
    "43393": ['Almoster'],
    "43400": ['Montblanc'],
    "43410": ['Montblanc'],
    "43411": ['Blancafort'],
    "43412": ['Solivella'],
    "43413": ['Passanant i Belltall'],
    "43414": ['Montblanc'],
    "43415": ['Montblanc'],
    "43420": ['Santa Coloma de Queralt'],
    "43421": ['Bellprat', 'Pontils'],
    "43422": ['Barberà de la Conca'],
    "43423": ['Pira'],
    "43424": ['Sarral'],
    "43425": ['Forès', 'Passanant i Belltall', 'Sarral'],
    "43426": ['Rocafort de Queralt'],
    "43427": ['Conesa', 'Llorac', 'Savallà del Comtat', 'Vallfogona de Riucorb'],
    "43428": ['Les Piles', 'Sarral'],
    "43429": ['Barberà de la Conca', 'Les Piles', 'Santa Coloma de Queralt'],
    "43430": ['Vimbodí i Poblet'],
    "43431": ['Bellprat'],
    "43439": ['Vallclara', 'Vilanova de Prades'],
    "43440": ["L'Espluga de Francolí"],
    "43442": ['Barberà de la Conca'],
    "43448": ['Vimbodí i Poblet'],
    "43449": ['Senan', 'Vimbodí i Poblet'],
    "43450": ['La Riba'],
    "43459": ['Montblanc', 'Mont-ral'],
    "43460": ['Alcover'],
    "43470": ['La Selva del Camp'],
    "43479": ["L'Albiol"],
    "43480": ['Vila-seca'],
    "43481": ['Vila-seca'],
    "43490": ['Vilaverd'],
    "43491": ['Valls'],
    "43495": ['Arnes'],
    "43500": ['Tortosa'],
    "43510": ['Tortosa'],
    "43511": ['Tivenys'],
    "43512": ['Benifallet'],
    "43513": ['Rasquera'],
    "43514": ['Mas de Barberans'],
    "43515": ['La Galera'],
    "43516": ['Godall'],
    "43517": ['Tortosa'],
    "43519": ['El Perelló'],
    "43520": ['Roquetes'],
    "43527": ['Tortosa'],
    "43528": ['Alfara de Carles'],
    "43529": ['Roquetes'],
    "43530": ['Alcanar'],
    "43540": ['Sant Carles de la Ràpita'],
    "43549": ['Amposta'],
    "43550": ['Ulldecona'],
    "43558": ['Freginals', 'Ulldecona'],
    "43559": ['Ulldecona'],
    "43560": ['La Sénia'],
    "43569": ['Alcanar'],
    "43570": ['Santa Bàrbara'],
    "43580": ['Deltebre'],
    "43590": ['Tortosa'],
    "43591": ['Aldover'],
    "43592": ['Xerta'],
    "43593": ['Paüls'],
    "43594": ['El Pinell de Brai'],
    "43595": ['Prat de Comte'],
    "43596": ['Horta de Sant Joan'],
    "43597": ['Arnes'],
    "43635": ['Alforja'],
    "43700": ['El Vendrell'],
    "43710": ['Santa Oliva'],
    "43711": ['Banyeres del Penedès'],
    "43712": ['Llorenç del Penedès'],
    "43713": ['Sant Jaume dels Domenys'],
    "43714": ['Aiguamúrcia', 'El Montmell'],
    "43715": ['Querol'],
    "43716": ['Albinyana'],
    "43717": ['La Bisbal del Penedès'],
    "43718": ['Albinyana', 'Masllorenç', 'El Montmell', 'Santa Oliva'],
    "43719": ['Bellvei'],
    "43720": ["L'Arboç"],
    "43730": ['Falset', 'Marçà'],
    "43736": ['La Figuera', 'El Masroig', 'El Molar'],
    "43737": ['Gratallops', 'El Lloar', 'Torroja del Priorat'],
    "43738": ['Bellmunt del Priorat'],
    "43739": ['Porrera'],
    "43740": ["Móra d'Ebre"],
    "43746": ['Tivissa'],
    "43747": ['Benissanet', 'Miravet'],
    "43748": ['Ginestar'],
    "43749": ['Garcia'],
    "43750": ['Flix'],
    "43760": ['El Morell'],
    "43761": ['La Pobla de Montornès'],
    "43762": ['La Riera de Gaià'],
    "43763": ['La Nou de Gaià', 'Vespella de Gaià'],
    "43764": ['El Catllar'],
    "43765": ['La Secuita'],
    "43770": ['Móra la Nova'],
    "43771": ['Riudecanyes'],
    "43772": ['Botarell'],
    "43773": ["L'Argentera", 'Duesaigües'],
    "43774": ['Pradell de la Teixeta', 'La Torre de Fontaubella'],
    "43775": ['Marçà'],
    "43776": ['Capçanes'],
    "43777": ['Els Guiamets'],
    "43780": ['Gandesa'],
    "43781": ['La Fatarella'],
    "43782": ['Vilalba dels Arcs'],
    "43783": ['La Pobla de Massaluca'],
    "43784": ["Corbera d'Ebre"],
    "43785": ['Bot'],
    "43786": ['Batea'],
    "43787": ['Caseres'],
    "43790": ["Riba-roja d'Ebre"],
    "43791": ['Ascó'],
    "43792": ["La Torre de l'Espanyol", 'Vinebre'],
    "43800": ['Valls'],
    "43810": ['El Pla de Santa Maria'],
    "43811": ['Cabra del Camp', 'Figuerola del Camp'],
    "43812": ['Bràfim', 'Montferri', 'El Montmell', 'Puigpelat', 'Rodonyà'],
    "43813": ['Alió', 'Valls'],
    "43814": ['Vila-rodona'],
    "43815": ['Aiguamúrcia', 'Mont-roig del Camp'],
    "43816": ['Querol'],
    "43817": ["El Pont d'Armentera"],
    "43820": ['Calafell'],
    "43830": ['Torredembarra'],
    "43839": ['Creixell'],
    "43840": ['Salou'],
    "43850": ['Cambrils'],
    "43860": ["L'Ametlla de Mar"],
    "43870": ['Amposta'],
    "43877": ["Sant Jaume d'Enveja"],
    "43878": ['Masdenverge'],
    "43879": ['Amposta', 'Masdenverge', "Sant Jaume d'Enveja"],
    "43880": ['El Vendrell'],
    "43881": ['Cunit'],
    "43882": ['Calafell'],
    "43883": ['Roda de Berà'],
    "43884": ['Bonastre'],
    "43885": ['Salomó'],
    "43886": ['Renau', 'Vilabella'],
    "43887": ['Nulles'],
    "43890": ["Vandellòs i l'Hospitalet de l'Infant"],
    "43891": ["Vandellòs i l'Hospitalet de l'Infant"],
    "43892": ['Mont-roig del Camp'],
    "43893": ['Altafulla'],
    "43894": ['Camarles'],
    "43895": ["L'Ampolla"],
    "43896": ["L'Aldea"],
    "43897": ['Tortosa'],
}

PRECIOS_CP = {
    # Barcelona ciudad (pisos, RealAdvisor, tabla por código postal)
    "08001": 3937, "08002": 4988, "08003": 4847, "08004": 4307, "08005": 5599, "08006": 6587,
    "08007": 7164, "08008": 7822, "08009": 6145, "08010": 7684, "08011": 5502, "08012": 5760,
    "08013": 5069, "08014": 4232, "08015": 5070, "08016": 3413, "08017": 7271, "08018": 5131,
    "08019": 3144, "08020": 3447, "08021": 7047, "08022": 5805, "08023": 4916, "08024": 4590,
    "08025": 4867, "08026": 4412, "08027": 4019, "08028": 4531, "08029": 5558, "08030": 4038,
    "08031": 3836, "08032": 3282, "08033": 2144, "08034": 7104, "08035": 3137, "08036": 5880,
    "08037": 6123, "08038": 3600, "08039": 5365, "08040": 3736, "08041": 4216, "08042": 2874,
    # Badalona
    "08911": 3662, "08912": 3561, "08913": 2389, "08914": 2250, "08915": 3088,
    "08916": 3150, "08917": 2308, "08918": 1689,
    # Santa Coloma de Gramenet
    "08922": 2117, "08924": 2332,
    # L'Hospitalet de Llobregat
    "08903": 3351, "08905": 2987, "08906": 2574, "08908": 3840,
    # Sabadell
    "08201": 3081, "08206": 2252, "08208": 2154,
    # Terrassa
    "08221": 2719, "08222": 2213, "08223": 2115, "08224": 2244, "08225": 2446,
    "08226": 2128, "08227": 2153, "08228": 1942,
    # Sant Cugat del Vallès
    "08172": 5071, "08173": 5412, "08174": 4912,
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
CAT_STATE = {"deadline": 0.0, "skipped": 0}

def iniciar_catastro(segundos=900):
    """Cada análisis dispone de un tiempo máximo para consultar el Catastro; lo que no llega se valora por municipio.
    Al volver a subir el archivo, lo ya consultado está guardado y se avanza más."""
    CAT_STATE["deadline"] = time.time() + segundos
    CAT_STATE["skipped"] = 0

def catastro_disponible():
    if time.time() > CAT_STATE["deadline"]:
        CAT_STATE["skipped"] += 1
        return False
    return True

def aviso_catastro_agotado():
    if CAT_STATE["skipped"] > 0:
        st.warning(f"⏱️ Se agotó el tiempo de consulta al Catastro: {CAT_STATE['skipped']} consultas se saltaron y esas filas "
                   f"se valoran por municipio. Vuelve a subir el mismo archivo para completar el resto (lo ya consultado queda guardado).")

def _cp_txt(cp):
    t = str(cp if cp is not None else "").strip()
    if t.endswith(".0"): t = t[:-2]
    return t.zfill(5) if t.isdigit() else ""

CATASTRO_URL = ("https://ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/"
                "OVCCallejero.asmx/Consulta_DNPRC")

@st.cache_data(ttl=60*60*24*30, show_spinner=False)
def _catastro_raw(rc):
    """Consulta pública y gratuita de la Sede del Catastro. Lanza excepción si falla (no se cachea)."""
    r = requests.get(CATASTRO_URL, params={"Provincia": "", "Municipio": "", "RC": rc}, timeout=8)
    r.raise_for_status()
    time.sleep(0.3)  # cortesía con el servicio
    return r.text

def consultar_catastro(ref):
    """Devuelve {'cp','direccion','uso','superficie','anio','varios'} o {} si no hay dato."""
    ref = re.sub(r"\s+", "", str(ref or "")).upper()
    if len(ref) < 14 or ref in ("NAN", "NONE"):
        return {}
    if not catastro_disponible():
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


CATASTRO_COORD_URL = "https://ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/OVCCoordenadas.asmx/Consulta_RCCOOR"

@st.cache_data(ttl=60*60*24*30, show_spinner=False)
def _catastro_coord_raw(lat, lon):
    """Catastro: referencia catastral de la parcela que contiene la coordenada (WGS84)."""
    r = requests.get(CATASTRO_COORD_URL, params={"SRS": "EPSG:4326", "Coordenada_X": lon, "Coordenada_Y": lat}, timeout=8)
    r.raise_for_status()
    time.sleep(0.3)
    return r.text

def cp_desde_coordenadas(lat, lon):
    """Código postal aproximado a partir de latitud/longitud: coordenada -> parcela catastral -> CP.
    Devuelve '' si no hay dato. La parcela puede no ser la finca exacta, por eso se marca como aproximado."""
    try:
        lat = round(float(lat), 6); lon = round(float(lon), 6)
    except Exception:
        return ""
    if not (27 < lat < 44.5 and -19 < lon < 5):          # fuera de España
        return ""
    d = 0.00012                                          # ~13 m: si la coordenada cae en la calle, se prueba alrededor
    for dlat, dlon in ((0, 0), (d, 0), (-d, 0), (0, d), (0, -d)):
        if not catastro_disponible():
            return ""
        try:
            la = round(lat + dlat, 6); lo = round(lon + dlon, 6)
            root = ET.fromstring(re.sub(r' xmlns="[^"]+"', "", _catastro_coord_raw(la, lo), count=1))
            pc1 = next(root.iter("pc1"), None); pc2 = next(root.iter("pc2"), None)
            if pc1 is None or pc2 is None or not pc1.text or not pc2.text:
                continue
            cat = consultar_catastro(pc1.text.strip() + pc2.text.strip())
            cp = (cat or {}).get("cp", "")
            if str(cp).isdigit():
                return cp.zfill(5)
        except Exception:
            continue
    return ""

def encontrar_columnas_coord(df):
    """Columnas de latitud y longitud (nombres exactos, para no confundirlas con otras)."""
    import unicodedata as _u
    n = lambda t: _u.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower().strip()
    lat = next((c for c in df.columns if n(c) in ("latitud", "latitude", "lat")), None)
    lon = next((c for c in df.columns if n(c) in ("longitud", "longitude", "lon", "lng", "long")), None)
    return lat, lon


# ─── 1d. CATALUÑA: €/m² DE PISO POR MUNICIPIO (RealAdvisor, jul-nov 2026) ───────
# Se usa cuando el municipio no está en PRECIOS_BASE. Alquiler estimado = 0,5 % mensual del valor (≈6 % bruto).
RENT_MENSUAL_SOBRE_VALOR = 0.005
PRECIOS_CAT = {
    "Barcelona": 4561,
    "L'Hospitalet de Llobregat": 2828,
    "Badalona": 2520,
    "Terrassa": 2246,
    "Sabadell": 2373,
    "Mataró": 2515,
    "Santa Coloma de Gramenet": 2296,
    "Sant Cugat del Vallès": 5020,
    "Cornellà de Llobregat": 2879,
    "Sant Boi de Llobregat": 2760,
    "Rubí": 2333,
    "Manresa": 1402,
    "Castelldefels": 4288,
    "Viladecans": 2940,
    "Vilanova i la Geltrú": 2724,
    "El Prat de Llobregat": 3126,
    "Granollers": 2563,
    "Cerdanyola del Vallès": 2974,
    "Mollet del Vallès": 2363,
    "Esplugues de Llobregat": 3726,
    "Vic": 2586,
    "Sant Feliu de Llobregat": 3208,
    "Gavà": 3019,
    "Vilafranca del Penedès": 2258,
    "Igualada": 2059,
    "Ripollet": 2460,
    "Sant Adrià de Besòs": 2942,
    "Montcada i Reixac": 2322,
    "Barberà del Vallès": 2709,
    "Sant Joan Despí": 3596,
    "Sant Pere de Ribes": 2664,
    "Sitges": 5102,
    "Premià de Mar": 3007,
    "Sant Vicenç dels Horts": 2441,
    "Martorell": 2050,
    "Pineda de Mar": 2335,
    "Sant Andreu de la Barca": 2435,
    "Santa Perpètua de Mogoda": 2287,
    "Molins de Rei": 3291,
    "Castellar del Vallès": 2321,
    "Olesa de Montserrat": 2321,
    "El Masnou": 3847,
    "Esparreguera": 2234,
    "Vilassar de Mar": 4038,
    "Sant Quirze del Vallès": 2972,
    "Manlleu": 1381,
    "Les Franqueses del Vallès": 2271,
    "Parets del Vallès": 2630,
    "Malgrat de Mar": 2093,
    "Sant Celoni": 2053,
    "Cardedeu": 2923,
    "Calella": 2479,
    "Caldes de Montbui": 2932,
    "Sant Just Desvern": 4638,
    "Tordera": 1706,
    "Canovelles": 1837,
    "Montornès del Vallès": 2315,
    "La Garriga": 2725,
    "Berga": 1075,
    "Arenys de Mar": 3007,
    "Piera": 1684,
    "Lliçà d'Amunt": 2210,
    "Vallirana": 2441,
    "Cubelles": 2792,
    "Corbera de Llobregat": 2278,
    "Palau-solità i Plegamans": 2479,
    "Canet de Mar": 2570,
    "Torelló": 1565,
    "La Llagosta": 2347,
    "Sant Sadurní d'Anoia": 2096,
    "Badia del Vallès": 1894,
    "Vilanova del Camí": 1642,
    "Castellbisbal": 2348,
    "Abrera": 2959,
    "Argentona": 2903,
    "Girona": 2687,
    "Figueres": 1560,
    "Blanes": 2072,
    "Lloret de Mar": 2518,
    "Olot": 1815,
    "Salt": 1302,
    "Palafrugell": 2082,
    "Sant Feliu de Guíxols": 2688,
    "Banyoles": 2145,
    "Roses": 2994,
    "Palamós": 3003,
    "Santa Coloma de Farners": 1468,
    "Torroella de Montgrí": 2596,
    "Calonge i Sant Antoni": 3526,
    "Castelló d'Empúries": 2890,
    "La Bisbal d'Empordà": 1523,
    "Ripoll": 1337,
    "Castell-Platja d'Aro": 3878,
    "L'Escala": 3192,
    "Cassà de la Selva": 1685,
    "Puigcerdà": 3193,
    "Llagostera": 1889,
    "Vidreres": 1656,
    "Caldes de Malavella": 2007,
    "Maçanet de la Selva": 1523,
    "Arbúcies": 1287,
    "Sils": 1794,
    "Tossa de Mar": 2880,
    "Sant Hilari Sacalm": 1150,
    "Vilafant": 1478,
    "Anglès": 1376,
    "Celrà": 2239,
    "Santa Cristina d'Aro": 2085,
    "Sarrià de Ter": 2095,
    "Bescanó": 2562,
    "Llançà": 3032,
    "Porqueres": 2315,
    "Hostalric": 1711,
    "Riells i Viabrea": 1755,
    "Begur": 4426,
    "Sant Gregori": 2830,
    "Breda": 1450,
    "Quart": 2369,
    "Sant Julià de Ramis": 1918,
    "La Jonquera": 1096,
    "Sant Joan de les Abadesses": 1638,
    "Vilobí d'Onyar": 1767,
    "Campdevànol": 1539,
    "Sant Joan les Fonts": 1646,
    "Cadaqués": 6072,
    "Vilablareix": 3149,
    "Fornells de la Selva": 2906,
    "Besalú": 1489,
    "Pals": 3665,
    "Camprodon": 2799,
    "Amer": 1211,
    "Riudarenes": 1613,
    "Riudellots de la Selva": 2458,
    "Sant Pere Pescador": 1779,
    "Peralada": 2049,
    "Ribes de Freser": 1871,
    "Bordils": 1857,
    "Les Planes d'Hostoles": 1266,
    "Alp": 2842,
    "Palau-saverdera": 2529,
    "Tarragona": 1958,
    "Reus": 1642,
    "El Vendrell": 1941,
    "Tortosa": 973,
    "Cambrils": 2744,
    "Salou": 2684,
    "Calafell": 2518,
    "Valls": 1267,
    "Vila-seca": 2185,
    "Amposta": 1178,
    "Torredembarra": 2096,
    "Sant Carles de la Ràpita": 1554,
    "Cunit": 2507,
    "Mont-roig del Camp": 2110,
    "Deltebre": 1113,
    "Alcanar": 1741,
    "L'Arboç": 1386,
    "Roquetes": 1134,
    "Montblanc": 1417,
    "L'Ametlla de Mar": 2029,
    "Riudoms": 1656,
    "Constantí": 1173,
    "Roda de Berà": 2280,
    "La Selva del Camp": 1800,
    "La Canonja": 1445,
    "Altafulla": 3474,
    "Alcover": 1420,
    "Creixell": 2256,
    "L'Ampolla": 2295,
    "Flix": 659,
    "Lleida": 1611,
    "Tàrrega": 1262,
    "Balaguer": 891,
    "Mollerussa": 1100,
    "La Seu d'Urgell": 2555,
    "Alcarràs": 1265,
    "Cervera": 1054,
    "Solsona": 1562,
    "Guissona": 1326,
    "Almacelles": 1248,
    "Alpicat": 1668,
    "Les Borges Blanques": 1376,
    "Tremp": 1166,
    "Vielha e Mijaran": 3840,
    "Agramunt": 942,
    "Bellpuig": 1181,
    "Torrefarrera": 1461,
    "Sort": 1858,
    "Bellver de Cerdanya": 3577,
    "El Pont de Suert": 1608,
    # ── añadidos (RealAdvisor, pisos €/m², búsqueda dic-2026) ──
    "Llinars del Vallès": 2390,
    "L'Ametlla del Vallès": 2689,
    "Sant Antoni de Vilamajor": 2590,
    "La Roca del Vallès": 2795,
    "Montgat": 4246,
    "Torrelles de Llobregat": 2298,
    "Cervelló": 2157,
    "Collbató": 1950,
    "Sentmenat": 2153,
    "Sant Esteve Sesrovires": 2415,
    "Sant Esteve de Palautordera": 2436,
    "Vilanova del Vallès": 1986,
    "Santa Coloma de Cervelló": 2481,
    "La Palma de Cervelló": 2558,
    "Torrelles de Foix": 966,
    "Sant Climent de Llobregat": 2989,
}

import unicodedata
def _norm_mun(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r",\s*(el|la|els|les|los|las|l')\s*$", r" (\1)", t)      # "hospitalet de llobregat, l'" -> "... (l')"
    t = re.sub(r"[^a-z0-9()]+", " ", t).strip()
    m = re.match(r"^(.*?)\s*\(\s*(el|la|els|les|los|las|l)\s*\)$", t)   # "vendrell (el)" -> "el vendrell"
    if m:
        t = m.group(2) + " " + m.group(1)
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    t = re.sub(r"^(el|la|els|les|los|las|l) ", "", t)                    # sin artículo inicial
    for a, b in (("hospitalet de llobregat", "l hospitalet de llobregat"), ("gerona", "girona"), ("lerida", "lleida"),
                 ("vich", "vic"), ("villafranca del penedes", "vilafranca del penedes"), ("villanueva y geltru", "vilanova i la geltru"),
                 ("vilanova y la geltru", "vilanova i la geltru"), ("san cugat del valles", "sant cugat del valles"),
                 ("santa coloma de gramanet", "santa coloma de gramenet")):
        if t == a: t = b
    return t

_PRECIOS_CAT_NORM = {_norm_mun(k): v for k, v in PRECIOS_CAT.items()}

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
    "adjudicada_cesion_remate":      100,
    "lanzamiento":                    90,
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
    "adjudicada_cesion_remate":      "🏁 Adjudicada / cesión de remate",
    "lanzamiento":                   "🚪 Lanzamiento solicitado/señalado",
    "sin_demanda":                   "⛔ No judicializado",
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


def cp_no_coincide(cp, municipio):
    """True si el CP es de Cataluña, está en el INE y ninguno de sus municipios coincide con el indicado."""
    lst = CP_MUNICIPIOS_CAT.get(cp)
    if not lst or not municipio:
        return False
    m = _norm_mun(municipio)
    nombres = [_norm_mun(x) for x in lst]
    return not any(m == x or m in x or x in m for x in nombres)

def obtener_precios_mercado(poblacion, tipo, superficie, precios_usuario=None, cp=None):
    fuente = precios_usuario if precios_usuario else PRECIOS_BASE
    base = fuente.get(poblacion, None)
    n = _norm_mun(poblacion)
    if base is None:   # coincidencia exacta sin tildes, mayúsculas ni apóstrofos
        for k, v in fuente.items():
            if _norm_mun(k) == n:
                base = v
                break
    cat_municipal = False
    if base is None and not precios_usuario:   # tabla de Cataluña
        pv = _PRECIOS_CAT_NORM.get(n)
        if pv:
            base = {"venta": pv, "alquiler": round(pv * RENT_MENSUAL_SOBRE_VALOR, 2)}
            cat_municipal = True
    if base is None:   # último recurso: nombre parcial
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
        cat_municipal = False
    elif _p in FACTOR_SIN_CP and not precios_usuario:
        f = FACTOR_SIN_CP[_p]
        base = {"venta": base["venta"] * f, "alquiler": round(base["alquiler"] * f, 2), "_cp": False, "_f": f}
    if tipo == "PISO":
        return {"venta": base["venta"], "alquiler": base["alquiler"], "_cp": base.get("_cp", False), "_f": base.get("_f"), "_cat": cat_municipal}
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

_VULN_NORM = {}

def obtener_riesgo(municipio, direccion, codigo_postal, vuln_dict):
    mun_up = municipio.upper().strip()
    barrio, origen_barrio = extraer_barrio(direccion, codigo_postal)
    porc = vuln_dict.get(mun_up, None)
    if porc is None and vuln_dict:
        k = id(vuln_dict)
        if k not in _VULN_NORM:
            _VULN_NORM[k] = {_norm_mun(n): v for n, v in vuln_dict.items()}
        porc = _VULN_NORM[k].get(_norm_mun(municipio))

    if porc is None:
        return "REVISAR", -0.25, "⚠️ Municipio fuera del Atlas de Vulnerabilidad (solo cubre municipios grandes) — valorar la zona manualmente", 10.0, "DEFAULT", barrio, origen_barrio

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
def detectar_cdr(df):
    """Cesión de remate (p. ej. Hipoges 'Valoración CdR'): se compra la finca ya adjudicada, no la deuda."""
    for c in df.columns:
        if "cdr" in str(c).lower() or "cesión de remate" in str(c).lower() or "cesion de remate" in str(c).lower():
            return True
    for c in df.columns:
        if df[c].dtype == object and str(c).lower() in ("tipo", "tipo de inversión", "tipo de inversion", "tipo listado", "operación", "operacion"):
            if df[c].astype(str).str.lower().str.contains("cesión de remate|cesion de remate").any():
                return True
    return False

AVISO_CDR = ("Cesión de remate: la aprueba el juzgado; gastos de venta, cancelación de cargas, IBI y comunidad a cargo "
             "del comprador; las cargas existentes se mantienen; ocupación normalmente desconocida (sin visitas). "
             "Pedir al fondo nota de adjudicación, cargas y estado de ocupación antes de ofertar")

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
    col_lat, col_lon = encontrar_columnas_coord(df)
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
    iniciar_catastro()
    _bar = st.progress(0.0, text="Analizando…"); _n = max(len(df), 1)
    for _i, (_, row) in enumerate(df.iterrows()):
        if _i % 5 == 0: _bar.progress(min(_i / _n, 1.0), text=f"Analizando fila {_i} de {_n}")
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

            if USAR_CATASTRO and (not cp or cp == "nan") and col_lat and col_lon:
                cp_c = cp_desde_coordenadas(row.get(col_lat), row.get(col_lon))
                if cp_c and not cp_no_coincide(cp_c, municipio):
                    cp = cp_c
                    aviso_cat = (aviso_cat + " " if aviso_cat else "") + "ℹ️ CP obtenido por coordenadas (aproximado)"

            if cp and cp_no_coincide(cp, municipio):
                aviso_cat = (aviso_cat + " " if aviso_cat else "") + f"ℹ️ El CP {cp} no corresponde a {municipio} según INE ({', '.join(CP_MUNICIPIOS_CAT[cp][:2])}): verificar"

            tipo = obtener_tipo_inmueble(superficie)
            # Si la dirección trae planta/puerta/escalera con valor, es un piso aunque supere 150 m²
            if re.search(r"(?i)\b(plt|pta|esc)\s*:\s*(?!(?:plt|pta|esc)\b)[\w-]", str(direccion)):
                tipo = "PISO"
            if tipo_filtro == "Solo pisos" and tipo != "PISO": continue
            if tipo_filtro == "Solo casas" and tipo != "CASA": continue

            if superficie > 150 and tipo == "PISO":
                aviso_cat = (aviso_cat + " " if aviso_cat else "") + "ℹ️ Piso de más de 150 m²: confirmar superficie"
            precio_oferta  = calcular_precio_ofertado(precio_orig)
            descuento_pct  = round(calcular_descuento(precio_orig) * 100, 1)

            mercado = obtener_precios_mercado(municipio, tipo, superficie, precios_usuario, cp)
            if mercado is None:
                # Sin datos de municipio — usar precio original como referencia
                mercado = {"venta": precio_orig / superficie if superficie > 0 else 2000,
                           "alquiler": 10.0}
                origen_precio = "⚠️ Estimado"
            else:
                origen_precio = "✅ Base datos (CP)" if mercado.get("_cp") else ("✅ Municipio Cataluña (RealAdvisor 2026; alquiler estimado)" if mercado.get("_cat") else "✅ Base datos")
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

            # ── Estado del análisis ──
            sin_precio = (origen_precio == "⚠️ Estimado")
            revisar = ("no vivienda" in aviso_cat) or ("Superficie Catastro" in aviso_cat)
            if sin_precio:
                estado = "SIN PRECIO DE MERCADO"
                recomendacion = "⚠️ Sin precio de mercado para este municipio: ROI no calculable. " + recomendacion
                score = 0.0
            elif revisar:
                estado = "REVISAR (Catastro)"
                recomendacion = "⚠️ Catastro no cuadra con el Excel: revisar antes de ofertar. " + recomendacion
                score = min(score, 30.0)
            elif "no corresponde a" in aviso_cat:
                estado = "REVISAR (CP/municipio)"
                recomendacion = "⚠️ El código postal no es del municipio indicado: puede estar mal el CP o el municipio, y el precio de mercado cambiaría. " + recomendacion
                score = min(score, 50.0)
            elif precio_mercado_total and precio_orig / precio_mercado_total < 0.40:
                estado = "REVISAR (precio anómalo)"
                recomendacion = ("⚠️ Precio de venta inferior al 40 % del mercado: verificar si es nuda propiedad, cuota parcial, "
                                 "cargas, garaje/trastero o error del Excel antes de ofertar. " + recomendacion)
                aviso_cat = (aviso_cat + " " if aviso_cat else "") + "⚠️ Precio < 40 % del valor de mercado"
                score = min(score, 50.0)
            else:
                estado = "OK"
            nan = float("nan")
            sin_cifras = sin_precio or estado == "REVISAR (Catastro)"   # sin ROI cuando Catastro no cuadra

            meses_desahucio = COSTE_DESAHUCIO.get(nivel_riesgo, {}).get("meses", 14) if incluir_desahucio else 0
            dir_corta = direccion
            url_catastro = link_catastro(ref_cat)

            resultados.append({
                "Score OKUPRO": score,
                "ID": id_inmueble,
                "Ref. Catastral": ref_cat,
                "🔗 Catastro": url_catastro,
                "Municipio": municipio,
                "Dirección": dir_corta,
                "Barrio": ("Sin identificar" if barrio == "default" else barrio),
                "Tipo": tipo,
                "Superficie (m²)": superficie,
                "Precio original (€)": precio_orig,
                "Descuento %": descuento_pct,
                "Precio oferta (€)": round(precio_oferta, 0),
                "Precio mercado (€)": round(precio_mercado_total, 0),
                "Origen precio": origen_precio,
                "Estado análisis": estado,
                "Aviso Catastro": aviso_cat,
                "CP": _cp_txt(cp),
                "ROI Flip (%)": nan if sin_cifras else round(roi_flip * 100, 1),
                "Rent. bruta (%)": nan if sin_cifras else round(rent_bruta * 100, 1),
                "Cashflow mensual (€)": nan if sin_cifras else cf["cashflow_mensual"],
                "Rent. neta (%)": nan if sin_cifras else cf["rentabilidad_neta"],
                "Payback (años)": nan if sin_cifras else cf["payback_anios"],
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

    _bar.empty(); aviso_catastro_agotado()
    df_res = pd.DataFrame(resultados)
    if len(df_res) > 0:
        df_res = df_res.sort_values("Score OKUPRO", ascending=False).reset_index(drop=True)
    return df_res

# ─── 9. PROCESADO NPL ─────────────────────────────────────────────────────────
# ─── NPL formato Aliseda (una fila por préstamo, sin fase judicial ni catastro) ───
def detectar_npl_aliseda(df):
    return (encontrar_columna(df, ["deuda aprox"]) is not None
            and (encontrar_columna(df, ["ref. préstamo", "ref. prestamo"]) is not None
                 or encontrar_columna(df, ["tipología garantía", "tipologia garantia"]) is not None))


def adaptar_npl_aliseda(df):
    """Convierte el formato Aliseda al esquema de NPL que entiende procesar_npl.
    Las filas con solo precio de venta (Sareb) llevan una deuda imputada y se marcan en '_solo_precio'."""
    def col(*n):
        c = encontrar_columna(df, list(n))
        return df[c] if c else pd.Series([float("nan")] * len(df), index=df.index)
    deuda = pd.to_numeric(col("deuda aprox"), errors="coerce")
    precio = pd.to_numeric(col("precio (", "precio"), errors="coerce")
    tas = pd.to_numeric(col("valor tasación", "valor tasacion"), errors="coerce")
    sup = pd.to_numeric(col("m² construidos", "m2 construidos", "construidos"), errors="coerce")
    sub = col("subtipo").astype(str).str.lower()
    resid = sub.str.contains("piso|chalet|casa|vivienda|apart|dúplex|duplex|estudio", regex=True)
    solo_precio = deuda.isna() & precio.notna() & (precio > 0)
    ref_al = col("ref. aliseda", "ref aliseda").astype(str)
    out = pd.DataFrame({
        "dossier_id": ref_al.where(ref_al != "nan", col("ref. préstamo", "ref. prestamo").astype(str)),
        "real_estate_id": ref_al,
        "reference_code": col("ref. préstamo", "ref. prestamo").astype(str),
        "portfolio": col("cartera").astype(str),
        "provinc": col("provincia").astype(str),
        "city": col("municipio").astype(str),
        "address": col("dirección", "direccion").astype(str),
        "Property Type ADJ": resid.map({True: "Residential", False: "Other"}),
        "sqm_covered": sup,
        "cutoff_opb": deuda,
        "internal_appraisal_value": tas,
        "claim": 0.0,
        "auction_base": float("nan"),
        "legalphase": "",
        "Ref. Catastral": "",
        "Latitud": pd.to_numeric(col("latitud"), errors="coerce"),
        "Longitud": pd.to_numeric(col("longitud"), errors="coerce"),
        "_solo_precio": solo_precio,
        "_precio_venta": precio,
        "_n_gar": pd.to_numeric(col("nº garantías", "n garantías", "garantías"), errors="coerce"),
    }, index=df.index)
    return out


# ─── NPL formato Anticipa (UF / OB / Lien / Tasación Subasta) ───
def detectar_npl_anticipa(df):
    return (encontrar_columna(df, ["collateral id"]) is not None
            and encontrar_columna(df, ["importe reclamado"]) is not None
            and encontrar_columna(df, ["referencia catastral"]) is not None)


def _fase_anticipa(t):
    import unicodedata as _u
    if t is None or (isinstance(t, float) and t != t):
        return "sin_demanda"
    x = _u.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower().strip(" *")
    reglas = [
        (("adjudicacion", "cesion remate", "cesion de remate"), "adjudicada_cesion_remate"),
        (("lanzamiento",), "lanzamiento"),
        (("subasta electronica convocada", "subasta convocada"), "subasta_convocatoria"),
        (("subasta solicitada", "plazo para subasta"), "subasta_notificacion_edicto"),
        (("modelo 791", "tasa subasta"), "subasta_pago_tasa"),
        (("sentencia",), "vista_celebrada"),
        (("vista", "audiencia previa"), "vista"),
        (("demanda aceptada", "certificacion registral"), "admision_demanda"),
        (("demanda presentada", "demanda enviada", "asignacion procedimiento", "contestacion"), "presentacion_demanda"),
    ]
    for claves, fase in reglas:
        if any(k in x for k in claves):
            return fase
    return "preparacion_doc"


def adaptar_npl_anticipa(df):
    """Convierte el export de Anticipa al esquema de NPL de procesar_npl (una fila por garantía; préstamo = UF)."""
    def col(*n):
        c = encontrar_columna(df, list(n))
        return df[c] if c else pd.Series([float("nan")] * len(df), index=df.index)
    tipo = col("tipo inmueble").astype(str).str.upper()
    resid = tipo.str.contains("VIVIENDA|VIVENDA|CASA|PISO", regex=True)
    prov_map = {"GERONA": "Girona", "LERIDA": "Lleida"}
    prov = col("provincia").map(lambda p: "" if pd.isna(p) else prov_map.get(str(p).upper(), str(p).title()))
    cp = col("código postal", "codigo postal").map(lambda v: "" if pd.isna(v) else str(int(float(v))).zfill(5))
    tas = pd.to_numeric(col("tasación subasta", "tasacion subasta"), errors="coerce")
    import unicodedata as _u
    _n = lambda t: _u.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower().strip()
    _c_fase = next((c for c in df.columns if _n(c) == "ultima fase calculada"), None)   # no la columna 'Código Última Fase'
    fase_raw = df[_c_fase] if _c_fase else pd.Series([float("nan")] * len(df), index=df.index)
    fase = fase_raw.map(_fase_anticipa)
    jud = pd.to_numeric(col("¿judicializado?", "judicializado"), errors="coerce")
    fase = fase.where(~((jud == 0) & fase_raw.isna()), "sin_demanda")
    uf = col("uf").astype(str)
    return pd.DataFrame({
        "dossier_id": uf.where(uf != "nan", col("ccc14").astype(str)),
        "real_estate_id": col("collateral id").astype(str),
        "reference_code": col("ccc14").astype(str),
        "portfolio": col("portfolio").astype(str),
        "provinc": prov,
        "city": col("municipio").astype(str),
        "address": col("dirección completa", "direccion completa").astype(str),
        "Código postal": cp,
        "Property Type ADJ": resid.map({True: "Residential", False: "Other"}),
        "tipo_inmueble_servicer": tipo,
        "sqm_covered": float("nan"),
        "cutoff_opb": pd.to_numeric(col("ob"), errors="coerce"),
        "internal_appraisal_value": tas,
        "claim": pd.to_numeric(col("importe reclamado"), errors="coerce"),
        "auction_base": tas,
        "legalphase": fase,
        "lien_rank": pd.to_numeric(col("lien"), errors="coerce"),
        "Ref. Catastral": col("referencia catastral").astype(str),
    }, index=df.index)


def procesar_npl(df, fondos_sel, fases_sel, min_score, max_ltv, tipo_filtro_npl,
                 provincias_sel=None, desc_objetivo=0.50, adj_esperada=0.75, costes=None):
    """
    NPL / compra de deuda. Una fila por PRÉSTAMO (dossier): se suman sus garantías, se valoran a mercado
    (m² del fondo o del Catastro × €/m² por CP/municipio) y se compara el precio objetivo
    (deuda × (1 - descuento objetivo)) con el valor de mercado de las garantías.
    """
    col_id      = encontrar_columna(df, ["dossier_id", "dossier", "id"])
    col_real    = encontrar_columna(df, ["real_estate_id"])
    col_ref_cod = encontrar_columna(df, ["reference_code", "cod_fondo", "codigo fondo"])
    col_fondo   = encontrar_columna(df, ["portfolio", "cartera", "fondo", "cartera detalle"])
    col_mun     = encontrar_columna(df, ["municipality", "municipio", "ciudad", "localidad", "city"])
    col_prov    = encontrar_columna(df, ["provinc", "province", "provincia"])
    col_dir     = encontrar_columna(df, ["address", "direccion", "domicilio", "calle"])
    col_tipo    = encontrar_columna(df, ["property type adj", "asset_type", "tipo_inmueble", "tipo inmueble", "tipo"])
    col_sup     = encontrar_columna(df, ["sqm_covered", "sqm", "surface", "superficie", "metros", "m2", "construidos"])
    col_deuda   = encontrar_columna(df, ["cutoff_opb", "deuda", "opb", "saldo"])
    col_tasacion= encontrar_columna(df, ["internal_appraisal_value", "hv_ownership", "tasacion", "valor tasacion", "appraisal"])
    col_reclam  = encontrar_columna(df, ["claim", "reclamacion", "importe reclamado"])
    col_subasta = encontrar_columna(df, ["auction_base", "base subasta", "valor subasta"])
    col_fase    = encontrar_columna(df, ["legalphase", "fase judicial", "fase", "legal phase"])
    col_fecha   = encontrar_columna(df, ["auction_date", "fecha subasta"])
    col_ref_cat = encontrar_columna(df, ["ref. catastral", "catastral", "referencia catastral"])
    col_estado  = encontrar_columna(df, ["estado gestion", "estado", "status"])
    col_cp_npl  = encontrar_columna_cp(df)
    col_lat, col_lon = encontrar_columnas_coord(df)
    col_lien    = encontrar_columna(df, ["lien_rank"])

    missing = []
    if not col_deuda:    missing.append("deuda (cutoff_opb)")
    if not col_tasacion: missing.append("tasación (internal_appraisal_value)")
    if missing:
        st.error(f"❌ Columnas NPL no encontradas: {', '.join(missing)}")
        return pd.DataFrame()

    def _num(v):
        try:
            x = float(v)
            return x if x == x else 0.0
        except Exception:
            return 0.0

    # ── Filtros a nivel de fila ──
    d = df.copy()
    if fondos_sel and col_fondo:
        d = d[d[col_fondo].astype(str).isin(fondos_sel)]
    if provincias_sel and col_prov:
        d = d[d[col_prov].astype(str).isin(provincias_sel)]
    if fases_sel and col_fase:
        d = d[d[col_fase].astype(str).str.strip().str.lower().isin([f.strip().lower() for f in fases_sel])]

    # Presupuesto de consultas al Catastro (solo para garantías residenciales sin m² en el Excel)
    es_res = lambda r: (not col_tipo) or ("RESID" in str(r.get(col_tipo, "")).upper()) or ("VIVIEND" in str(r.get(col_tipo, "")).upper())
    n_catastro_previstas = 0
    if USAR_CATASTRO:
        for _, r in d.iterrows():
            if not es_res(r):
                continue
            if col_ref_cat and _num(r.get(col_sup)) <= 0 and len(str(r.get(col_ref_cat, "")).strip()) >= 14:
                n_catastro_previstas += 1
            elif col_lat and col_lon and pd.notna(r.get(col_lat)) and not (col_cp_npl and str(r.get(col_cp_npl, "")).strip() not in ("", "nan")):
                n_catastro_previstas += 1
    usar_cat = USAR_CATASTRO and n_catastro_previstas <= 2500
    if USAR_CATASTRO and not usar_cat:
        st.warning(f"⚠️ {n_catastro_previstas:,} garantías necesitarían consulta al Catastro: elige una provincia "
                f"(p. ej. Barcelona) para valorarlas a mercado. Mientras tanto se usa la tasación del fondo.")

    grupos = d.groupby(col_id, sort=False) if col_id else [(i, d.iloc[[k]]) for k, i in enumerate(d.index)]
    resultados = []
    n_sin_tasacion = 0
    iniciar_catastro()
    _bar = st.progress(0.0, text="Analizando…"); _n = max(d[col_id].nunique() if col_id else len(d), 1)

    for _i, (dossier, g) in enumerate(grupos):
        if _i % 5 == 0: _bar.progress(min(_i / _n, 1.0), text=f"Analizando préstamo {_i} de {_n}")
        try:
            first = g.iloc[0]
            deuda = _num(first.get(col_deuda))
            solo = bool(first.get("_solo_precio", False)) if "_solo_precio" in g.columns else False
            if solo:                                        # Sareb: solo se informa el precio de venta del crédito
                p_v = _num(first.get("_precio_venta"))
                deuda = p_v / (1 - desc_objetivo) if desc_objetivo < 1 else p_v
            sin_deuda = deuda <= 0                          # p. ej. ficha web de Hipoges: sin deuda ni tasación
            if sin_deuda:
                deuda = 0.0
            if col_real:
                g = g.drop_duplicates(subset=[col_real])
            n_gar = len(g)

            tasacion_tot = 0.0; base_tot = 0.0; valor_ref = 0.0; mercado_tot = 0.0
            n_val = 0; sup_tot = 0.0; avisos = []
            hay_residencial = False
            provs, muns, fechas = [], [], []
            tipos = set()
            for _, r in g.iterrows():
                tas_i = _num(r.get(col_tasacion)); base_i = _num(r.get(col_subasta))
                tasacion_tot += tas_i; base_tot += base_i
                tipo_i = str(r.get(col_tipo, "")).strip() if col_tipo else ""
                tipos.add(tipo_i)
                mun_i = str(r.get(col_mun, "")).strip() if col_mun else ""
                provs.append(str(r.get(col_prov, "")).strip() if col_prov else "")
                muns.append(mun_i)
                f_i = pd.to_datetime(r.get(col_fecha), errors="coerce") if col_fecha else pd.NaT
                if pd.notna(f_i) and f_i.year > 2000: fechas.append(f_i)

                val_i = None
                if es_res(r):
                    hay_residencial = True
                    sup_i = _num(r.get(col_sup)); cp_i = ""
                    if col_cp_npl:
                        _c = str(r.get(col_cp_npl, "")).strip()
                        if _c.endswith(".0"): _c = _c[:-2]
                        cp_i = _c.zfill(5) if _c.isdigit() else ""
                    ref_i = str(r.get(col_ref_cat, "")).strip() if col_ref_cat else ""
                    if usar_cat and not cp_i and col_lat and col_lon:
                        _cc = cp_desde_coordenadas(r.get(col_lat), r.get(col_lon))
                        if _cc and not cp_no_coincide(_cc, mun_i):
                            cp_i = _cc
                            if not mun_i and CP_MUNICIPIOS_CAT.get(_cc):
                                mun_i = CP_MUNICIPIOS_CAT[_cc][0]; muns[-1] = mun_i
                    if usar_cat and len(ref_i) >= 14:
                        cat = consultar_catastro(ref_i)
                        if cat:
                            uso = cat["uso"].upper()
                            if uso and "RESIDENCIAL" not in uso and "VIVIENDA" not in uso:
                                avisos.append(f"Catastro: uso {cat['uso']}")
                                sup_i = 0
                            else:
                                if sup_i <= 0 and cat["superficie"]: sup_i = float(cat["superficie"])
                                cp_i = cp_i or cat.get("cp", "") or ""
                    if sup_i > 0 and mun_i:
                        t_i = obtener_tipo_inmueble(sup_i)
                        m = obtener_precios_mercado(mun_i, t_i, sup_i, precios_usuario, cp_i or None)
                        if m is not None:
                            val_i = sup_i * m["venta"]; sup_tot += sup_i
                if val_i is not None:
                    mercado_tot += val_i; valor_ref += val_i; n_val += 1
                else:
                    valor_ref += tas_i

            if tasacion_tot <= 0 and valor_ref <= 0:
                n_sin_tasacion += 1
                resultados.append({
                    "Score NPL": 0.0, "ID Dossier": str(dossier),
                    "Código Fondo": str(first.get(col_ref_cod, "")) if col_ref_cod else "",
                    "Fondo/Cartera": str(first.get(col_fondo, "")) if col_fondo else "",
                    "Provincia": ", ".join(sorted({x for x in provs if x and x != "nan"})),
                    "Municipio": ", ".join(sorted({x for x in muns if x and x != "nan"})),
                    "Dirección": str(first.get(col_dir, "")) if col_dir else "",
                    "Tipo activo": ", ".join(sorted(t for t in tipos if t and t != "nan")) or "Desconocido",
                    "Nº garantías": n_gar, "Deuda OPB (€)": round(deuda, 0) if deuda > 0 else float("nan"),
                    "Fuente del valor": "Sin valor de referencia",
                    "Aviso": ("No residencial (nave, local, suelo, edificio…): OKUPRO compara viviendas con el mercado; este activo no se valora."
                              if tipos and all(t in ("Other", "nan", "") for t in tipos) else
                              "Sin m² ni tasación: no se puede comparar con el mercado. Pedir superficie o tasación al servicer."),
                    "Recom. fase": "ℹ️ Sin datos para valorar", "_solo": True, "_sd": True})
                continue
            if valor_ref <= 0:
                valor_ref = tasacion_tot

            # Cargas: una hipoteca anterior (senior) se come el valor antes de cobrar nosotros
            col_senior = encontrar_columna(df, ["senior_claim"])
            col_post   = encontrar_columna(df, ["suma_cargas_post_jr_lien"])
            senior = max((_num(x) for x in g[col_senior]), default=0) if col_senior else 0
            post   = max((_num(x) for x in g[col_post]), default=0) if col_post else 0
            if senior > 0:
                avisos.append(f"Carga anterior (senior) {senior:,.0f} € descontada del valor")
                valor_ref = max(valor_ref - senior, valor_ref * 0.01)
            if post > 0:
                avisos.append(f"Cargas posteriores {post:,.0f} €")
            if deuda > 0 and deuda / valor_ref < 0.10:
                avisos.append("Deuda < 10 % del valor: posible rango posterior, verificar cargas anteriores")

            fondo = str(first.get(col_fondo, "")) if col_fondo else ""
            fase = str(first.get(col_fase, "")).strip().lower() if col_fase else ""
            tipo_act = ", ".join(sorted(t for t in tipos if t and t != "nan")) or "Desconocido"
            tipo_up = tipo_act.upper()
            if tipo_filtro_npl == "Solo pisos" and not any(x in tipo_up for x in ["PISO", "APART", "ESTUDIO", "FLAT", "RESID"]): continue
            if tipo_filtro_npl == "Solo casas" and not any(x in tipo_up for x in ["CASA", "CHALET", "UNIFAM", "VILLA"]): continue

            ltv_real = round(deuda / valor_ref * 100, 1) if valor_ref > 0 else 999
            if max_ltv < 100 and ltv_real > max_ltv and not solo and not sin_deuda:
                continue

            precio_obj = deuda * (1 - desc_objetivo)
            if sin_deuda:
                precio_obj = valor_ref * 0.70                 # referencia: sin deuda no hay descuento sobre deuda
                avisos.append("Deuda no informada: el precio objetivo es solo una referencia (70 % del valor de mercado). "
                              "Pedir la deuda al servicer para calcular el descuento real")
            desc_real = round((valor_ref - precio_obj) / valor_ref * 100, 1) if valor_ref > 0 else 0
            margen = round((valor_ref / precio_obj - 1) * 100, 1) if precio_obj > 0 else 0

            # ── Método de análisis de NPL: adjudicación esperada, cobro, coste efectivo y riesgo de subasta desierta ──
            adj_esp = valor_ref * adj_esperada                         # el remate suele cerrar en torno al 75 % del valor real
            cobro_esp = min(deuda, adj_esp)                           # lo que cobra el acreedor si gana un tercero
            rent_fin = round((cobro_esp - precio_obj) / precio_obj * 100, 1) if precio_obj > 0 else 0
            coste_viv = precio_obj + max(0.0, adj_esp - deuda)        # puja hasta la deuda sin pagar más que el precio del crédito
            desc_viv = round((1 - coste_viv / valor_ref) * 100, 1) if valor_ref > 0 else 0
            capital_desierta = round(max(0.0, 0.5 * base_tot - precio_obj), 0) if base_tot > 0 else float("nan")
            segundo_rango = (bool(col_lien) and any(_num(x) >= 2 for x in g[col_lien])) or senior > 0
            if segundo_rango:
                avisos.append("Segunda hipoteca: cobra después de la primera; confirmar con el inversor si le interesa y verificar la deuda anterior")
            _info_lien = bool(col_lien) or bool(col_senior)
            txt_2h = "SÍ" if segundo_rango else ("NO" if _info_lien else "No informado")
            if deuda > valor_ref:
                avisos.append("Deuda superior al valor: alto riesgo de subasta desierta (el acreedor tendría que adjudicarse el inmueble)")
            if base_tot > 0:
                if adj_esp < 0.70 * base_tot:
                    avisos.append("Adjudicación esperada < 70 % del tipo de subasta: no quedaría firme, riesgo de desierta")
                if capital_desierta > 0:
                    avisos.append(f"Si queda desierta: ~{capital_desierta:,.0f} € extra para adjudicarse (50 % del tipo); confirmar con abogado")
            else:
                avisos.append("Tipo de subasta desconocido: pedirlo antes de ofertar")
            # Operación completa (adjudicar, reformar y vender): costes que fija el inversor, por defecto a 0
            c = costes or {}
            venta_neta = valor_ref * (1 - c.get("haircut", 0))
            coste_total = (precio_obj + c.get("cargas", 0) + c.get("legales", 0) * deuda
                           + c.get("itp", 0) * adj_esp + c.get("reforma", 0) * n_gar)
            roi_oper = round((venta_neta - coste_total) / coste_total * 100, 1) if coste_total > 0 else float("nan")
            meses = max(c.get("meses", 24), 1)
            tir = round(((venta_neta / coste_total) ** (12 / meses) - 1) * 100, 1) if coste_total > 0 and venta_neta > 0 else float("nan")
            fin_ok = rent_fin >= 25; viv_ok = desc_viv >= 25
            encaje = "💶🏠 Ambos" if (fin_ok and viv_ok) else ("💶 Financiero" if fin_ok else ("🏠 Inmobiliario" if viv_ok else "—"))

            if ltv_real <= 60:    nivel_ltv = "🟢 Óptimo"
            elif ltv_real <= 80:  nivel_ltv = "🟡 Moderado"
            elif ltv_real <= 100: nivel_ltv = "🟠 Elevado"
            else:                 nivel_ltv = "🔴 Crítico"

            fase_legible = EMOJI_FASE.get(fase, fase.replace("_", " ").title() if fase else "Desconocida")
            _vencida = bool(fechas) and max(fechas) < pd.Timestamp.today().normalize()
            if _vencida and "subasta" in fase:
                fase_legible = "⏰ Subasta vencida (verificar estado)"
            if _vencida and "subasta" in fase:  recom_fase = "⏰ Fecha de subasta pasada: preguntar al servicer si sigue vigente"
            elif not fase:                      recom_fase = "ℹ️ Fase judicial no informada por el servicer"
            elif SCORE_FASE.get(fase, 0) >= 80: recom_fase = "⚡ ACTUAR URGENTE — Subasta próxima"
            elif SCORE_FASE.get(fase, 0) >= 60: recom_fase = "⚠️ Proceso avanzado — Monitorizar"
            elif SCORE_FASE.get(fase, 0) >= 30: recom_fase = "📋 Proceso en curso — Tiempo disponible"
            else:                               recom_fase = "🗂️ Fase inicial — Largo plazo"

            reclam = _num(first.get(col_reclam)) if col_reclam else 0
            score = calcular_score_npl(deuda, valor_ref, reclam, precio_obj, fase)
            if not solo and not sin_deuda:
                # desempate: el score base se satura en 100; se suma el descuento de la vivienda y se restan cargas/riesgo
                score = max(0.0, min(100.0, round(score * 0.85 + min(max(desc_viv, 0), 60) / 60 * 15
                                                  - (5 if post > 0 else 0) - (5 if deuda > valor_ref else 0), 1)))
            if solo:
                score = round(min(100.0, max(0.0, desc_real / 60 * 100)), 1)   # solo cuenta el descuento frente a mercado
                avisos.append("Solo precio de venta del crédito (deuda no informada): sin métricas financieras")
            subasta_vencida = bool(fechas) and max(fechas) < pd.Timestamp.today().normalize()
            if subasta_vencida:
                score = min(score, 50.0)          # fecha pasada: no es una oportunidad inmediata, hay que verificar el estado
            if n_val == 0 and not solo and not sin_deuda:
                avisos.append("ROI orientativo: el valor es la tasación del fondo, sin contrastar con el mercado")
            if sin_deuda:
                score = 0.0                                   # sin deuda no hay puntuación financiera; se ordena al final
            elif score < min_score:
                continue

            if n_val == 0:        fuente = "Tasación fondo (sin m² ni precio de zona)"
            elif n_val == n_gar:  fuente = "Mercado OKUPRO (todas las garantías)"
            else:                 fuente = f"Mixto: {n_val} de {n_gar} a mercado, resto tasación fondo"

            ref_cat = str(first.get(col_ref_cat, "")) if col_ref_cat else ""
            prov_txt = provs[0] if len(set(provs)) <= 1 else f"{provs[0]} (+{len(set(provs))-1})"
            mun_txt = muns[0] if len(set(muns)) <= 1 else f"{muns[0]} (+{len(set(muns))-1})"
            dir_txt = str(first.get(col_dir, "")) if col_dir else ""
            if n_gar > 1: dir_txt += f"  (+{n_gar-1} garantías)"
            fecha_txt = str(max(fechas).date()) if fechas else ""
            if fechas and max(fechas) < pd.Timestamp.today().normalize():
                fecha_txt += " (pasada)"
                avisos.append("Fecha de subasta pasada: verificar estado actual")

            resultados.append({
                "Score NPL": score,
                "ID Dossier": str(dossier),
                "Código Fondo": str(first.get(col_ref_cod, "")) if col_ref_cod else "",
                "Fondo/Cartera": fondo,
                "Ref. Catastral": ref_cat,
                "🔗 Catastro": link_catastro(ref_cat),
                "Provincia": prov_txt,
                "Municipio": mun_txt,
                "Dirección": dir_txt,
                "Tipo activo": tipo_act,
                "Nº garantías": n_gar,
                "Garantías a mercado": n_val,
                "Superficie (m²)": round(sup_tot, 1),
                "Deuda OPB (€)": round(deuda, 0),
                "Tasación fondo (€)": round(tasacion_tot, 0),
                "Valor mercado OKUPRO (€)": round(valor_ref, 0),
                "Fuente del valor": fuente,
                "Precio objetivo (€)": round(precio_obj, 0),
                "Margen vs mercado (%)": margen,
                "Adjudicación esperada (€)": round(adj_esp, 0),
                "Cobro esperado (€)": round(cobro_esp, 0),
                "Rentab. financiera (%)": rent_fin,
                "Coste efectivo vivienda (€)": round(coste_viv, 0),
                "Descuento vivienda vs mercado (%)": desc_viv,
                "Capital si queda desierta (€)": capital_desierta,
                "Coste total operación (€)": round(coste_total, 0),
                "ROI operación (%)": roi_oper,
                "TIR anual (%)": tir,
                "Encaje": encaje,
                "2ª hipoteca": txt_2h,
                "Tasación (€)": round(valor_ref, 0),
                "Reclamación (€)": round(reclam, 0),
                "Base subasta (€)": round(base_tot, 0),
                "LTV real (%)": ltv_real,
                "Nivel LTV": nivel_ltv,
                "Descuento s/tasación (%)": desc_real,
                "Precio/m² (€)": round(mercado_tot / sup_tot, 0) if sup_tot > 0 else 0,
                "Fase judicial": fase_legible,
                "Fecha subasta": fecha_txt,
                "Estado gestión": str(first.get(col_estado, "")) if col_estado else "",
                "Aviso": "; ".join(sorted(set(avisos))),
                "Recom. fase": recom_fase,
                "_solo": solo or sin_deuda,
                "_sd": sin_deuda,
            })
        except Exception:
            continue

    _bar.empty(); aviso_catastro_agotado()
    if n_sin_tasacion > 0:
        st.info(f"ℹ️ {n_sin_tasacion} préstamos no tienen m² ni tasación: aparecen al final sin valorar "
                f"(piden superficie o tasación al servicer).")

    df_res = pd.DataFrame(resultados)
    if len(df_res) > 0:
        m = df_res["_solo"]
        for c_ in ["Deuda OPB (€)", "LTV real (%)", "Cobro esperado (€)", "Rentab. financiera (%)",
                   "Coste efectivo vivienda (€)", "Descuento vivienda vs mercado (%)", "Capital si queda desierta (€)",
                   "Adjudicación esperada (€)"]:
            if c_ in df_res.columns:
                df_res.loc[m, c_] = float("nan")
        df_res.loc[m, "Nivel LTV"] = "—"
        df_res.loc[m, "Encaje"] = "—"
        sd = df_res["_sd"].fillna(False).astype(bool) if "_sd" in df_res.columns else m & False
        for c_ in ["Coste total operación (€)", "ROI operación (%)", "TIR anual (%)", "Margen vs mercado (%)",
                   "Descuento s/tasación (%)"]:
            if c_ in df_res.columns:
                df_res.loc[sd, c_] = float("nan")
        df_res = df_res.drop(columns=[c_ for c_ in ("_solo", "_sd") if c_ in df_res.columns])
        df_res = df_res.sort_values("Score NPL", ascending=False).reset_index(drop=True)
    return df_res

# ─── 10. GENERADOR PDF ────────────────────────────────────────────────────────
# ─── MODO ALQUILADOS ──────────────────────────────────────────────────────────
def detectar_modo_alquilados(df):
    """Cartera de inmuebles alquilados: trae renta actual y fecha de fin de contrato."""
    renta = encontrar_columna(df, ["renta_actual", "renta actual", "renta mensual"])
    fin   = encontrar_columna(df, ["fin_contrato", "fin de contrato", "fin contrato"])
    return fin is not None and (renta is not None or encontrar_columna(df, ["precio", "pvp"]) is not None)


def procesar_alquilados(df, tipo_filtro, precios_usuario):
    """Compra de inmuebles alquilados: se valora el piso LIBRE (cuando salga el inquilino) y se mide
    el descuento de compra, el plazo hasta que quede libre y el ROI anualizado de venderlo entonces."""
    col_mun = encontrar_columna(df, ["municipio", "poblacion", "población", "ciudad", "localidad"])
    col_dir = encontrar_columna(df, ["direccion", "dirección", "domicilio", "calle", "address"])
    col_cp  = encontrar_columna_cp(df)
    col_lat, col_lon = encontrar_columnas_coord(df)
    col_sup = encontrar_columna(df, ["superficie", "m² construidos", "m2 construidos", "construidos", "metros"])
    col_pre = encontrar_columna(df, ["pvp", "precio (", "precio", "importe"])
    col_ref = encontrar_columna(df, ["referencia catastral", "ref. catastral", "catastral"])
    col_id  = encontrar_columna(df, ["id inmueble", "expediente", "referencia", "id"])
    col_ren = encontrar_columna(df, ["renta_actual", "renta actual", "renta mensual"])
    col_fin = encontrar_columna(df, ["fin_contrato", "fin de contrato", "fin contrato"])
    col_deu = encontrar_columna(df, ["deuda_total", "deuda total", "deuda"])
    col_tip = encontrar_columna(df, ["venta especial", "tipo de alquiler"])
    col_url = encontrar_columna(df, ["link", "enlace"])
    if not col_mun or not col_pre or not col_sup:
        st.error("❌ Faltan columnas de municipio, precio o superficie.")
        return pd.DataFrame()

    hoy = pd.Timestamp.today().normalize()
    filas = []
    iniciar_catastro()
    _bar = st.progress(0.0, text="Analizando…"); _n = max(len(df), 1)
    for _i, (_, row) in enumerate(df.iterrows()):
        if _i % 5 == 0: _bar.progress(min(_i / _n, 1.0), text=f"Analizando fila {_i} de {_n}")
        try:
            municipio = str(row.get(col_mun, "")).strip()
            pvp = float(row.get(col_pre)) if pd.notna(row.get(col_pre)) else 0
            sup = float(row.get(col_sup)) if pd.notna(row.get(col_sup)) else 0
            direccion = str(row.get(col_dir, "")) if col_dir else ""
            if direccion == "nan": direccion = ""
            cp = str(row.get(col_cp, "")).strip() if col_cp else ""
            if cp.endswith(".0"): cp = cp[:-2]
            if cp.isdigit() and len(cp) < 5: cp = cp.zfill(5)
            if cp == "nan": cp = ""
            ref_cat = str(row.get(col_ref, "")) if col_ref else ""
            if ref_cat == "nan": ref_cat = ""
            renta = float(row.get(col_ren)) if col_ren and pd.notna(row.get(col_ren)) else float("nan")
            fin = pd.to_datetime(row.get(col_fin), errors="coerce") if col_fin else pd.NaT

            aviso = ""
            if USAR_CATASTRO and ref_cat:
                cat = consultar_catastro(ref_cat)
                if cat:
                    if not cp: cp = cat["cp"]
                    if not direccion and cat["direccion"]: direccion = cat["direccion"]
                    uso = cat["uso"].upper()
                    if uso and "RESIDENCIAL" not in uso and "VIVIENDA" not in uso:
                        aviso = f"⚠️ Catastro: uso {cat['uso']} (no vivienda)"
                    elif cat["varios"]:
                        aviso = "ℹ️ Referencia de finca con varias unidades: confirmar piso"
                    if cat["superficie"] and sup > 0 and abs(cat["superficie"] - sup) / sup > 0.25:
                        aviso += f" ⚠️ Superficie Catastro {cat['superficie']:.0f} m² vs {sup:.0f} m²"
                else:
                    aviso = "ℹ️ Catastro sin respuesta"

            if sup <= 0 or pvp <= 0 or not municipio or municipio == "nan":
                continue
            if USAR_CATASTRO and not cp and col_lat and col_lon:
                cp_c = cp_desde_coordenadas(row.get(col_lat), row.get(col_lon))
                if cp_c and not cp_no_coincide(cp_c, municipio):
                    cp = cp_c
                    aviso = (aviso + " " if aviso else "") + "ℹ️ CP obtenido por coordenadas (aproximado)"
            if cp and cp_no_coincide(cp, municipio):
                aviso = (aviso + " " if aviso else "") + f"ℹ️ El CP {cp} no corresponde a {municipio} según INE ({', '.join(CP_MUNICIPIOS_CAT[cp][:2])}): verificar"

            tipo = obtener_tipo_inmueble(sup)
            if re.search(r"(?i)\b(plt|pta|esc)\s*:\s*(?!(?:plt|pta|esc)\b)[\w-]", direccion):
                tipo = "PISO"
            if tipo_filtro == "Solo pisos" and tipo != "PISO": continue
            if tipo_filtro == "Solo casas" and tipo != "CASA": continue

            mercado = obtener_precios_mercado(municipio, tipo, sup, precios_usuario, cp)
            sin_precio = mercado is None
            if sin_precio:
                origen = "⚠️ Sin precio de mercado"
                valor_libre = alq_mercado = float("nan")
            else:
                origen = "✅ Base datos (CP)" if mercado.get("_cp") else ("✅ Municipio Cataluña (RealAdvisor 2026)" if mercado.get("_cat") else "✅ Base datos")
                if mercado.get("_f"):
                    origen = f"⚠️ Sin CP: media municipal ×{mercado['_f']} (zonas desiguales)"
                valor_libre = sup * mercado["venta"]
                alq_mercado = sup * mercado["alquiler"]

            # plazo hasta que quede libre
            if pd.isna(fin) or fin.year >= 2060:
                anios = float("nan"); plazo_txt = "Indefinido / sin fecha"
            else:
                anios = max((fin - hoy).days / 365.25, 0.0)
                plazo_txt = f"{anios:.1f} años"

            if sin_precio:
                desc = roi_total = roi_anual = rent_libre = float("nan")
            else:
                desc = 1 - pvp / valor_libre
                roi_total = valor_libre / pvp - 1
                roi_anual = ((valor_libre / pvp) ** (1 / max(anios, 1.0)) - 1) if (pd.notna(anios) and anios <= 15 and valor_libre > 0) else float("nan")
                rent_libre = alq_mercado * 12 / pvp

            # estado
            if sin_precio:
                estado = "SIN PRECIO DE MERCADO"
            elif "no vivienda" in aviso or "Superficie Catastro" in aviso:
                estado = "REVISAR (Catastro)"
            elif sup > 1000:
                estado = "REVISAR (superficie anómala)"; aviso += " ⚠️ Superficie > 1.000 m²"
            elif "no corresponde a" in aviso:
                estado = "REVISAR (CP/municipio)"
            elif pvp / valor_libre < 0.40:
                estado = "REVISAR (precio anómalo)"; aviso += " ⚠️ Precio < 40 % del valor de mercado"
            elif pvp / valor_libre < 0.50:
                estado = "REVISAR (descuento excepcional)"
                aviso += " ⚠️ Descuento > 50 % frente a mercado: verificar contrato (ILP/prórroga), estado, cargas y deuda de comunidad antes de enviar"
            else:
                estado = "OK"

            # score: descuento 50 % · plazo 30 % · rentabilidad del alquiler libre 20 %
            if sin_precio:
                score = 0.0
            else:
                s_desc = min(max(desc / 0.60, 0), 1) * 100
                s_plazo = 0 if pd.isna(anios) else min(max((6 - anios) / 5, 0), 1) * 100
                s_rent = min(max(rent_libre / 0.08, 0), 1) * 100
                score = round(0.5 * s_desc + 0.3 * s_plazo + 0.2 * s_rent, 1)
                if estado == "REVISAR (Catastro)": score = min(score, 30.0)
                elif estado != "OK": score = min(score, 50.0)
            ocultar = sin_precio or estado == "REVISAR (Catastro)"
            nan = float("nan")

            filas.append({
                "Score": score,
                "Estado análisis": estado,
                "ID": str(row.get(col_id, "")) if col_id else "",
                "Municipio": municipio,
                "CP": _cp_txt(cp),
                "Dirección": direccion,
                "Tipo": tipo,
                "Superficie (m²)": sup,
                "Precio compra (€)": pvp,
                "Valor mercado libre (€)": nan if ocultar else round(valor_libre),
                "Descuento vs mercado (%)": nan if ocultar else round(desc * 100, 1),
                "Fin de contrato": fin.date() if pd.notna(fin) and fin.year < 2060 else ("Indefinido" if pd.notna(fin) else "Sin fecha"),
                "Plazo hasta libre": plazo_txt,
                "Años hasta libre": nan if pd.isna(anios) else round(anios, 1),
                "ROI si vende al quedar libre (%)": nan if ocultar else round(roi_total * 100, 1),
                "ROI anualizado (%)": nan if ocultar or pd.isna(roi_anual) else round(roi_anual * 100, 1),
                "Rent. bruta si alquila libre (%)": nan if ocultar else round(rent_libre * 100, 1),
                "Renta actual (€/mes)": renta,
                "Renta mercado est. (€/mes)": nan if ocultar else round(alq_mercado),
                "Rent. actual s/ precio (%)": nan if pd.isna(renta) else round(renta * 12 / pvp * 100, 1),
                "Deuda inquilino (€)": float(row.get(col_deu)) if col_deu and pd.notna(row.get(col_deu)) else nan,
                "Tipo de alquiler": str(row.get(col_tip, "")) if col_tip else "",
                "Origen precio": origen,
                "Aviso": aviso.strip(),
                "Ref. Catastral": ref_cat,
                "🔗 Catastro": link_catastro(ref_cat) if ref_cat else "",
                "Enlace": str(row.get(col_url, "")) if col_url else "",
            })
        except Exception:
            continue
    _bar.empty(); aviso_catastro_agotado()
    out = pd.DataFrame(filas)
    if not out.empty:
        out = out.sort_values("Score", ascending=False).reset_index(drop=True)
    return out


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
tipo_cartera = st.sidebar.selectbox("Tipo de cartera", ["Automático", "Okupados", "NPL", "Alquilados"],
                                    help="Automático detecta el tipo por las columnas del Excel. Cámbialo solo si el servicer usa otros nombres de columna.")
USAR_CATASTRO = st.sidebar.checkbox("🏛️ Completar CP y dirección con Catastro (lento: ~0,5 s por inmueble)", value=True,
                                    help="Consulta la Sede del Catastro con cada referencia catastral para sacar código postal, dirección y uso. Mejora el precio por zona.")
top_n = st.sidebar.slider("Top resultados a mostrar", 10, 200, 50, step=5)

st.sidebar.markdown("---")
st.sidebar.subheader("💶 Parámetros de cashflow")
vacancia_pct      = st.sidebar.slider("Vacancia estimada (%)", 0, 25, 0)
reforma_m2        = st.sidebar.slider("Coste reforma (€/m²)", 0, 500, 0)
ibi_anual         = st.sidebar.number_input("IBI anual (€)", 0, 5000, 0)
comunidad_mensual = st.sidebar.number_input("Comunidad mensual (€)", 0, 500, 60)
seguro_anual      = st.sidebar.number_input("Seguro anual (€)", 0, 2000, 0)
incluir_desahucio = st.sidebar.checkbox("Incluir coste de desahucio", value=False)

adv = st.sidebar.expander("🔧 Opciones avanzadas (ya vienen predefinidas)", expanded=False)
adv.markdown("---")
adv.subheader("⚖️ Pesos del Score OKUPRO")
adv.caption("Solo para carteras estándar. Deben sumar 1.0")
w_roi     = adv.slider("Peso ROI Flip",          0.0, 1.0, 0.30, 0.05)
w_alq     = adv.slider("Peso Rent. alquiler",    0.0, 1.0, 0.25, 0.05)
w_mercado = adv.slider("Peso precio vs mercado", 0.0, 1.0, 0.20, 0.05)
w_riesgo  = adv.slider("Peso zona de riesgo",    0.0, 1.0, 0.25, 0.05)
total_w = round(w_roi + w_alq + w_mercado + w_riesgo, 2)
if abs(total_w - 1.0) > 0.01:
    adv.warning(f"⚠️ Los pesos suman {total_w:.2f} — deberían sumar 1.0")

adv.markdown("---")
adv.subheader("📊 Precios de mercado personalizados")
archivo_precios = adv.file_uploader("Excel con precios (opcional)", type=["xlsx","xls"],
                                            help="Columnas: Municipio, PrecioVenta (€/m²), PrecioAlquiler (€/m²)")
precios_usuario = None
if archivo_precios:
    try:
        df_precios = pd.read_excel(archivo_precios)
        precios_usuario = {}
        for _, r in df_precios.iterrows():
            mun = str(r.iloc[0]).strip()
            precios_usuario[mun] = {"venta": float(r.iloc[1]), "alquiler": float(r.iloc[2])}
        adv.success(f"✅ {len(precios_usuario)} municipios cargados")
    except Exception as e:
        adv.error(f"Error: {e}")

adv.markdown("---")
adv.subheader("🔍 Filtros de alerta")
umbral_roi  = adv.slider("ROI Flip mínimo (%)", 0, 80, 0)
umbral_rent = adv.slider("Rent. bruta mínima (%)", 0, 20, 0)
solo_riesgo_bajo = adv.checkbox("Solo riesgo BAJO")
solo_revisar     = adv.checkbox("Solo requieren revisión manual")

# ─── 12. HEADER ───────────────────────────────────────────────────────────────
st.title("🏠 OKUPRO v9.0")
st.subheader("Analizador de carteras inmobiliarias · Pisos ocupados · NPL · Banco Malo · SAREB")

# ─── 13. CARGA PRINCIPAL ──────────────────────────────────────────────────────
archivo = st.file_uploader("📂 Sube tu archivo Excel con la cartera", type=["xlsx", "xls"])
vuln_dict = cargar_vulnerabilidad()

if archivo is not None:
    try:
        _xl = pd.ExcelFile(archivo)
        _hoja = _xl.sheet_names[0]
        for _n in _xl.sheet_names:                       # carteras con varias hojas: usar la de datos completos
            if _n.strip().lower() in ("data", "datos", "detalle"):
                _hoja = _n
                break
        df_raw = _xl.parse(_hoja)
        if len(_xl.sheet_names) > 1:
            st.caption(f"📄 Hoja analizada: **{_hoja}** (el archivo tiene {len(_xl.sheet_names)} hojas)")
        st.success(f"✅ Archivo cargado: **{len(df_raw):,} filas** · {len(df_raw.columns)} columnas")

        # ── Detectar modo ──────────────────────────────────────────────────────
        modo_npl = detectar_modo_npl(df_raw)
        modo_alq = (not modo_npl) and detectar_modo_alquilados(df_raw)
        npl_aliseda = (tipo_cartera in ("Automático", "NPL")) and detectar_npl_aliseda(df_raw)
        if npl_aliseda:
            modo_npl, modo_alq = True, False
            df_raw = adaptar_npl_aliseda(df_raw)
            st.caption("📄 Formato NPL de Aliseda detectado: una fila por préstamo, sin fase judicial ni referencia catastral.")
        npl_anticipa = (tipo_cartera in ("Automático", "NPL")) and (not npl_aliseda) and detectar_npl_anticipa(df_raw)
        if npl_anticipa:
            modo_npl, modo_alq = True, False
            df_raw = adaptar_npl_anticipa(df_raw)
            st.caption("📄 Formato NPL de Anticipa detectado: se usa el tipo de subasta, el rango de la hipoteca y la fase judicial del export.")
        if tipo_cartera == "Okupados":
            modo_npl, modo_alq = False, False
        elif tipo_cartera == "NPL":
            modo_npl, modo_alq = True, False
        elif tipo_cartera == "Alquilados":
            modo_npl, modo_alq = False, True

        if not modo_npl:
            _cp_prov = next((c for c in df_raw.columns if str(c).strip().lower() in ("provincia", "province", "provinc")), None)
            if _cp_prov is not None:
                _provs = sorted({str(x).strip() for x in df_raw[_cp_prov].dropna() if str(x).strip() and str(x).strip().lower() != "nan"})
                _cat = [x for x in _provs if x.lower() in ("barcelona", "girona", "gerona", "lleida", "lérida", "lerida", "tarragona")]
                _sel = st.multiselect("📍 Provincias a analizar", _provs, default=_cat or _provs,
                                      help="Cataluña viene marcada por defecto. Menos filas = menos consultas al Catastro y análisis más rápido.")
                if _sel and len(_sel) < len(_provs):
                    df_raw = df_raw[df_raw[_cp_prov].astype(str).str.strip().isin(_sel)].copy()
                    st.caption(f"📍 Analizando {len(df_raw):,} filas de {', '.join(_sel)}")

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
                col_prov_col = encontrar_columna(df_raw, ["provinc", "province", "provincia"])
                provs_disponibles = sorted(df_raw[col_prov_col].dropna().astype(str).unique().tolist()) if col_prov_col else []
                c5, c6 = st.columns(2)
                provincias_sel = c5.multiselect("Filtrar por provincia (necesario para valorar a mercado con Catastro)", provs_disponibles)
                desc_obj_pct = c6.slider("Descuento objetivo sobre la deuda (%)", 0, 90, 35,
                                         help="El servicer aplica como mínimo un 35 % de descuento sobre la deuda; el inversor puede negociar hasta ~50 %.")
                filtro_2h = st.radio("2ª hipoteca", ["Todas", "Solo 1ª hipoteca", "Solo 2ª hipoteca (consultar al inversor)"], horizontal=True,
                                     help="Una 2ª hipoteca cobra después de la primera. No se penaliza: se marca SÍ/NO para que decida el inversor.")
                adj_pct = st.slider("Adjudicación esperada (% del valor de mercado)", 50, 100, 75,
                                    help="En una subasta el remate suele cerrar en torno al 75 % del valor real.")
                st.markdown("**💼 Coste de la operación — adjudicar, reformar y vender (por defecto a 0: lo fija el inversor)**")
                k1, k2, k3 = st.columns(3)
                c_haircut = k1.slider("Margen de seguridad sobre el valor de venta (%)", 0, 40, 0)
                c_legal   = k2.slider("Costes legales (% de la deuda)", 0, 15, 0)
                c_itp     = k3.slider("Impuestos ITP/AJD (% s/ adjudicación)", 0, 15, 0)
                k4, k5, k6 = st.columns(3)
                c_reforma = k4.number_input("Reforma por inmueble (€)", 0, 200000, 0, step=1000)
                c_cargas  = k5.number_input("Cargas pendientes IBI y comunidad por préstamo (€)", 0, 200000, 0, step=500)
                c_meses   = k6.slider("Duración de la operación (meses)", 6, 60, 24)

            with st.spinner("⏳ Analizando cartera NPL..."):
                df_res = procesar_npl(
                    df_raw,
                    fondos_sel=fondos_sel,
                    fases_sel=fases_sel,
                    min_score=min_score_npl,
                    max_ltv=max_ltv,
                    tipo_filtro_npl=tipo_filtro_npl,
                    provincias_sel=provincias_sel,
                    desc_objetivo=desc_obj_pct / 100,
                    adj_esperada=adj_pct / 100,
                    costes={"haircut": c_haircut/100, "legales": c_legal/100, "itp": c_itp/100, "reforma": c_reforma, "cargas": c_cargas, "meses": c_meses}
                )

            if "2ª hipoteca" in df_res.columns and filtro_2h != "Todas":
                if filtro_2h.startswith("Solo 1ª"):
                    df_res = df_res[df_res["2ª hipoteca"] != "SÍ"]
                else:
                    df_res = df_res[df_res["2ª hipoteca"] == "SÍ"]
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
                "Tipo activo", "Nº garantías", "Garantías a mercado", "Superficie (m²)",
                "Deuda OPB (€)", "Tasación fondo (€)", "Valor mercado OKUPRO (€)", "Precio objetivo (€)",
                "Margen vs mercado (%)", "Fuente del valor", "Reclamación (€)", "Base subasta (€)",
                "Adjudicación esperada (€)", "Rentab. financiera (%)", "Coste efectivo vivienda (€)",
                "Descuento vivienda vs mercado (%)", "Capital si queda desierta (€)",
                "Coste total operación (€)", "ROI operación (%)", "TIR anual (%)", "Encaje",
                "LTV real (%)", "Nivel LTV", "Precio/m² (€)",
                "Fase judicial", "Fecha subasta", "Aviso", "Recom. fase"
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
                "Tasación fondo (€)": "€ {:,.0f}",
                "Valor mercado OKUPRO (€)": "€ {:,.0f}",
                "Precio objetivo (€)": "€ {:,.0f}",
                "Margen vs mercado (%)": "{:.1f}%",
                "Adjudicación esperada (€)": "€ {:,.0f}",
                "Rentab. financiera (%)": "{:.1f}%",
                "Coste efectivo vivienda (€)": "€ {:,.0f}",
                "Descuento vivienda vs mercado (%)": "{:.1f}%",
                "Capital si queda desierta (€)": "€ {:,.0f}",
                "Coste total operación (€)": "€ {:,.0f}",
                "ROI operación (%)": "{:.1f}%",
                "TIR anual (%)": "{:.1f}%",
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

        elif modo_alq:
            # ── MODO ALQUILADOS ───────────────────────────────────────────────
            st.markdown(
                '<span class="badge-okup">🔑 MODO ALQUILADOS — Compra con inquilino: se valora el piso libre</span>',
                unsafe_allow_html=True)
            st.markdown("")
            with st.spinner("⏳ Analizando cartera de alquilados..."):
                df_alq = procesar_alquilados(df_raw, tipo_filtro, precios_usuario)
            if df_alq.empty:
                st.warning("No se pudo analizar ningún inmueble.")
            else:
                c1, c2, c3 = st.columns(3)
                max_anios = c1.slider("Años máximos hasta que quede libre", 1, 15, 15)
                min_desc  = c2.slider("Descuento mínimo vs mercado (%)", 0, 60, 0)
                solo_ok   = c3.checkbox("Solo estado OK", value=False)
                d = df_alq.copy()
                d = d[(d["Años hasta libre"].isna() & (max_anios >= 15)) | (d["Años hasta libre"] <= max_anios)]
                d = d[(d["Descuento vs mercado (%)"].fillna(-999) >= min_desc) | (min_desc == 0)]
                if solo_ok: d = d[d["Estado análisis"] == "OK"]
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Inmuebles analizados", len(df_alq))
                m2.metric("Estado OK", int((df_alq["Estado análisis"] == "OK").sum()))
                m3.metric("Para revisar", int(df_alq["Estado análisis"].str.startswith("REVISAR").sum()))
                m4.metric("Sin precio", int((df_alq["Estado análisis"] == "SIN PRECIO DE MERCADO").sum()))
                st.caption("Descuento y ROI se calculan sobre el valor del piso LIBRE (sin inquilino), sin restar costes: los pone el inversor. "
                           "La renta actual es solo informativa. Los contratos con fecha 2060 o posterior se tratan como indefinidos.")
                cols_vista = [c for c in d.columns if c not in ("🔗 Catastro", "Enlace", "Ref. Catastral", "Origen precio")]
                st.dataframe(d[cols_vista].head(top_n), use_container_width=True, height=520)
                st.subheader("📥 Exportar resultados")
                cols_export = [c for c in d.columns if c != "🔗 Catastro"]
                output = BytesIO()
                with pd.ExcelWriter(output, engine="openpyxl") as writer:
                    d[cols_export].to_excel(writer, index=False, sheet_name="Alquilados")
                st.download_button(
                    "📥 Descargar Excel alquilados",
                    output.getvalue(),
                    "okupro_v9_alquilados.xlsx",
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

            if detectar_cdr(df_raw):
                st.caption("📄 Cesión de remate detectada: el 'precio' es la valoración CdR. Se compara con el mercado y se añade el aviso de cargas/ocupación.")
                if "Aviso Catastro" in df_res.columns:
                    df_res["Aviso Catastro"] = df_res["Aviso Catastro"].fillna("").astype(str).apply(
                        lambda x: (x + " | " if x.strip() else "") + AVISO_CDR)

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
                "Estado análisis", "Aviso Catastro", "CP",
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
