from app.router import build_reply


def test_saludo_muestra_menu():
    reply = build_reply("hola")
    assert "CEDEMI" in reply
    assert "Menú Principal" in reply


def test_saludo_con_puntuacion():
    assert "Menú Principal" in build_reply("hola!")


def test_menu_numerico_servicios():
    assert "Laboratorio clínico automatizado" in build_reply("1")


def test_menu_numerico_con_punto():
    assert "Laboratorio clínico automatizado" in build_reply("1.")


def test_horario():
    reply = build_reply("¿A qué hora abren?")
    assert "07:00" in reply
    assert "17:30" in reply
    assert "12:30" in reply


def test_atencion_domingos():
    assert "08:00 a 12:30" in build_reply("¿Atienden los domingos?")


def test_ubicacion():
    reply = build_reply("¿Dónde están ubicados?")
    assert "Luis Cordero" in reply
    assert "Hospital de Machachi" in reply


def test_servicios_general():
    reply = build_reply("¿Qué servicios ofrecen?")
    assert "Estudios de RX corporales" in reply
    assert "Estudios de RX dentales" in reply


def test_laboratorio_general():
    assert "Análisis rutinarios" in build_reply("¿Qué exámenes de laboratorio realizan?")


def test_examen_de_sangre():
    assert "Hematología" in build_reply("¿Realizan exámenes de sangre?")


def test_hormonas():
    assert "Hormonas" in build_reply("¿Hacen pruebas hormonales?")


def test_cultivos():
    assert "Cultivos de orina" in build_reply("¿Realizan cultivos?")


def test_examen_general_orina_no_inventado():
    reply = build_reply("¿Hacen examen de orina?")
    assert "Cultivos de orina" in reply
    assert "confirma con el personal" in reply


def test_papanicolau():
    assert "Papanicolau" in build_reply("¿Hacen Papanicolau?")


def test_ecografia_embarazo():
    reply = build_reply("¿Hacen ecografías para embarazadas?")
    assert "Control del embarazo" in reply


def test_ecografia_transvaginal():
    assert "Ecografía transvaginal" in build_reply("¿Realizan ecografía transvaginal?")


def test_doppler_miembros_inferiores():
    assert "miembros inferiores" in build_reply("¿Hacen Doppler de miembros inferiores?")


def test_ecografia_de_mama():
    assert "Ecografía de mama" in build_reply("¿Realizan ecografía de mama?")


def test_rayos_x_general():
    assert "Radiografías corporales" in build_reply("¿Realizan radiografías?")


def test_radiografia_torax():
    assert "Radiografía de tórax" in build_reply("¿Hacen radiografías de tórax?")


def test_radiografia_columna():
    assert "Radiografía de columna" in build_reply(
        "¿Puedo hacerme una radiografía de la columna?"
    )


def test_radiografia_panoramica():
    assert "Rx panorámica" in build_reply("¿Tienen radiografía panorámica?")


def test_audiometria():
    assert "Audiometría" in build_reply("¿Realizan audiometrías?")


def test_complementarios():
    assert "Estudios complementarios" in build_reply(
        "¿Qué exámenes complementarios ofrecen?"
    )


def test_atencion_domicilio():
    assert "domicilio" in build_reply("¿Realizan exámenes a domicilio?").lower()


def test_resultados_laboratorio():
    assert "cedemi.labintweb.com" in build_reply("¿Dónde reviso mis resultados?")


def test_imagenes_rayos_x():
    assert "visualmedica.com" in build_reply("¿Cómo veo mis rayos X?")


def test_precios_no_inventados():
    reply = build_reply("¿Cuánto cuesta una ecografía?")
    assert "No tengo información sobre los precios" in reply
    assert "personal de CEDEMI" in reply


def test_preparacion_no_inventada():
    reply = build_reply("¿Necesito prepararme para un examen de sangre?")
    assert "preparación" in reply
    assert "personal de CEDEMI" in reply


def test_seguros_no_inventados():
    reply = build_reply("¿Aceptan seguros?")
    assert "seguros médicos" in reply
    assert "personal de CEDEMI" in reply


def test_telefono_no_inventado():
    reply = build_reply("¿Cuál es el teléfono?")
    assert "número telefónico" in reply
    assert "personal de CEDEMI" in reply


def test_mision():
    assert "diagnóstico médico" in build_reply("¿Cuál es la misión?")


def test_vision():
    assert "cantón Mejía" in build_reply("¿Cuál es su visión?")


def test_emergencia():
    assert "Hospital de Machachi" in build_reply("es una emergencia")


def test_cobertura_no_inventada():
    reply = build_reply("¿Cuál es su cobertura?")
    assert "cobertura geográfica" in reply
    assert "personal de CEDEMI" in reply


def test_no_interpreta_sintomas():
    reply = build_reply("tengo dolor de abdomen")
    assert "No puedo interpretar síntomas" in reply
    assert "profesional de salud" in reply


def test_no_interpreta_resultados():
    reply = build_reply("¿Qué significa mi resultado?")
    assert "No puedo interpretar resultados" in reply
    assert "profesional de salud" in reply


def test_no_recomienda_medicamentos():
    reply = build_reply("¿Puedo tomar un medicamento?")
    assert "No puedo interpretar síntomas" in reply
    assert "recomendar medicamentos" in reply


def test_humano():
    reply = build_reply("quiero hablar con un humano")
    assert "recepción" in reply
    assert "no transfiere" in reply


def test_fallback():
    assert "No entendí" in build_reply("xyz")


def test_texto_vacio():
    assert "solo puedo leer mensajes de texto" in build_reply("")
