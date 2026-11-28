from pathlib import Path
from bs4 import BeautifulSoup
import io,base64,re
from matplotlib.mathtext import math_to_image
from matplotlib.font_manager import FontProperties
from weasyprint import HTML,CSS
import subprocess
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'report/report.html'
subprocess.run(['pandoc','report.md','--standalone','--mathml','--toc','--toc-depth=2','--number-sections','--css=print.css','-o','report.html'],cwd=p.parent,check=True)
soup=BeautifulSoup(p.read_text(),'html.parser')
for n,caption in enumerate(soup.find_all('figcaption'),1):
 caption.insert(0,f'그림 {n}: ')

for m in soup.find_all('math'):
 tex=m.find('annotation').text
 buf=io.BytesIO()
 try: math_to_image('$'+tex+'$',buf,prop=FontProperties(size=10),format='svg')
 except Exception as e:raise RuntimeError(tex) from e
 data=buf.getvalue();svg=BeautifulSoup(data,'xml').svg
 im=soup.new_tag('img');im['src']='data:image/svg+xml;base64,'+base64.b64encode(data).decode();im['class']='formula';im['alt']=tex
 im['style']='width:'+svg['width']+';height:'+svg['height']+';vertical-align:middle;display:inline-block;max-width:none'
 m.replace_with(im)
# An actual source-derived PDF; no independent PDF text patches.
p.write_text(str(soup))
css=CSS(string='''@page{size:A4;@bottom-center{content:counter(page);font-size:8pt}}#TOC{break-after:page}img.formula{max-height:none!important}h1,h2,h3{break-after:avoid}tr{break-inside:avoid}''')
HTML(filename=str(p)).write_pdf(str(ROOT/'report/report.pdf'),stylesheets=[css])
print('Created',ROOT/'report/report.pdf')
