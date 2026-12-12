from app import gemini_client as gc
from app.main import app
from fastapi.testclient import TestClient

def test_detalle_prompt(monkeypatch):
    monkeypatch.setattr(gc,'modo_demo',lambda:False)
    def generate(parts,schema):
        assert '40 y 80' in parts[0] and '3 a 5 niveles' in parts[0] and 'fórmulas' in parts[0]
        return schema(nodos=[dict(id='a',concepto='Datos',descripcion='Datos')],conexiones=[])
    monkeypatch.setattr(gc,'_generar_json',generate)
    assert gc.generar_mapa_conocimiento('Estadística','Apuntes', ['Datos']).nodos[0].id=='a'

def test_ampliar_rama_endpoint(monkeypatch):
    monkeypatch.setattr(gc,'modo_demo',lambda:False)
    old=gc.MapaConocimiento(nodos=[dict(id='a',concepto='Frecuencias',descripcion='Datos'),dict(id='b',concepto='Frecuencia absoluta',descripcion='Conteo',padre_id='a')],conexiones=[dict(origen='a',destino='b')],ruta_recomendada=['a','b'])
    def generate(parts,schema):
        assert 'Frecuencias' in parts[0]
        return schema(nodos=[dict(id='a',concepto='Frecuencia relativa',descripcion='fi/n'),dict(id='c',concepto='Frecuencia porcentual',descripcion='hi×100',padre_id='a'),dict(id='d',concepto='Frecuéncia absoluta',descripcion='Duplicado')],conexiones=[dict(origen='a',destino='c')])
    monkeypatch.setattr(gc,'_generar_json',generate)
    r=TestClient(app).post('/api/mapa-conocimiento',json=dict(curso='Estadística',mapa=old.model_dump(),nodo_id='a'))
    assert r.status_code==200, r.text
    m=gc.MapaConocimiento.model_validate(r.json())
    assert m.nodos[:2]==old.nodos and m.conexiones[0]==old.conexiones[0]
    assert len(m.nodos)==4 and m.nodos[2].padre_id=='a' and m.nodos[3].padre_id==m.nodos[2].id
    assert m.nodos[2].id not in {'a','b'}

def test_ampliar_ciclo(monkeypatch):
    monkeypatch.setattr(gc,'modo_demo',lambda:False)
    old=gc.MapaConocimiento(nodos=[dict(id='r',concepto='Rama',descripcion='R')],conexiones=[])
    monkeypatch.setattr(gc,'_generar_json',lambda p,s:s(nodos=[dict(id='a',concepto='A',descripcion='a',padre_id='b'),dict(id='b',concepto='B',descripcion='b',padre_id='a')],conexiones=[]))
    m=gc.ampliar_rama_conocimiento('Curso','',[],old,'r')
    assert all(n.padre_id=='r' for n in m.nodos[1:])
