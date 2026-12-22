import json
W,H=12192000,6858000; M=457200; CW=W-2*M
GROUND="F6F4EF"; INK="14213D"; NAVY="0B1F3A"; MUTED="5B6573"; CARD="FFFFFF"
SERIES="7F93B2"; BASE="C2C7CF"; ACC="C46A00"; EYE="9A4F00"; HAIR="C9CFD8"; GOLD="F2A541"; TINT="E4E9F0"
HF="Georgia"; BF="Arial"
P=[]

# ---- text measuring (moved from deck_kit.py): conservative character-width estimate used by every fit check
INSET=182880          # left+right text inset
VPAD=120000           # top+bottom air the engine wants beyond the lines
def char_w(size,font=BF,bold=False):
    k=0.50 if font==HF else (0.56 if bold else 0.52)
    return size*12700*k
def lines_of(text,size,width,font=BF,bold=False,ls=0):
    usable=width-INSET; out=0
    for para in str(text).split("\n"):
        words=para.split(" "); cur=0; n=1
        for wd in words:
            wlen=(len(wd)+1)*(char_w(size,font,bold)+ls*12700)
            if cur+wlen>usable and cur>0: n+=1; cur=wlen
            else: cur+=wlen
        out+=n
    return out
def add(**k): P.append(k)
def tb(s,x,y,cx,cy,text=None,size=14,color=INK,bold=False,font=BF,align="left",paras=None,ls=None):
    d=dict(op="add_text_box",slide=s,x=int(x),y=int(y),cx=int(cx),cy=int(cy),color=color,sizePt=size,fontFamily=font,bold=bold,align=align)
    if paras: d["paragraphs"]=paras
    else: d["text"]=text
    if ls: d["letterSpacingPt"]=ls
    P.append(d)
def sh(s,preset,x,y,cx,cy,fill,text=None,paras=None,size=14,color=INK,bold=False,align="left",line=None,lw=None,shadow=None):
    d=dict(op="add_shape",slide=s,preset=preset,x=int(x),y=int(y),cx=int(cx),cy=int(cy),fill=fill)
    if text is not None or paras:
        d.update(color=color,sizePt=size,fontFamily=BF,bold=bold,align=align)
        if paras: d["paragraphs"]=paras
        else: d["text"]=text
    if line: d["line"]=line; d["lineWidth"]=lw or 28575
    if shadow: d["shadow"]=shadow
    P.append(d)
SHD={"color":INK,"alpha":12}
def card(s,x,y,cx,cy,line=None): sh(s,"rect",x,y,cx,cy,CARD,line=line,shadow=SHD)
def header(s,eyebrow,title,sub):
    tb(s,M,330000,CW,300000,eyebrow,12,EYE,True,ls=2)
    tb(s,M,560000,CW,830000,title,24,INK,False,HF)
    tb(s,M,1400000,CW,380000,sub,14,MUTED)
def source(s,t): tb(s,M,6150000,CW,300000,t,11,MUTED)
def notes(s,t): add(op="set_notes",slide=s,text=t)
def tile(s,x,y,cx,cy,fig,lab,hl=False,figc=None):
    sh(s,"rect",x,y,cx,cy,CARD,paras=[{"text":fig,"sizePt":30,"bold":True,"color":figc or (ACC if hl else NAVY)},{"text":lab,"sizePt":13,"color":INK}],line=ACC if hl else None,shadow=SHD)

O=12
# bar helper
def hbars(s,x,y,cx,cy,title,items,maxv,fmt,hl,labw=2300000):
    card(s,x,y,cx,cy)
    tb(s,x+150000,y+110000,cx-300000,380000,title,15,INK,True)
    bx=x+150000+labw+100000; valw=800000; bw=cx-(bx-x)-valw-150000
    rh=min(480000,int((cy-650000)/len(items))); ry0=y+600000
    sh(s,"rect",bx,ry0,9525,rh*len(items),"8A94A3")
    for j,(lab,v) in enumerate(items):
        ry=ry0+j*rh
        tb(s,x+150000,ry,labw,rh,lab,12,INK,align="right")
        L=max(int(bw*v/maxv),12000)
        base=lab.lower().startswith("without")   # Rule 45: the no-Cowork baseline is grey, the scenarios blue
        sh(s,"rect",bx,ry+110000,L,rh-220000,ACC if hl(lab) else (BASE if base else SERIES))
        tb(s,bx+L+50000,ry,valw,rh,fmt(v),12,MUTED if base else INK,not base)

def h2(s,eyebrow,title,sub): header(s,eyebrow,title,sub)
R=75; T=1857.38; HRS=918.80
rows=[("Voice of the Customer",50,270.15,316.45,8),("Customer Needs & Insights",30,69.81,128.46,8),("CRM & Sales Data Mgmt",25,176.41,143.85,7),
("Dashboards & Visualization",16,26.50,187.80,6),("Adoption & Engagement",7,16.61,87.21,5),("AI Strategy & Sub-Categories",6,49.98,424.57,5)]
def k(v): return f"${v/1000:.1f}K"
SL={}  # slide -> patches
def start(i):
    global P; P=SL.setdefault(i,[])
INIT=[{"op":"add_slide"} for _ in range(12)]+[{"op":"set_slide_background","fill":GROUND,"slides":list(range(O,O+12))}]

