import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
from app import store


@pytest.fixture
def db(tmp_path):
    store._fallos.clear()
    return store.Sqlite(str(tmp_path / "t.db"))


def reg(db, correo="ana@mail.com", clave="secreto1"):
    return store.registrar(db, {"nombre": "Ana", "correo": correo, "clave": clave, "ciclo": "4.º", "avatar": {"piel": 2, "peinado": 4}})


def test_registro_y_login(db):
    r = reg(db)
    assert r["usuario"]["nombre"] == "Ana" and r["usuario"]["avatar"]["peinado"] == 4
    assert db.uid_de_sesion(r["token"]) == r["usuario"]["id"]
    assert store.entrar(db, "ANA@mail.com ", "secreto1")["usuario"]["id"] == r["usuario"]["id"]


def test_clave_incorrecta_y_duplicado(db):
    reg(db)
    with pytest.raises(store.ErrorUsuario) as e:
        store.entrar(db, "ana@mail.com", "mala")
    assert e.value.codigo == 401
    with pytest.raises(store.ErrorUsuario) as e:
        reg(db)
    assert e.value.codigo == 409


def test_validaciones(db):
    for d in ({"nombre": "", "correo": "a@b.co", "clave": "123456"}, {"nombre": "x", "correo": "malo", "clave": "123456"}, {"nombre": "x", "correo": "a@b.co", "clave": "123"}):
        with pytest.raises(store.ErrorUsuario) as e:
            store.registrar(db, d)
        assert e.value.codigo == 422


def test_limite_intentos(db):
    reg(db)
    for _ in range(6):
        with pytest.raises(store.ErrorUsuario):
            store.entrar(db, "ana@mail.com", "x")
    with pytest.raises(store.ErrorUsuario) as e:
        store.entrar(db, "ana@mail.com", "secreto1")
    assert e.value.codigo == 429


def test_logout_invalida_token(db):
    r = reg(db)
    db.borrar_sesion(r["token"])
    assert db.uid_de_sesion(r["token"]) is None


def test_datos_versionados_y_conflicto(db):
    uid = reg(db)["usuario"]["id"]
    assert db.leer_datos(uid) == (0, {"c": []})
    assert db.escribir_datos(uid, 0, {"c": [{"id": 1}]}) == 1
    with pytest.raises(store.Conflicto) as e:
        db.escribir_datos(uid, 0, {"c": []})
    assert e.value.version == 1 and e.value.datos["c"][0]["id"] == 1
    assert db.escribir_datos(uid, 1, {"c": [{"id": 1}, {"id": 2}]}) == 2


def test_datos_separados_por_usuario(db):
    a = reg(db)["usuario"]["id"]; b = reg(db, "b@mail.com")["usuario"]["id"]
    db.escribir_datos(a, 0, {"c": [{"id": 9}]})
    assert db.leer_datos(b) == (0, {"c": []})


def test_perfil_limpia_avatar():
    p = store.limpiar_perfil({"nombre": " Luz ", "avatar": {"piel": 99, "lentes": 0}})
    assert p["nombre"] == "Luz" and 0 <= p["avatar"]["piel"] < 12 and p["avatar"]["lentes"] is False


def test_firestore_partes_reconstruyen_texto_grande_y_unicode():
    texto = ("Rumbo – aprendizaje 📚\n" * 90000)
    partes = store.Firestore._partes(texto)
    assert len(partes) > 1
    assert all(len(p.encode("ascii")) < 1024 * 1024 for p in partes)
    assert store.Firestore._unir_partes(partes) == texto
