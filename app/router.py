import json
import logging
import re
import unicodedata
from functools import lru_cache
from typing import Dict, Optional, Tuple

from . import config

logger = logging.getLogger(__name__)

MENU_OPTIONS = {
    "1": "servicios",
    "2": "horario",
    "3": "ubicacion",
    "4": "plataformas",
    "5": "domicilio",
    "6": "humano",
    "7": "privacidad",
}

CONFIRM_TOPICS = {
    "precios": "los precios de los estudios",
    "citas": "la disponibilidad de citas",
    "preparacion": "las indicaciones de preparación de cada estudio",
    "requisitos": "los requisitos de cada estudio",
    "tiempo_resultados": "el tiempo de entrega de resultados",
    "seguros": "los convenios con seguros médicos",
    "pagos": "las formas de pago",
    "promociones": "las promociones y descuentos",
    "medicos": "los nombres de médicos y especialistas",
    "cobertura": "la cobertura geográfica de atención a domicilio",
    "disponibilidad": "la disponibilidad de atención en días específicos",
    "telefono": "un número telefónico de CEDEMI",
    "email": "un correo electrónico de CEDEMI",
}

KEYWORDS = {
    "emergencia": [
        "emergencia",
        "urgencia",
        "dolor de pecho",
        "sangrado",
        "accidente",
        "no respira",
        "desmayo",
        "dificultad para respirar",
        "falta de aire",
    ],
    "consejo_medico": [
        "dolor",
        "sintoma",
        "sintomas",
        "fiebre",
        "mareo",
        "nausea",
        "vomito",
        "diarrea",
        "tos",
        "medicamento",
        "medicina",
        "pastilla",
        "receta",
        "tratamiento",
        "diagnostico",
        "que me pasa",
        "que puedo tener",
        "que enfermedad tengo",
        "es normal",
        "que examen necesito",
    ],
    "interpretacion": [
        "que significa",
        "significado",
        "interpretar",
        "interpretacion",
        "resultado alto",
        "resultado bajo",
    ],
    "humano": [
        "humano",
        "persona",
        "asesor",
        "agente",
        "recepcion",
        "hablar con alguien",
        "atencion al cliente",
    ],
    "privacidad": [
        "privacidad",
        "datos personales",
        "politica de datos",
        "tratamiento de datos",
    ],
    "precios": [
        "precio",
        "precios",
        "cuanto cuesta",
        "cuanto vale",
        "costo",
        "costos",
        "tarifa",
        "tarifas",
        "valor de",
    ],
    "citas": ["cita", "citas", "agendar", "agenda", "reservar", "turno", "turnos"],
    "preparacion": [
        "preparacion",
        "prepararme",
        "preparar",
        "ayuno",
        "ayunas",
        "indicaciones",
    ],
    "requisitos": ["requisito", "requisitos", "documentos", "que necesito para"],
    "tiempo_resultados": [
        "tiempo de resultados",
        "cuanto tardan",
        "cuanto demora",
        "demora",
        "entrega de resultados",
        "cuando estan listos",
    ],
    "seguros": ["seguro", "seguros", "convenio", "convenios", "seguro medico"],
    "pagos": [
        "pago",
        "pagos",
        "pagar",
        "tarjeta",
        "efectivo",
        "transferencia",
        "factura",
        "facturacion",
    ],
    "promociones": [
        "promocion",
        "promociones",
        "descuento",
        "descuentos",
        "oferta",
        "ofertas",
    ],
    "medicos": [
        "medico",
        "medicos",
        "doctor",
        "doctores",
        "especialista",
        "especialistas",
    ],
    "cobertura": [
        "cobertura",
        "cobertura geografica",
        "cubren",
        "ciudades",
        "provincias",
        "a que lugares",
        "fuera de machachi",
    ],
    "disponibilidad": ["disponibilidad", "hay cupo", "puedo ir hoy", "puedo ir manana"],
    "telefono": ["telefono", "celular", "numero de contacto", "llamar", "numero de whatsapp"],
    "email": ["correo", "email", "mail"],
    "servicios": [
        "servicio",
        "servicios",
        "que ofrecen",
        "catalogo",
        "examenes",
        "estudios",
        "que hacen",
        "que realizan",
    ],
}

INFO_INTENTS = [
    (
        "imagenes",
        [
            "imagen",
            "imagenes",
            "visualizar",
            "ver rayos",
            "mis rayos",
            "resultados de rayos",
            "placas",
            "estudios de imagen",
        ],
    ),
    (
        "plataformas",
        [
            "plataforma",
            "plataformas",
            "labintweb",
            "visualmedica",
            "portal",
            "solicitar estudios",
            "solicitar examenes",
        ],
    ),
    (
        "resultados",
        [
            "resultado",
            "resultados",
            "revisar resultados",
            "ver resultados",
            "mis resultados",
            "consultar resultados",
            "revisar examenes",
            "ver examenes",
            "mis examenes",
            "resultados de laboratorio",
        ],
    ),
    (
        "domicilio",
        [
            "domicilio",
            "a mi casa",
            "mi casa",
            "oficina",
            "oficinas",
            "empresa",
            "empresas",
            "movilizacion",
            "recoleccion de muestras",
            "recolectan muestras",
            "van a mi",
        ],
    ),
    (
        "horario",
        [
            "horario",
            "horarios",
            "que hora",
            "abren",
            "abierto",
            "cierran",
            "cerrado",
            "domingo",
            "domingos",
            "sabado",
            "sabados",
            "feriado",
            "feriados",
            "fin de semana",
            "atienden hoy",
        ],
    ),
    (
        "ubicacion",
        [
            "ubicacion",
            "ubicados",
            "direccion",
            "donde estan",
            "donde queda",
            "donde quedan",
            "donde se ubican",
            "donde se encuentra",
            "donde es",
            "como llegar",
            "llego",
            "llegar",
            "mapa",
            "referencia",
        ],
    ),
    (
        "mision",
        ["mision de cedemi", "nuestra mision", "cual es su mision", "cual es la mision"],
    ),
    (
        "vision",
        ["vision de cedemi", "nuestra vision", "cual es su vision", "cual es la vision"],
    ),
    ("principios", ["principios", "principios institucionales", "valores institucionales"]),
    (
        "beneficios",
        [
            "beneficios",
            "garantia",
            "confidencialidad",
            "protocolos",
            "permisos",
            "estandares",
            "instalaciones modernas",
        ],
    ),
    (
        "historia",
        [
            "historia de cedemi",
            "fundacion",
            "fundado",
            "creacion",
            "creada",
            "2014",
            "desde cuando",
        ],
    ),
    (
        "sobre",
        [
            "que es cedemi",
            "quienes son",
            "sobre cedemi",
            "informacion institucional",
        ],
    ),
]

GREETINGS = {
    "hola",
    "buenas",
    "buenos dias",
    "buenas tardes",
    "buenas noches",
    "menu",
    "inicio",
    "ayuda",
    "start",
}

PUNCTUATION = ".,;:!¡?¿()[]{}\"'«»"


@lru_cache(maxsize=1)
def load_data() -> Tuple[dict, dict]:
    with open(config.DATA_DIR / "clinica.json", encoding="utf-8") as f:
        clinica = json.load(f)
    with open(config.DATA_DIR / "respuestas.json", encoding="utf-8") as f:
        respuestas = json.load(f)
    return clinica, respuestas


def normalize(text: str) -> str:
    text = (text or "").strip().lower()
    text = unicodedata.normalize("NFD", text)
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def contains_keyword(text: str, keyword: str) -> bool:
    if not keyword:
        return False

    words = keyword.split()
    pattern = r"\s+".join(
        r"\b" + re.escape(word) + r"\w*" for word in words
    )
    return re.search(pattern, text) is not None


def build_context(clinica: dict) -> Dict[str, str]:
    ubicacion = clinica["ubicacion"]
    horario = clinica["horario"]
    plataformas = clinica["plataformas"]
    institucional = clinica["institucional"]

    return {
        "nombre": clinica["nombre"],
        "descripcion": clinica["descripcion"],
        "fundacion": clinica["fundacion"],
        "calle": ubicacion["calle"],
        "piso": ubicacion["piso"],
        "barrio": ubicacion["barrio"],
        "ciudad": ubicacion["ciudad"],
        "canton": ubicacion["canton"],
        "provincia": ubicacion["provincia"],
        "direccion": (
            f'{ubicacion["calle"]}, {ubicacion["piso"]}, '
            f'{ubicacion["ciudad"]}, cantón {ubicacion["canton"]}, '
            f'{ubicacion["provincia"]}'
        ),
        "referencia": ubicacion["referencia"],
        "mapa": ubicacion["mapa"],
        "horario_entre_semana": horario["entre_semana"],
        "horario_fin_de_semana": horario["fin_de_semana"],
        "horario_feriados": horario["feriados"],
        "plataforma_lab_nombre": plataformas["laboratorio"]["nombre"],
        "plataforma_lab_desc": plataformas["laboratorio"]["descripcion"],
        "plataforma_lab_url": plataformas["laboratorio"]["url"],
        "plataforma_imagenes_nombre": plataformas["imagenes"]["nombre"],
        "plataforma_imagenes_desc": plataformas["imagenes"]["descripcion"],
        "plataforma_imagenes_url": plataformas["imagenes"]["url"],
        "mision": institucional["mision"],
        "vision": institucional["vision"],
        "principios": "\n".join(f"- {p}" for p in institucional["principios"]),
        "tema": "",
    }


def is_greeting(text: str) -> bool:
    words = [word.strip(PUNCTUATION) for word in text.split()]
    words = [word for word in words if word]
    if not words:
        return False
    return text in GREETINGS or words[0] in GREETINGS


def find_service(text: str, clinica: dict) -> Optional[dict]:
    best = None
    best_score = 0

    for servicio in clinica["servicios"]:
        for categoria in servicio["categorias"]:
            for item in categoria["items"]:
                candidates = [item["nombre"]] + item.get("alias", [])
                for candidate in candidates:
                    normalized = normalize(candidate)
                    if contains_keyword(text, normalized):
                        score = len(normalized)
                        if score > best_score:
                            best_score = score
                            best = {
                                "tipo": "item",
                                "servicio": servicio,
                                "categoria": categoria,
                                "item": item,
                            }

    if best:
        return best

    best_score = 0
    for servicio in clinica["servicios"]:
        for categoria in servicio["categorias"]:
            for keyword in categoria.get("keywords", []):
                normalized = normalize(keyword)
                if contains_keyword(text, normalized):
                    score = len(normalized)
                    if score > best_score:
                        best_score = score
                        best = {
                            "tipo": "categoria",
                            "servicio": servicio,
                            "categoria": categoria,
                        }

    if best:
        return best

    for servicio in clinica["servicios"]:
        for keyword in servicio.get("keywords", []):
            if contains_keyword(text, normalize(keyword)):
                return {"tipo": "servicio", "servicio": servicio}

    return None


def detect_intent(text: str) -> Optional[str]:
    if not text:
        return "no_texto"

    if text in MENU_OPTIONS:
        return MENU_OPTIONS[text]

    option = text.strip(PUNCTUATION)
    if option in MENU_OPTIONS:
        return MENU_OPTIONS[option]

    for intent in (
        "emergencia",
        "consejo_medico",
        "interpretacion",
        "humano",
        "privacidad",
    ):
        if any(contains_keyword(text, keyword) for keyword in KEYWORDS[intent]):
            return intent

    for intent in CONFIRM_TOPICS:
        if any(contains_keyword(text, keyword) for keyword in KEYWORDS[intent]):
            return intent

    for intent, keywords in INFO_INTENTS:
        if any(contains_keyword(text, keyword) for keyword in keywords):
            return intent

    return None


def build_service_reply(service: dict, context: dict, respuestas: dict) -> str:
    if service["tipo"] == "item":
        template_key = (
            "servicio_item_orina"
            if service["item"]["nombre"] == "Cultivos de orina"
            else "servicio_item"
        )
        return respuestas[template_key].format(
            **context,
            servicio=service["servicio"]["nombre"],
            categoria=service["categoria"]["nombre"],
            item=service["item"]["nombre"],
        )

    if service["tipo"] == "categoria":
        items = "\n".join(f"➡️ {item['nombre']}" for item in service["categoria"]["items"])
        return respuestas["servicio_categoria"].format(
            **context,
            servicio=service["servicio"]["nombre"],
            categoria=service["categoria"]["nombre"],
            items=items,
        )

    categorias = "\n\n".join(
        "🔹 *{nombre}*\n{items}".format(
            nombre=categoria["nombre"],
            items="\n".join(f"➡️ {item['nombre']}" for item in categoria["items"]),
        )
        for categoria in service["servicio"]["categorias"]
    )
    resumen = service["servicio"].get("resumen", "")
    if resumen:
        resumen = f"{resumen}\n\n"

    nota = service["servicio"].get("nota", "")
    if nota:
        nota = f"\n\n{nota}"

    return respuestas["servicio_general"].format(
        **context,
        servicio=service["servicio"]["nombre"],
        resumen=resumen,
        categorias=categorias,
        nota=nota,
    )


def build_reply(text: str) -> str:
    return resolve_reply(text)[1]


def resolve_reply(text: str) -> tuple[str, str]:
    clinica, respuestas = load_data()
    context = build_context(clinica)
    normalized = normalize(text)

    intent = detect_intent(normalized)

    if intent is None:
        service = find_service(normalized, clinica)
        if service:
            return "servicio", build_service_reply(service, context, respuestas)

        if any(contains_keyword(normalized, keyword) for keyword in KEYWORDS["servicios"]):
            intent = "servicios"
        elif is_greeting(normalized):
            intent = "bienvenida"
        else:
            intent = "fallback"

    context["tema"] = CONFIRM_TOPICS.get(intent, "")
    if intent in CONFIRM_TOPICS:
        template = respuestas["confirmar"]
    else:
        template = respuestas.get(intent, respuestas["fallback"])

    try:
        return intent, template.format(**context)
    except KeyError:
        logger.exception("Plantilla con marcador desconocido: %s", intent)
        return "fallback", respuestas["fallback"].format(**context)
