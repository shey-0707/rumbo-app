from datetime import date

from app.models import Evaluacion, Silabo, TemaSemana
from app.planner import generar_plan

HOY = date(2026, 12, 9)


def silabo(fecha_parcial="2026-12-21", temas=None):
    return Silabo(
        curso="Test",
        evaluaciones=[Evaluacion(nombre="Parcial", fecha=fecha_parcial, peso_pct=30, temas=temas or [])],
        temario_semanal=[TemaSemana(semana=i, tema=f"T{i}") for i in range(1, 5)],
    )


def test_ultimo_dia_es_simulacro_y_nada_despues_del_examen():
    r = generar_plan(silabo(), HOY)
    assert r["plan"][-1]["fecha"] == "2026-12-20"
    assert r["plan"][-1]["items"][-1]["tipo"] == "simulacro"
    assert all(p["fecha"] < "2026-12-21" for p in r["plan"])


def test_todos_los_temas_se_estudian_una_vez():
    r = generar_plan(silabo(), HOY)
    estudiados = [i["tema"] for p in r["plan"] for i in p["items"] if i["tipo"] == "estudio"]
    assert sorted(estudiados) == ["T1", "T2", "T3", "T4"]


def test_repasos_nunca_van_antes_que_el_estudio_ni_en_o_despues_del_simulacro():
    r = generar_plan(silabo(), HOY)
    primer = {}
    for p in r["plan"]:
        for i in p["items"]:
            if i["tipo"] == "estudio":
                primer[i["tema"]] = p["fecha"]
            if i["tipo"] == "repaso":
                assert p["fecha"] > primer[i["tema"]]
                assert p["fecha"] < "2026-12-20"


def test_sin_fecha_se_avisa_y_no_se_inventa():
    r = generar_plan(silabo(fecha_parcial=None), HOY)
    assert r["plan"] == [] and any("fecha" in a for a in r["avisos"])


def test_un_solo_dia_solo_simulacro():
    r = generar_plan(silabo(fecha_parcial="2026-12-10"), HOY)
    assert [i["tipo"] for p in r["plan"] for i in p["items"]] == ["simulacro"]


def test_examen_hoy_o_pasado():
    assert generar_plan(silabo(fecha_parcial="2026-12-09"), HOY)["plan"] == []
    assert generar_plan(silabo(fecha_parcial="2026-12-01"), HOY)["evaluaciones"] == []


def test_dificultad_alta_pesa_mas_minutos():
    r = generar_plan(silabo(), HOY, dificultad={"T1": 3, "T2": 1})
    mins = {i["tema"]: i["minutos"] for p in r["plan"] for i in p["items"] if i["tipo"] == "estudio"}
    assert mins["T1"] > mins["T2"]


def test_dos_evaluaciones_no_se_solapan():
    s = silabo()
    s.evaluaciones.append(Evaluacion(nombre="Final", fecha="2027-01-10", temas=["todo el curso"]))
    r = generar_plan(s, HOY)
    final = [i for p in r["plan"] for i in p["items"] if i["evaluacion"] == "Final"]
    assert final and min(p["fecha"] for p in r["plan"] for i in p["items"] if i["evaluacion"] == "Final") > "2026-12-21"
