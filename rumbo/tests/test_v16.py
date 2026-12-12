from datetime import date, timedelta
from fastapi.testclient import TestClient
from app import gemini_client as gc
from app.main import app
from app.models import Silabo, Evaluacion
from app.planner import generar_plan


def test_modalidad_plan():
    today = date.today()
    s = Silabo(curso='Estadística', evaluaciones=[Evaluacion(nombre='Oral', fecha=(today+timedelta(days=3)).isoformat(), modalidad='oral')])
    p = generar_plan(s,today)
    assert p['evaluaciones'][0]['modalidad']=='oral'
    assert p['plan'][-1]['items'][0]['modalidad']=='oral'


def test_new_routes(monkeypatch):
    monkeypatch.setattr(gc,'modo_demo',lambda:True)
    c=TestClient(app)
    pdf=('archivo.pdf',b'demo','application/pdf')
    r=c.post('/api/apuntes',files=[('archivos',pdf)],data={'previos':'[]','temas':'Semana 1: Integrales'})
    assert r.status_code==200 and r.json()['apuntes'][0]['formulas']
    r=c.post('/api/feedback',files=[('archivos',pdf),('rubricas',pdf)],data={'consigna':'Criterios'})
    assert r.status_code==200 and 'nota_estimada' in r.json()
    assert c.post('/api/oral',data={'pregunta':'Explica la media'}).status_code==400
    r=c.post('/api/oral',data={'pregunta':'Explica la media','respuesta':'Promedio'})
    assert r.status_code==200 and 'nota' in r.json()
    r=c.post('/api/ejercicios',json={'curso':'Estadística','n':1,'modalidad':'oral'})
    assert r.status_code==200 and len(r.json()['ejercicios'])==1
