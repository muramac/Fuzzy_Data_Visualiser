"""Smoke tests on a clean demo DB. Replaces the temperature grid."""
import os
from pathlib import Path
from streamlit.testing.v1 import AppTest

if not os.environ.get("DATABASE_URL"):
    raise SystemExit("Задайте DATABASE_URL отдельной демонстрационной базы")
if not __debug__:
    raise SystemExit("Запускайте без -O")
app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),default_timeout=60).run()

def check():
    assert not app.exception and not app.error,(app.exception,app.error)
    print(app.title[0].value)

check()
assert app.radio[0].options==["Графики","Справочник","Генерация"]
assert app.metric[0].value=="0.606531"
app.slider[0].set_value(30.).run()
assert app.metric[0].label=="жарко"
for page in ["Справочник","Генерация"]:
    app.radio[0].set_value(page).run()
    check()
    if page=="Генерация":
        app.button[0].click().run()
        check()
        assert "303" in app.subheader[0].value
print("UI_OK")

