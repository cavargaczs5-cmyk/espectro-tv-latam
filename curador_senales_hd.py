import re
import unicodedata
import urllib.request
from urllib.parse import urlparse
from collections import defaultdict

URLS_FUENTES = [
    "https://raw.githubusercontent.com/JMigue85/IPTV-SV/refs/heads/main/IPTVSV.m3u",
    "https://iptv-org.github.io/iptv/languages/spa.m3u",
    "https://www.tdtchannels.com/lists/tv.m3u8",
    "https://www.m3u.cl/lista/total.m3u",
]

ARCHIVO_SALIDA = "grilla_maestra_latam_ec.m3u"

CABECERA_EPG = (
    '#EXTM3U x-tvg-url="'
    "https://iptv-epg.org,"
    "https://iptv-epg.org,"
    "https://iptv-epg.org,"
    "https://iptv-epg.org,"
    "http://locomotiontv.com,"
    'https://tdtchannels.com"'
)

# Prioridad estricta 1: Marcas, Franquicias, Cadenas y Plataformas FAST
REGLAS_MARCAS_FAST = [
    # Plataformas FAST
    ("Pluto TV", [r"\bpluto\b", r"plu-"]),
    ("Samsung TV Plus", [r"samsung", r"stvp-"]),
    ("LG Channels", [r"\blg\s*1", r"lg\s*channels", r"lg-es", r"lg-mx"]),
    ("ViX", [r"\bvix\b"]),
    ("Rakuten TV", [r"rakuten"]),
    ("Runtime TV", [r"\bruntime\b", r"run:time"]),
    ("FreeTV", [r"\bfreetv\b", r"\bfree\s*tv\b"]),
    ("Tubi", [r"\btubi\b"]),
    ("Plex", [r"\bplex\b"]),
    ("Canela TV", [r"\bcanela\b"]),
    # Franquicias y Conglomerados
    ("HBO", [r"\bhbo\b", r"\bcinemax\b"]),
    ("Warner Bros", [r"\bwarner\b", r"\btnt\b", r"\bspace\b", r"\btcm\b", r"\btrutv\b", r"\btbs\b", r"\bi\.?sat\b"]),
    ("Discovery", [r"\bdiscovery\b", r"animal\s*planet", r"\binvestigation\s*discovery\b", r"\bid\s*hd\b", r"\btlc\b", r"food\s*network", r"\bhgtv\b", r"travel\s*channel", r"cartoon\s*network", r"\bcartoonito\b", r"adult\s*swim", r"\btooncast\b"]),
    ("Disney", [r"\bdisney\b", r"star\s*channel", r"\bcinecanal\b", r"\bfx\b", r"national\s*geographic", r"nat\s*geo"]),
    ("Paramount", [r"\bparamount\b", r"comedy\s*central", r"\bshowtime\b", r"\bmtv\b", r"\bvh1\b", r"\bnickelodeon\b", r"nick\s*jr", r"teennick", r"nickmusic", r"nicktoons", r"\bcbs\b", r"the\s*cw"]),
    ("NBCUniversal", [r"\buniversal\b", r"studio\s*universal", r"\bsyfy\b", r"usa\s*network", r"\be!\s*entertainment\b", r"\bdreamworks\b", r"\bnbc\b", r"\btelemundo\b", r"\buniverso\b"]),
    ("Sony Pictures", [r"\bsony\b", r"\baxn\b", r"\bhistory\b", r"\bh2\b", r"\ba&e\b", r"\blifetime\b"]),
    ("AMC Networks", [r"\bamc\b", r"\bsundance\b", r"europa\s*europa", r"film\s*&\s*arts", r"\bdark\b", r"\bsomos\b", r"\bxtrm\b", r"el\s*gourmet", r"m[aá]s\s*chic", r"canal\s*cocina", r"\bdecasa\b", r"\bodisea\b"]),
    ("FOX", [r"\bfox\b", r"\bfs1\b", r"\bfs2\b"]),
    ("Globo", [r"\bglobo\b"]),
    # Deportes Franquicias
    ("ESPN", [r"\bespn\b"]),
    ("DSports", [r"\bdsports\b", r"directv\s*sports"]),
    ("DAZN", [r"\bdazn\b"]),
    ("Eurosport", [r"\beurosport\b"]),
    ("Sky Sports", [r"sky\s*sports"]),
    ("beIN Sports", [r"bein\s*sports"]),
    ("Movistar Deportes", [r"movistar\s*(deportes|plus|laliga|liga)"]),
    ("Win Sports", [r"win\s*sports", r"\bwin\+"]),
    ("Claro Sports", [r"claro\s*sports", r"canal\s*claro", r"claro\s*cinema"]),
    ("Tigo Sports", [r"tigo\s*sports"]),
    ("TyC Sports", [r"tyc\s*sports"]),
    ("TUDN", [r"\btudn\b"]),
    ("GolTV", [r"\bgoltv\b", r"\bgolperu\b"]),
    ("Liga 1 Max", [r"liga\s*1", r"\bl1\s*max\b", r"\bl1\b"]),
    ("Deportes Especializados", [r"\bnba\b", r"\bnfl\b", r"\bmlb\b", r"\bnhl\b", r"golf\s*channel", r"tennis", r"\bufc\b", r"\bwwe\b", r"px\s*sports", r"garage\s*tv", r"\bfifa\+"]),
    # Cadenas Informativas Internacionales
    ("CNN", [r"\bcnn\b", r"\bcnbc\b", r"\bmsnbc\b", r"\bbloomberg\b", r"\bnewsmax\b", r"voz\s*de\s*am[eé]rica", r"\bvoa\b"]),
    ("Cadenas Internacionales", [r"\bbbc\b", r"sky\s*news", r"gb\s*news", r"\beuronews\b", r"\bdw\b", r"tagesschau", r"france\s*24", r"tv5monde", r"\brt\s*(en\s*espa[ñn]ol|noticias|news|documentary)\b", r"al\s*jazeera", r"al\s*arabiya", r"i24news", r"\bcgtn\b", r"cctv-4", r"nhk\s*world", r"arirang", r"kbs\s*world", r"trt\s*world", r"\bwion\b"]),
]
ISO_A_PAIS = {
    "ec": "Ecuador", "ar": "Argentina", "bo": "Bolivia", "br": "Brasil",
    "ca": "Canadá", "cl": "Chile", "co": "Colombia", "cr": "Costa Rica",
    "cu": "Cuba", "do": "República Dominicana", "sv": "El Salvador",
    "gt": "Guatemala", "gy": "Guyana", "ht": "Haití", "hn": "Honduras",
    "jm": "Jamaica", "mx": "México", "ni": "Nicaragua", "pa": "Panamá",
    "py": "Paraguay", "pe": "Perú", "pr": "Puerto Rico", "sr": "Surinam",
    "tt": "Trinidad y Tobago", "us": "Estados Unidos", "uy": "Uruguay",
    "ve": "Venezuela", "al": "Albania", "de": "Alemania", "ad": "Andorra",
    "at": "Austria", "be": "Bélgica", "by": "Bielorrusia",
    "ba": "Bosnia y Herzegovina", "bg": "Bulgaria", "hr": "Croacia",
    "dk": "Dinamarca", "sk": "Eslovaquia", "si": "Eslovenia", "es": "España",
    "ee": "Estonia", "fi": "Finlandia", "fr": "Francia", "gr": "Grecia",
    "nl": "Países Bajos", "hu": "Hungría", "ie": "Irlanda", "is": "Islandia",
    "it": "Italia", "lv": "Letonia", "lt": "Lituania", "lu": "Luxemburgo",
    "mk": "Macedonia del Norte", "mt": "Malta", "md": "Moldavia",
    "mc": "Mónaco", "me": "Montenegro", "no": "Noruega", "pl": "Polonia",
    "pt": "Portugal", "gb": "Reino Unido", "uk": "Reino Unido",
    "cz": "República Checa", "ro": "Rumania", "ru": "Rusia",
    "sm": "San Marino", "rs": "Serbia", "se": "Suecia", "ch": "Suiza",
    "ua": "Ucrania", "va": "Ciudad del Vaticano", "sa": "Arabia Saudita",
    "am": "Armenia", "az": "Azerbaiyán", "bh": "Baréin", "bd": "Bangladés",
    "cn": "China", "cy": "Chipre", "kp": "Corea del Norte",
    "kr": "Corea del Sur", "ae": "Emiratos Árabes Unidos", "ph": "Filipinas",
    "ge": "Georgia", "hk": "Hong Kong", "in": "India", "id": "Indonesia",
    "iq": "Irak", "ir": "Irán", "il": "Israel", "jp": "Japón",
    "jo": "Jordania", "kz": "Kazajistán", "lb": "Líbano", "my": "Malasia",
    "qa": "Catar", "sg": "Singapur", "sy": "Siria", "th": "Tailandia",
    "tw": "Taiwán", "tr": "Turquía", "uz": "Uzbekistán", "vn": "Vietnam",
    "dz": "Argelia", "ao": "Angola", "cm": "Camerún", "eg": "Egipto",
    "et": "Etiopía", "gh": "Ghana", "ke": "Kenia", "ma": "Marruecos",
    "mz": "Mozambique", "ng": "Nigeria", "sn": "Senegal", "za": "Sudáfrica",
    "tn": "Túnez", "au": "Australia", "fj": "Fiyi", "nz": "Nueva Zelanda",
    "pg": "Papúa Nueva Guinea"
}

REGIONES_A_PAIS = {
    "Ecuador": ["ecuador", "guayas", "manabí", "manabi", "azuay", "pichincha", "quito", "guayaquil", "cuenca", "loja", "chimborazo", "riobamba", "cotopaxi", "latacunga", "tungurahua", "ambato", "el oro", "machala", "esmeraldas", "santo domingo", "orellana", "imbabura", "los ríos", "los rios"],
    "España": ["españa", "espana", "spain", "andalucía", "andalucia", "cataluña", "cataluna", "madrid", "valencia", "galicia", "país vasco", "pais vasco", "canarias", "asturias", "murcia", "baleares", "extremadura", "castilla", "cantabria", "navarra", "aragon", "aragón", "rioja", "melilla", "ceuta", "generalistas", "autonómicas"],
    "Colombia": ["colombia", "antioquia", "medellín", "medellin", "valle del cauca", "cali", "santander", "bogotá", "bogota", "cundinamarca", "caribe", "pacífico", "pacifico", "eje cafetero", "ibagué", "ibague", "bolívar", "bolivar", "casanare", "valledupar", "quindío", "quindio", "cúcuta", "cucuta"],
    "Chile": ["chile", "santiago", "valparaíso", "valparaiso", "biobío", "biobio", "concepción", "concepcion", "araucanía", "araucania", "coquimbo", "maule", "talca", "los lagos", "chiloé", "chiloe", "aysén", "aysen", "atacama", "antofagasta", "magallanes", "punta arenas", "ñuble", "nuble", "o'higgins"],
    "Perú": ["perú", "peru", "lima", "arequipa", "cusco", "cuzco", "junín", "junin", "huancayo", "ica", "loreto", "yurimaguas", "san martín", "san martin", "tarapoto", "cajamarca", "ucayali", "pucallpa", "piura", "lambayeque", "chiclayo"],
    "Argentina": ["argentina", "buenos aires", "córdoba", "cordoba", "santa fe", "rosario", "mendoza", "tucumán", "tucuman", "salta", "jujuy", "misiones", "posadas", "corrientes", "neuquén", "neuquen", "chubut", "santa cruz", "formosa", "entre ríos", "entre rios", "la pampa", "san juan", "san luis", "chaco"],
    "México": ["méxico", "mexico", "cdmx", "edomex", "veracruz", "guanajuato", "chihuahua", "juárez", "juarez", "san luis potosí", "querétaro", "queretaro", "nayarit", "quintana roo", "sonora", "baja california", "aguascalientes", "tamaulipas", "durango", "yucatán", "yucatan", "puebla", "jalisco", "guadalajara", "monterrey", "nuevo león", "sinaloa", "culiacán"],
    "Costa Rica": ["costa rica", "san josé", "san jose", "alajuela", "heredia", "guanacaste", "puntarenas", "limón", "limon", "pérez zeledón", "san carlos"],
    "El Salvador": ["el salvador", "santa ana", "san miguel", "sonsonate"],
    "Guatemala": ["guatemala", "quetzaltenango", "xela", "escuintla", "santa rosa", "sololá", "solola", "totonicapán", "chiquimula", "esquipulas", "jutiapa", "quiché", "quiche", "panajachel", "chimaltenango", "suchitepéquez"],
    "Honduras": ["honduras", "tegucigalpa", "san pedro sula", "choluteca", "la ceiba", "olancho", "copán", "copan", "intibucá", "comayagua"],
    "Paraguay": ["paraguay", "asunción", "asuncion", "caaguazú", "caaguazu", "yaguarón", "itapúa"],
    "República Dominicana": ["república dominicana", "republica dominicana", "santo domingo", "santiago", "la vega", "jarabacoa", "constanza", "baní", "bani", "boca chica"],
    "Venezuela": ["venezuela", "caracas", "zulia", "táchira", "tachira", "aragua", "maracay", "anzoátegui", "anzoategui", "lara", "barquisimeto", "mérida", "merida"],
    "Bolivia": ["bolivia", "la paz", "santa cruz", "cochabamba", "el alto", "tarija", "oruro", "sucre", "potosí", "potosi"],
    "Nicaragua": ["nicaragua", "managua", "chontales"],
    "Panamá": ["panamá", "panama"],
    "Puerto Rico": ["puerto rico", "san juan"],
    "Uruguay": ["uruguay", "montevideo"],
    "Cuba": ["cuba", "habana"],
    "Estados Unidos": ["estados unidos", "united states", "usa", "ee.uu.", "miami", "texas", "california", "new york", "chicago", "los angeles", "atlanta", "phoenix"],
}

NACIONALES_ECUADOR = [
    "ecuavisa", "teleamazonas", "tc television", "tc televisión", "gamavision",
    "gamavisión", "rts", "ecuador tv", "oromar", "telerama", "canal uno",
    "rtu", "tvc", "televicentro", "ucsg", "zaracay", "manavision", "manavisión",
    "vos y tv", "educa tv"
]

CATEGORIAS_ESTANDAR = {
    "Anime y Animación": ["anime", "animacion", "animación", "animation", "dragon ball", "naruto", "one piece", "yu-gi-oh", "shinchan", "beyblade", "locomotion", "energeek"],
    "Cine y Películas": ["cine", "movie", "movies", "peliculas", "películas", "film", "cinema", "horror", "terror", "western", "accion", "acción", "thriller"],
    "Deportes": ["deporte", "deportes", "sport", "sports", "futbol", "fútbol", "soccer", "motor", "racing", "rally", "fight", "mma", "box", "poker", "billiards", "turf", "hipodromo"],
    "Documentales y Cultura": ["documental", "documentary", "cultura", "culture", "historia", "history", "ciencia", "science", "naturaleza", "nature", "wild", "arte", "art", "viajes", "travel"],
    "Infantiles": ["infantil", "infantiles", "kids", "niños", "ninos", "baby", "junior", "cartoon", "toons", "pocoyo", "pocoyó", "plim plim", "peque", "clan", "semillitas"],
    "Música": ["musica", "música", "music", "musical", "musicales", "hits", "pop", "rock", "salsa", "cumbia", "vallenato", "kpop", "k-pop", "vevo", "fm", "stereo", "estereo", "estéreo", "dj", "dance", "retro"],
    "Noticias": ["noticia", "noticias", "news", "informativo", "informativos", "24h", "24 horas", "parlamento", "congreso", "senado", "legislative"],
    "Religiosos": ["religioso", "religiosos", "religion", "religión", "religious", "cristo", "dios", "jesus", "jesús", "iglesia", "fe", "biblia", "ewtn", "enlace", "bethel", "esne", "avivamiento", "cristovision", "maria", "maría", "gospel", "esperanza", "vida", "bendicion", "bendición", "adventista", "catolico", "católico", "evangelica", "evangélica"],
    "Series y Novelas": ["serie", "series", "novela", "novelas", "drama", "kdrama", "k-drama", "dorama", "comedia", "comedy", "humor", "sitcom", "chavo", "chespirito", "simpson"],
    "Entretenimiento y Variedades": ["entretenimiento", "entertainment", "variedades", "lifestyle", "estilo de vida", "fashion", "moda", "cocina", "cooking", "educacion", "educación", "education", "familia", "family", "hogar", "shop", "tienda", "generalistas"],
}

def limpiar_texto_normalizado(texto):
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()

def limpiar_nombre_canal(nombre):
    patrones_sucios = [
        r"\(\s*\d{3,4}[pi]\s*\)",
        r"\[\s*geo-?blocked\s*\]",
        r"\[\s*no[t]?\s*24/7\s*\]",
        r"\(\s*no[t]?\s*24/7\s*\)",
        r"\[\s*opc\.?\s*\d+\s*\]",
        r"\(\s*opc\.?\s*\d+\s*\)",
        r"\[\s*v\d+\s*\]",
        r"\(\s*v\d+\s*\)",
        r"\[\s*twitch\s*\]",
        r"\[\s*dailymotion\s*\]",
        r"\[\s*youtube\s*\]",
        r"\[\s*kick\s*\]",
        r"\[\s*en\s*\]",
        r"\[\s*es\s*\]",
        r"\[\s*sub\s*\]",
        r"\[\s*inestable\s*\]",
        r"\bgeo\s*cat\b",
        r"\bgeo\b",
        r"\b(fhd|uhd|4k|hd|sd)\b",
    ]
    limpio = nombre
    for p in patrones_sucios:
        limpio = re.sub(p, " ", limpio, flags=re.IGNORECASE)
    limpio = re.sub(r"\(\s*\)", "", limpio)
    limpio = re.sub(r"\[\s*\]", "", limpio)
    limpio = re.sub(r"\s+", " ", limpio).strip(" -|•")
    return limpio if limpio else nombre.strip()
def descargar_lista(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"Error descargando {url}: {e}")
        return ""

def puntaje_estabilidad(url, cabeceras_vlc):
    score = 0
    u = url.lower()
    if u.startswith("https://"):
        score += 50
    elif u.startswith("http://"):
        score += 10

    cdns = ["cloudfront.net", "akamaized.net", "mdstrm.com", "rudo.video", "dps.live", "amagi.tv", "wurl.tv", "otteravision.com"]
    if any(cdn in u for cdn in cdns):
        score += 40

    if re.search(r"http://\d{1,3}(\.\d{1,3}){3}:\d+", u):
        score -= 45

    if ".m3u8" in u:
        score += 15
    if any(p in u for p in ["youtube.com", "twitch.tv", "dailymotion.com", "kick.com"]):
        score -= 20
    if cabeceras_vlc:
        score += 5
    return score

def detectar_pais(tvg_id, nombre_limpio, grupo_orig):
    # Nivel 1: Código ISO antes de @ en tvg-id
    if tvg_id:
        base_id = tvg_id.split("@")[0].lower()
        m = re.search(r"\.([a-z]{2})$", base_id)
        if m and m.group(1) in ISO_A_PAIS:
            return ISO_A_PAIS[m.group(1)]

    # Nivel 2 y 3: Nombre, grupo original o regiones locales
    texto_busqueda = f" {nombre_limpio.lower()} {grupo_orig.lower()} "
    for pais, palabras in REGIONES_A_PAIS.items():
        for pal in palabras:
            if re.search(r"\b" + re.escape(pal) + r"\b", texto_busqueda):
                return pais
    return None

def clasificar_canal(tvg_id, nombre_limpio, grupo_orig):
    texto_eval = f"{nombre_limpio} {grupo_orig}".lower()
    es_radio = bool(re.search(r"\b(radio|fm|am|est[eé]reo|stereo)\b", nombre_limpio.lower()))

    # 1. Prioridad estricta: Marcas, Franquicias y FAST (Bloquea entrada a países)
    for marca, patrones in REGLAS_MARCAS_FAST:
        for pat in patrones:
            if re.search(pat, texto_eval, flags=re.IGNORECASE):
                return ("MARCA_FAST", marca)

    # 2. Detección de País
    pais = detectar_pais(tvg_id, nombre_limpio, grupo_orig)
    if pais:
        if es_radio:
            return ("PAIS_RADIO", f"{pais} Radios")
        if pais == "Ecuador":
            norm = limpiar_texto_normalizado(nombre_limpio)
            if any(nac in norm for nac in NACIONALES_ECUADOR):
                return ("ECUADOR_NAC", "Ecuador")
            return ("ECUADOR_REG", "Ecuador Regionales")
        # Separar nacionales vs regionales de otros países si hay indicio regional/local
        es_regional = bool(re.search(r"\b(regional|local|municipal|provincial|comunitari[ao]|universidad|congreso|parlamento)\b", texto_eval))
        if es_regional:
            return ("PAIS_REG", f"{pais} Regionales")
        return ("PAIS_NAC", pais)

    # 3. Categorías temáticas estándar (Sin Undefined)
    for cat, keywords in CATEGORIAS_ESTANDAR.items():
        for kw in keywords:
            if re.search(r"\b" + re.escape(kw) + r"\b", texto_eval):
                return ("TEMATICA", cat)

    if es_radio:
        return ("TEMATICA", "Música")

    return ("GENERAL", "General")

def parsear_y_procesar():
    canales_brutos = []
    for url in URLS_FUENTES:
        contenido = descargar_lista(url)
        lineas = contenido.splitlines()
        extinf_actual = None
        extras = []
        for linea in lineas:
            linea = linea.strip()
            if not linea or linea.startswith("#EXTM3U"):
                continue
            if linea.startswith("#EXTINF:"):
                extinf_actual = linea
                extras = []
            elif linea.startswith("#EXTVLCOPT:") or linea.startswith("#KODIPROP:"):
                if extinf_actual:
                    extras.append(linea)
            elif not linea.startswith("#") and extinf_actual:
                canales_brutos.append((extinf_actual, extras, linea))
                extinf_actual = None
                extras = []

    # Deduplicación triple conservando la señal más estable
    por_url = {}
    for extinf, extras, url in canales_brutos:
        if url not in por_url:
            por_url[url] = (extinf, extras, url)

    mejores_por_clave = {}
    for extinf, extras, url in por_url.values():
        m_id = re.search(r'tvg-id="([^"]*)"', extinf)
        raw_id = m_id.group(1).strip() if m_id else ""
        clean_id = raw_id.split("@")[0].strip()

        m_logo = re.search(r'tvg-logo="([^"]*)"', extinf)
        logo = m_logo.group(1).strip() if m_logo else ""

        m_grp = re.search(r'group-title="([^"]*)"', extinf)
        grupo_orig = m_grp.group(1).strip() if m_grp else ""

        nombre_raw = extinf.split(",", 1)[1].strip() if "," in extinf else "Canal TV"
        nombre_limpio = limpiar_nombre_canal(nombre_raw)
        clave_nombre = limpiar_texto_normalizado(nombre_limpio)

        clave_dedup = clean_id.lower() if clean_id else clave_nombre
        if not clave_dedup:
            clave_dedup = url

        score = puntaje_estabilidad(url, extras)
        item = {
            "tvg_id": clean_id,
            "tvg_logo": logo,
            "nombre": nombre_limpio,
            "grupo_orig": grupo_orig,
            "extras": extras,
            "url": url,
            "score": score,
            "clave_nombre": clave_nombre,
        }

        if clave_dedup not in mejores_por_clave or score > mejores_por_clave[clave_dedup]["score"]:
            if clave_dedup in mejores_por_clave and not logo:
                item["tvg_logo"] = mejores_por_clave[clave_dedup]["tvg_logo"]
            mejores_por_clave[clave_dedup] = item

    # Segunda pasada de deduplicación estricta por nombre normalizado
    unicos_finales = {}
    for item in mejores_por_clave.values():
        cn = item["clave_nombre"] or item["url"]
        if cn not in unicos_finales or item["score"] > unicos_finales[cn]["score"]:
            if cn in unicos_finales and not item["tvg_logo"]:
                item["tvg_logo"] = unicos_finales[cn]["tvg_logo"]
            unicos_finales[cn] = item

    # Clasificación y agrupación en bloques
    bloques = {
        "ECUADOR": defaultdict(list),
        "PAISES": defaultdict(list),
        "MARCAS_FAST": defaultdict(list),
        "TEMATICAS": defaultdict(list),
        "GENERAL": defaultdict(list),
    }

    for item in unicos_finales.values():
        tipo, grupo = clasificar_canal(item["tvg_id"], item["nombre"], item["grupo_orig"])
        if tipo in ("ECUADOR_NAC", "ECUADOR_REG") or grupo == "Ecuador Radios":
            bloques["ECUADOR"][grupo].append(item)
        elif tipo in ("PAIS_NAC", "PAIS_REG", "PAIS_RADIO"):
            bloques["PAISES"][grupo].append(item)
        elif tipo == "MARCA_FAST":
            bloques["MARCAS_FAST"][grupo].append(item)
        elif tipo == "TEMATICA":
            bloques["TEMATICAS"][grupo].append(item)
        else:
            bloques["GENERAL"]["General"].append(item)

    # Fusión de grupos pequeños (< 10 canales) respetando máximo 20 por fusión y <= 120 grupos totales
    def consolidar_pequenos(diccionario, etiqueta_fusion):
        grandes = {}
        pequenos = []
        for g, items in sorted(diccionario.items()):
            if len(items) >= 10:
                grandes[g] = items
            else:
                pequenos.extend(items)
        if pequenos:
            for i in range(0, len(pequenos), 20):
                lote = pequenos[i:i+20]
                sufijo = f" {i//20 + 1}" if len(pequenos) > 20 else ""
                grandes[f"{etiqueta_fusion}{sufijo}"] = lote
        return grandes

    paises_cons = consolidar_pequenos(bloques["PAISES"], "Internacional y Regiones")
    marcas_cons = consolidar_pequenos(bloques["MARCAS_FAST"], "Marcas y Plataformas FAST")
    tematicas_cons = consolidar_pequenos(bloques["TEMATICAS"], "Variedades y Temáticos")

    # Orden de salida estricto
    orden_grupos = []
    for g in ["Ecuador", "Ecuador Regionales", "Ecuador Radios"]:
        if g in bloques["ECUADOR"]:
            orden_grupos.append((g, bloques["ECUADOR"][g]))
    for g in sorted(paises_cons.keys()):
        orden_grupos.append((g, paises_cons[g]))
    for g in sorted(marcas_cons.keys()):
        orden_grupos.append((g, marcas_cons[g]))
    for g in sorted(tematicas_cons.keys()):
        orden_grupos.append((g, tematicas_cons[g]))
    if "General" in bloques["GENERAL"]:
        orden_grupos.append(("General", bloques["GENERAL"]["General"]))

    # Control estricto de máximo 120 grupos
    if len(orden_grupos) > 120:
        excedentes = []
        for _, items in orden_grupos[119:]:
            excedentes.extend(items)
        orden_grupos = orden_grupos[:119]
        orden_grupos.append(("General", excedentes))

    # Escritura del archivo M3U final
    salida = [CABECERA_EPG]
    for grupo, items in orden_grupos:
        items_ord = sorted(items, key=lambda x: x["nombre"].lower())
        for ch in items_ord:
            attr_id = f' tvg-id="{ch["tvg_id"]}"' if ch["tvg_id"] else ""
            attr_logo = f' tvg-logo="{ch["tvg_logo"]}"' if ch["tvg_logo"] else ""
            extinf = f'#EXTINF:-1{attr_id}{attr_logo} group-title="{grupo}",{ch["nombre"]}'
            salida.append(extinf)
            for extra in ch["extras"]:
                salida.append(extra)
            salida.append(ch["url"])

    with open(ARCHIVO_SALIDA, "w", encoding="utf-8") as f:
        f.write("\n".join(salida) + "\n")

if __name__ == "__main__":
    parsear_y_procesar()
