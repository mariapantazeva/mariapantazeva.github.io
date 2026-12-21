from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Frame, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
import os
HERE=os.path.dirname(os.path.abspath(__file__))
G=os.path.join(HERE,'..','assets','fonts')+'/'
pdfmetrics.registerFont(TTFont('Lora',G+'Lora-Variable.ttf'))
pdfmetrics.registerFont(TTFont('LoraI',G+'Lora-Italic-Variable.ttf'))
pdfmetrics.registerFont(TTFont('CG',G+'cormorant-garamond-700normal.ttf'))
pdfmetrics.registerFont(TTFont('MK',G+'marck-script-400normal.ttf'))
W,H=A4
GREEN=HexColor('#2F5A45');TER=HexColor('#9A4A26');TXT=HexColor('#3A2A22');GOLD=HexColor('#B8893E')
IMG=os.path.join(HERE,'..','assets','podarok')+'/'
body=ParagraphStyle('b',fontName='Lora',fontSize=10.6,leading=15.2,textColor=TXT,spaceAfter=6)
lead=ParagraphStyle('l',parent=body,fontName='LoraI',fontSize=11.2,leading=16.5,textColor=TER)
h1=ParagraphStyle('h1',fontName='CG',fontSize=30,leading=34,textColor=GREEN,alignment=1,spaceAfter=10)
h2=ParagraphStyle('h2',fontName='CG',fontSize=19,leading=22,textColor=GREEN,spaceBefore=8,spaceAfter=2)
dt=ParagraphStyle('dt',fontName='LoraI',fontSize=10.5,leading=14,textColor=TER,spaceAfter=4)
def page_bg(c,img): c.drawImage(IMG+img,0,0,W,H)
def flow(c,items,top=H-110,bottom=80):
  f=Frame(72,bottom,W-144,top-bottom,showBoundary=0,leftPadding=0,rightPadding=0)
  rest=f.addFromList(items,c)
  if items: print('OVERFLOW',len(items))
def footer(c,n):
  c.setFont('LoraI',8.5);c.setFillColor(HexColor('#8A7565'))
  c.drawString(82,42,f'Мария Пантазьева · Твои месяцы 2027 · {n}')
def month(title,dates,text,do,dont):
  return [Paragraph(title,h2),Paragraph(dates,dt),Paragraph(text,body),
          Paragraph(f'<font color="#2F5A45"><b>Что делать.</b></font> {do}',body),
          Paragraph(f'<font color="#9A4A26"><b>Чего не делать.</b></font> {dont}',body)]

import sys
sys.path.insert(0,HERE)
from data import S
from year import Y
from horse_data import HORSE
S['Лошадь']=HORSE
ONLY=sys.argv[1] if len(sys.argv)>1 else None
for sign,D in S.items():
  if ONLY and D['file']!=ONLY: continue
  D['sign']=sign
  OUT=os.path.join(HERE,'out'); os.makedirs(OUT,exist_ok=True)
  c=canvas.Canvas(f'{OUT}/Podarok_{D["file"]}_2027.pdf',pagesize=A4)
  c.setTitle('Твои месяцы 2027 · '+sign+' · Мария Пантазьева')
  # cover
  page_bg(c,'i-000.jpg')
  c.setFillColor(HexColor('#F7F0E4'));c.setStrokeColor(GOLD);c.setLineWidth(0.8);c.roundRect(W-300,H-178,250,118,10,fill=1,stroke=1)
  c.setFillColor(TER);c.setFont('Lora',10);c.drawCentredString(W-175,H-82,'П О Д А Р О К')
  c.setFillColor(GREEN);c.setFont('CG',32);c.drawCentredString(W-175,H-120,'Твои месяцы 2027')
  c.setFillColor(TER);c.setFont('LoraI',16);c.drawCentredString(W-175,H-150,D['sign'])
  c.setFillColor(GREEN);c.setFont('LoraI',11);c.drawString(60,78,'Автор: Мария Пантазьева')
  c.showPage()
  if D['file'] in Y:
    YD=Y[D['file']]
    page_bg(c,'i-001.jpg')
    items=[Paragraph('Каким будет твой 2027',h1),Paragraph(YD['lead'],lead)]
    for t,x in YD['blocks']:
      items+=[Paragraph(t,h2),Paragraph(x,body)]
    items+=[Spacer(1,8),Paragraph(f'<font color="#9A4A26"><b>Совет на год.</b></font> {YD["advice"]}',ParagraphStyle('adv',parent=lead,fontSize=12,leading=17.5,spaceBefore=6))]
    flow(c,items);footer(c,1);c.showPage()
    off=1
  else: off=0
  # p1
  page_bg(c,'i-001.jpg')
  items=[Paragraph(f'{D["sign"]} в году Козы',h1),Paragraph(D['intro'],lead),Paragraph('Твои лучшие месяцы',ParagraphStyle('x',parent=h1,fontSize=24,leading=28,spaceBefore=6))]
  for m in D['best']: items+=month(*m)
  flow(c,items);footer(c,1+off);c.showPage()
  page_bg(c,'i-001.jpg')
  items=[Paragraph('Месяцы осторожности',ParagraphStyle('x',parent=h1,fontSize=24,leading=28))]
  for m in D['care']: items+=month(*m)
  flow(c,items);footer(c,2+off);c.showPage()
  # end
  page_bg(c,'end-000.jpg')
  endst=ParagraphStyle('e',parent=body,alignment=1,fontSize=11.5,leading=17.5)
  items=[Paragraph('А дальше?',h1),
  Paragraph(f'Это картина по году рождения, она общая для '+D['plural']+'. В твоей полной карте есть ещё месяц, день и час рождения: они могут усилить или смягчить каждый из этих месяцев.',endst),
  Paragraph('В годовом разборе я смотрю каждый месяц 2027 года по твоей полной дате рождения: деньги и работа, отношения, хорошие даты и даты, когда лучше переждать, и отвечаю на твой главный вопрос на год.',endst),
  Paragraph('<font color="#9A4A26"><b>Напиши мне слово РАЗБОР</b></font><br/>до Нового года беру 5 человек',ParagraphStyle('c',parent=endst,fontName='Lora',fontSize=14,leading=21,spaceBefore=8)),
  Paragraph('Телеграм-канал: t.me/bazi_pantazeva<br/>Инстаграм: @maria_pantazeva<br/>Сайт: mariapantazeva.github.io',ParagraphStyle('k',parent=endst,fontName='LoraI',textColor=GREEN,spaceBefore=12))]
  flow(c,items,top=H-330,bottom=90);c.showPage()
  c.save()