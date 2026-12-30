import csv, sys, math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
class TermPlot:
    def load(self,path):
        self.data={}
        with open(path,encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                x,y=float(row['x']),float(row['mu'])
                if not math.isfinite(x) or x in self.data.get(row['term'],{}): raise ValueError('Некорректная или повторная координата')
                if not 0<=y<=1: raise ValueError('Недопустимая степень')
                self.data.setdefault(row['term'],{})[x]=y
        if not self.data: raise ValueError("Ожидается хотя бы один терм")
        self.x=sorted(set.union(*(set(series) for series in self.data.values())))
        if len(self.x)<2 or any(len(s)!=len(self.x) for s in self.data.values()): raise ValueError('Неполная сетка')
    def render(self,path,point=25):
        if not math.isfinite(point): raise ValueError("Нужна конечная температура")
        im=Image.new('RGB',(1580,720+68*((len(self.data)-1)//3)),'white')
        g=ImageDraw.Draw(im)
        for name in ('arial.ttf','DejaVuSans.ttf','LiberationSans-Regular.ttf'):
            try:
                font=ImageFont.truetype(name,34)
                break
            except OSError:
                continue
        else:
            raise OSError("Установите Arial, DejaVu Sans или Liberation Sans")
        def label(x,y,t,col='#13263b',anchor='mm'):
            g.text((x,y),t,font=font,fill=col,anchor=anchor)
        X=lambda x:130+1380*(x-self.x[0])/(self.x[-1]-self.x[0])
        Y=lambda y:495-425*y
        for i in range(6):
            y=Y(i/5)
            g.line((130,y,1510,y),'#c4ccd4',2)
            label(83,y,f'{i/5:g}'.replace('.',','))
        for i in range(11):
            x=self.x[round(i*(len(self.x)-1)/10)]
            g.line((X(x),70,X(x),495),'#d0d5da',2)
            label(X(x),535,f'{x:g}')
        label(65,30,'μ(x)')
        label(810,590,'Значение')
        p=min(self.x,key=lambda x:abs(x-point))
        g.line((X(p),65,X(p),495),'#475569',3)
        label(X(p),32,f'{p:g}')
        for j,(term,s) in enumerate(sorted(self.data.items(),key=lambda item:max(self.x,key=item[1].get))):
            color=['#175cac','#007550','#b33e18'][j%3]
            g.line([(X(x),Y(s[x])) for x in self.x],color,7)
            g.ellipse((X(p)-11,Y(s[p])-11,X(p)+11,Y(s[p])+11),fill=color)
            label(285+(j%3)*500,664+68*(j//3),term+'   '+f'{s[p]:.4f}'.replace('.',','),color)
        im.save(path)
if __name__=='__main__':
    plot=TermPlot()
    plot.load('grid.csv')
    plot.render('terms.png',float(sys.argv[1]) if len(sys.argv)>1 else 25)
