from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_pagina_web_carga():
    response = client.get("/")
    assert response.status_code == 200
    assert "CEDEMI" in response.text
    assert "/demo" in response.text
    assert "menu-bar" in response.text
    assert "Menú Principal" in response.text
    assert 'id="menuOverlay"' in response.text
    assert 'id="menuSheet"' in response.text
    assert 'id="menuServicesView"' in response.text
    assert 'data-submenu="servicios"' in response.text
    assert "Toca para seleccionar un elemento" in response.text


def test_demo_responde_horario():
    response = client.post("/demo", json={"message": "horario"})
    assert response.status_code == 200
    assert "07:00" in response.json()["reply"]


def test_demo_responde_saludo():
    response = client.post("/demo", json={"message": "hola"})
    assert response.status_code == 200
    assert "Menú Principal" in response.json()["reply"]


def test_demo_texto_vacio():
    response = client.post("/demo", json={"message": ""})
    assert response.status_code == 200
    assert "solo puedo leer mensajes de texto" in response.json()["reply"]
