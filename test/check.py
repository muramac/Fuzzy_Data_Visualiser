import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from viewer import TermPlot
from math import exp
from tempfile import TemporaryDirectory

plot=TermPlot()
plot.load(Path(__file__).resolve().parents[1]/"grid.csv")
if not __debug__: raise RuntimeError("Запустите проверку без -O")
assert plot.x==[i/2 for i in range(-20,81)] and set(plot.data)=={"тепло","холодно","жарко"}
err=max(abs(plot.data["тепло"][x]-exp(-(x-20)**2/50)) for x in plot.x)
assert err<=1e-9
for x in plot.x:
    assert abs(plot.data["холодно"][x]-min(1,max(0,(20-x)/15)))<1e-9
    assert abs(plot.data["жарко"][x]-min(1,max(0,(x-20)/15)))<1e-9
with TemporaryDirectory() as folder:
    tmp=Path(folder)
    plot.render(tmp/"test.png",25)
    cases = [
        ("", "Ожидается хотя бы один терм"),
        ("a,1,2", "Недопустимая степень"),
        ("a,0,1\na,0,0", "Некорректная или повторная координата"),
        ("a,0,0\na,1,1\nb,0,1", "Неполная сетка"),
    ]
    for case, reason in cases:
        path=tmp/"bad.csv"
        path.write_text("term,x,mu\n"+case+"\n",encoding="utf8")
        try:
            TermPlot().load(path)
        except ValueError as exc:
            if str(exc) != reason:
                raise AssertionError((reason,str(exc))) from exc
        else:
            raise AssertionError(case)
        print("CSV_REJECT_OK",reason)
print("CSV_OK",len(plot.x)*3, "max gaussian error",err)
