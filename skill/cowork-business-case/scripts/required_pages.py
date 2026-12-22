"""Required pages for every Cowork business case deck.

Loaded into a generator's namespace with exec(open(...).read()) after gen4_head.py,
so it uses the same helpers (tb, sh, card, notes) and the same patch list P.
The spec for these pages is Part 9 of cowork_case_constitution.md. Every figure comes from CASE.

CASE fields (all computed or answered in the session, never typed in by hand):
  industry        e.g. "banking"
  total_hours     assisted hours in the export
  sub_category_count  number of sub-categories in the export
  users           distinct users
  recapture       share of freed time that goes back into the work, 0.5-1.0
  rate            labor rate, $/hour
  priorities      list of dicts, one per priority sub-category, in slide order:
      use          what the group used Cowork for, in plain words ("KYC reviews")
      short        short label for the chain arrow ("KYC")
      kpi          the KPI in the team's words ("overdue KYC reviews")
      move         the modeled monthly move, formatted ("+41 reviews")
  move_suffix     optional, default " a month"; set "" when moves carry their own unit ("10 -> 8.9 days")
      system       system of record ("Client onboarding / KYC system")
      baseline     today's level with its label ("500 overdue (your estimate)")
      target       target at the recapture rate ("+41 reviews a month; cleared in about 12 months")
      queue        where the freed time goes ("Overdue periodic-review queue")
      objective    the objective it serves, short ("current KYC files")
  kpi_slides      (first, last) 1-based slide numbers of the KPI and other-sub-category slides
  path            "kpi" or "skip"
"""

NUM_WORDS={1:"one",2:"two",3:"three",4:"four",5:"five"}
REQUIRED_ORDER=["cover","intro","summary","inputs","method","kpi+","other*","breakeven","stress","plan","appendix","modeled","realization"]

def _join(xs):
    xs=list(xs)
    return xs[0] if len(xs)==1 else ", ".join(xs[:-1])+" and "+xs[-1]

def intro_paragraph(case):
    pr=case["priorities"]
    if case.get("path")=="skip" or not pr:
        return ("Each sub-category points to a KPI leaders track. Cowork gives the team time back, and this case shows that time as capacity "
                "for each sub-category. Measuring the KPIs is the next step.")
    lead="The row below follows the sub-category" if len(pr)==1 else "Each row follows one sub-category"
    return (f"{lead}: the hours Cowork did, the time the team gets back and puts into the same work, "
            "the KPI that time can move, and what that can lead to over time. The KPI moves are estimates until each one is measured.")

def _cap(t): return t[0].upper()+t[1:] if t else t
def _hrs(x): return f"{x:,.1f} hrs" if x<10 else f"{x:,.0f} hrs"   # small hours keep a decimal, never "1 hrs"

def intro_slide(s,case):
    """Rules 45-46: one chain per KPI, stacked; the last column is a hedged outcome from the KPI library."""
    pr=case["priorities"]; n=len(pr); R=case["recapture"]; skip=case.get("path")=="skip" or not pr
    text=intro_paragraph(case)
    FS=16; fh=int(lines_of(text,FS,CW-182880)*FS*12700*1.3+182880)
    tb(s,M,330000,CW,436168,"INTRODUCTION",12,EYE,True,ls=2)
    tb(s,M,560000,CW,830000,f"Cowork's {case['total_hours']:,.0f} hours could move {NUM_WORDS.get(n,n)} {case['industry']} KPI{'s' if n!=1 else ''}" if not skip
       else f"Cowork's {case['total_hours']:,.0f} hours become capacity across {case['sub_category_count']} sub-categories",24,INK,False,HF)
    tb(s,M,1400000,CW,fh,text,FS,INK)
    gap=60000; k=4 if not skip else 2; w=(CW-(k-1)*gap)/k
    heads=[("SUB-CATEGORY","From the usage export"),("TIME BACK",f"{R:.0%} back into the same work"),("KPI MOVE","Estimated until Day 90"),("CAN LEAD TO","Over time")][:k]
    hy=1400000+fh+120000
    for i,(lab,stat) in enumerate(heads):
        tb(s,M+i*(w+gap),hy,w,480000,None,12,EYE,paras=[{"text":lab,"sizePt":12,"bold":True,"color":ACC if lab=="KPI MOVE" else EYE},
                                                      {"text":stat,"sizePt":12,"color":MUTED}])
    if skip:
        rows=[[(f"{case['sub_category_count']} sub-categories",f"{case['total_hours']:,.0f} hrs of Cowork work"),(f"{case['total_hours']*R:,.0f} hrs back in the work","Capacity by sub-category")]]
    else:
        rows=[[(_cap(p['use']),f"{_hrs(p['hours'])} of Cowork work"),(f"{_hrs(p['put'])} back into {p['short']}",f"{R:.0%} of the time Cowork freed"),
               (_cap(p['move']),_cap(p['kpi'])),(_cap(p['outcome']),"")] for p in pr]
    y0=hy+520000; other=case.get("other_count",0); foot=330000 if other else 0
    rg=90000; rh=min(900000,int((6080000-foot-y0-(len(rows)-1)*rg)/len(rows)))
    slack=6080000-foot-y0-(len(rows)*(rh+rg)-rg)
    if slack>300000:   # few rows: drop the header and rows toward the middle of the free space
        dy=min(slack//2,700000); y0+=dy
        for sp in P[-len(heads):]: sp["y"]+=dy
    for j,row in enumerate(rows):
        y=y0+j*(rh+rg)
        for i,(a,b) in enumerate(row):
            fill=ACC if (not skip and i==2) else NAVY; iw=w-420000
            z=13 if lines_of(a,13,iw,BF,True)+(lines_of(b,12,iw) if b else 0)<=max(2,int(rh/230000)) else 12
            paras=[{"text":a,"sizePt":z,"bold":True,"color":"FFFFFF"}]+([{"text":b,"sizePt":z-1,"color":"FFFFFF"}] if b else [])
            sh(s,"homePlate" if i<k-1 else "rect",M+i*(w+gap),y,w,rh,fill,paras=paras,align="left")
            need=(lines_of(a,z,iw,BF,True)*z+(lines_of(b,z-1,iw)*(z-1) if b else 0))*12700*1.2+91440
            if need>rh: ERR.append(f"slide {s}: intro row {j+1}, column {i+1} too tall; shorten the words")
    if rh<520000: ERR.append(f"slide {s}: too many KPI rows for the intro chain")
    yb=y0+len(rows)*(rh+rg)-rg
    if other:
        tb(s,M,yb+60000,CW,300000,f"{other} other sub-categor{'ies' if other!=1 else 'y'}: {_hrs(case['other_hours'])} of Cowork work, shown as capacity only"+(f" (slide {case['others_slide']})." if case.get('others_slide') else "."),12,MUTED)
    a_,b_=case["kpi_slides"]
    if skip:
        tb(s,M,6150000,CW,300000,f"Cowork work: usage export. Capacity: derived from session inputs (slide {a_}). Suggested KPIs: Cowork KPI library.",12,MUTED)
    else:
        tb(s,M,6150000,CW,300000,f"Cowork work: usage export. Time back: derived from session inputs. KPI moves: scenarios (slides {a_} to {b_}). Outcomes: Cowork KPI library.",12,MUTED)
    notes(s,"\n".join([
        "Purpose: introduce the idea before any numbers. Each row is one sub-category, read left to right.","",
        "Say it simply: what the group uses Cowork for shows what it is trying to achieve. "+" ".join(f"{_cap(p['use'])} points to {p['kpi']}." for p in pr)+
        (" Cowork gives the team time back; put back into the same work, that time can move those numbers. Nobody has measured them with Cowork yet, so the deck estimates how far each could move." if not skip else
         " Cowork gives the team time back. This deck shows that time as extra capacity for each sub-category; the KPIs are measured later."),"",
        f"Across the export: {case['total_hours']:,.1f} assisted hours across {case['sub_category_count']} sub-categories and {case.get('users_label', str(case['users']) + ' users')}.",
        *([f"Row {j+1}, {p['use']}: Cowork did {p['hours']:,.1f} hours (measured). {R:.0%} of the hours that count go back into the same work: {p['put']:,.1f} hours (derived; each KPI slide limits this to the team's own time on the work). "
           f"KPI move: {p['kpi']} {p['move']} (modeled until measured). It can lead to {p['outcome']} over time; the case does not estimate that (Cowork KPI library)." for j,p in enumerate(pr)] if not skip else
          ["The chain ends at capacity on this path: no KPI questions were asked, and the suggested KPIs come from the Cowork KPI library."]),
        "",
        "By Day 90 the measurement plan replaces the estimates with figures from each owner's system."]))

def modeled_gains_slide(s,case):
    pr=case["priorities"]
    tb(s,M,330000,CW,436168,"APPENDIX: WHEN THE GAINS ARE CALLED MODELED",12,EYE,True,ls=2)
    tb(s,M,560000,CW,830000,"Two ways to replace modeled gains with your own figures by Day 90",24,INK,False,HF)
    tb(s,M,1400000,CW,450000,"Both options are read from the KPI owner's own systems. Neither relies on hours given back.",14,MUTED)
    systems=_join(sorted({p['system'].split(' / ')[-1] for p in pr},key=lambda x:[q['system'].split(' / ')[-1] for q in pr].index(x)))
    queues=_join(p['queue'].lower() for p in pr)
    opts=[("OPTION 1: MEASURE THE ACTUALS","Read each KPI where it is already tracked.",
           [f"1. The owner picks the report: {systems}.","2. Baseline now; read the same report at Day 30, 60 and 90.",
            "3. Compare teams with heavy and light Cowork use, so movement is not credited to Cowork alone."]),
          ("OPTION 2: REALIZE THE GAINS","Decide now where the freed time goes.",
           [f"1. Point the time at the queue: {queues}.","2. Each owner signs up to a target (realization plan, next slide).",
            "3. Fix steps Cowork does not touch, such as review or sign-off queues.","4. Check one number weekly against the target."])]
    gap=300000; w=(CW-gap)/2; y=1850000; h=3200000
    for i,(eye,lead,steps) in enumerate(opts):
        x=M+i*(w+gap); iw=w-360000
        card(s,x,y,w,h)
        tb(s,x+180000,y+150000,iw,436168,eye,12,EYE,True,ls=2)
        tb(s,x+180000,y+620000,iw,420000,lead,16,INK,True)
        tb(s,x+180000,y+1120000,iw,1950000,None,14,INK,paras=[{"text":t,"sizePt":14,"color":INK} for t in steps])
    sh(s,"rect",M,5230000,CW,780000,NAVY,text="Suggested answer: \u201cAgreed, it is modeled. We can baseline these KPIs in your systems today and read them at Day 90, or agree now where the freed time goes and set a target with each owner. Ideally both.\u201d",size=14,color="FFFFFF")
    tb(s,M,6150000,CW,300000,"Systems of record: Cowork KPI library. Scenarios: earlier slides. Baselines and targets: set by each KPI owner.",12,MUTED)
    notes(s,"\n".join([
        "Use when someone says the gains are still modeled or are not in realized P&L.",
        "Agree first: the case claims no cash savings or P&L change (see the appendix). Hours given back are an estimate and are often rejected as proof of ROI, so do not lean on them.",
        "Option 1 measures each KPI in the owner's own system: "+"; ".join(f"{p['kpi']} in {p['system']}" for p in pr)+". Option 2 makes the gain happen: it turns real only if managers point the freed time at the queue, set a target and fix the steps Cowork does not touch.",
        "Either way, the KPI owner owns the proof, and Day 90 figures replace the scenarios.",
        "If they want a P&L line, ask which cost line they would accept (overtime, contractor hours, outside spend) and rebuild that sub-category on an Avoid KPI from the library."]))

def realization_slide(s,case):
    pr=case["priorities"]; R=case["recapture"]
    tb(s,M,330000,CW,436168,"APPENDIX: REALIZATION PLAN",12,EYE,True,ls=2)
    tb(s,M,560000,CW,830000,f"A baseline, target and owner for each of the {NUM_WORDS.get(len(pr),len(pr))} KPIs" if len(pr)!=1 else "A baseline, target and owner for the one KPI",24,INK,False,HF)
    tb(s,M,1400000,CW,450000,f"Targets are the {R:.0%} scenarios; the owner can raise or lower them. Baselines are your estimates until read from the system.",14,MUTED)
    cols=[("KPI",1900000,"kpi"),("System of record",2000000,"system"),("Baseline today",1500000,"baseline"),("Target (scenario)",2000000,"target"),("Freed time goes to",1900000,"queue"),("Owner",1977600,None)]
    y=1850000; hh=420000
    sh(s,"rect",M,y,CW,hh,NAVY); x=M
    for nm,cw,_ in cols: tb(s,x+80000,y+20000,cw-160000,hh-40000,nm,12,"FFFFFF",True); x+=cw
    y+=hh
    rows=[]
    for p in pr:
        vals=[(p[k] if k else "Named at Day 0") for _,_,k in cols]
        vals[0]=vals[0][0].upper()+vals[0][1:]; rows.append(vals)
    def heights(z): return [int(max(lines_of(v,z,cw-160000,BF,j==0) for j,(v,(_,cw,_)) in enumerate(zip(vals,cols)))*z*12700*1.25+200000) for vals in rows]   # the KPI column is bold
    # 13pt rows with the weekly band under them; then 12pt; then the band moves to the notes (v0.21: three long KPI rows)
    z,band=next(((z,b) for b in (True,False) for z in (13,12) if y+sum(heights(z))+(950000 if b else 0)<=6100000),(12,False))
    for vals,rh in zip(rows,heights(z)):
        sh(s,"rect",M,y,CW,rh,CARD,line=HAIR,lw=9525); x=M
        for j,(v,(nm,cw,_)) in enumerate(zip(vals,cols)):
            tb(s,x+80000,y+30000,cw-160000,rh-60000,v,z,INK,j==0); x+=cw
        y+=rh
    if y>6100000: ERR.append(f"slide {s}: realization plan too tall; shorten cells")
    WEEKLY="Weekly: the owner reads one number from the same report. Day 90: measured change replaces the scenario on each KPI slide."
    if band: sh(s,"rect",M,y+250000,CW,700000,NAVY,text=WEEKLY,size=14,color="FFFFFF")
    tb(s,M,6150000,CW,300000,f"Baselines: session answers. Targets: scenarios at {R:.0%} back in the work. Systems of record: Cowork KPI library.",12,MUTED)
    notes(s,"\n".join([
        "This turns the scenarios into commitments the business owns.",
        "For each KPI: the owner confirms the report, reads the baseline from it (replacing the session estimate), accepts or changes the target, and says where the freed time goes.",
        "Targets come from the KPI slides: "+"; ".join(f"{p['kpi']}: {p['target']}" for p in pr)+".",
        "Owners are named at Day 0, per the measurement plan."]+([] if band else [WEEKLY+" (Kept off the slide for space.)"])))

def check_required(roles,path="kpi"):
    """roles: list of page roles in deck order. Raises if a required page is missing or out of order.
    On the Skip KPIs path the KPI pages are replaced by one sub-category table page (role 'subcategories')."""
    order=[("subcategories" if r=="kpi+" else r) for r in REQUIRED_ORDER if not (path=="skip" and r=="other*")] if path=="skip" else REQUIRED_ORDER
    seq=[r for r in roles]
    i=0
    for r in order:
        base=r.rstrip("+*")
        if r.endswith("*"):
            while i<len(seq) and seq[i]==base: i+=1
            continue
        if i>=len(seq) or seq[i]!=base:
            raise SystemExit(f"required page '{base}' missing or out of order at position {i+1}: deck has {seq}")
        i+=1
        if r.endswith("+"):
            while i<len(seq) and seq[i]==base: i+=1
    if i!=len(seq): raise SystemExit(f"unexpected pages after '{seq[i-1]}': {seq[i:]}")
