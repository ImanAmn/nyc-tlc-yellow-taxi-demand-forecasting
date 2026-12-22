"""Build the English A4 benchmark from recorded results. Run after phase3_run.py."""
from pathlib import Path
import json
import textwrap

import pandas as pd
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen.canvas import Canvas

from phase3_data import ROOT, CACHE, CFG, require
from phase3_figures import create, INK, TEAL, RED, GRAY, LIGHT

out, fig = ROOT/"outputs/phase3", ROOT/"figures/phase3"
create(out, fig)
path = ROOT/"reports/phase3.pdf"
path.parent.mkdir(exist_ok=True)
b = pd.read_csv(out/"benchmark.csv").set_index("model")
sel = json.loads((out/"selection.json").read_text())
g = pd.read_csv(out/"validation_grid.csv").set_index("candidate")
ci = pd.read_csv(out/"paired_intervals.csv")
q = pd.read_csv(out/"subgroups.csv")
daily = pd.read_csv(out/"by_day.csv").pivot(index="date", columns="model", values="MAE")
z = pd.read_csv(out/"by_zone.csv")
zz = z.pivot(index="zone_id", columns="model", values="MAE")
zz["mean"] = z[z.model=="Ridge"].set_index("zone_id").train_mean
types = pd.read_csv(out/"error_types.csv")
cases = pd.read_csv(out/"largest_errors.csv")
ledger = pd.DataFrame(json.loads((CACHE/"sources.json").read_text())).T
require(sel["winner"] == "Ridge" and sel["candidates"]["Ridge"] == "Ridge-10"
        and sel["matched_control"] == "SlowTree-31", "Update the interpretation if selection changes")
W,H = A4
M = 43
U = W - 2*M
c = Canvas(str(path), pagesize=A4, invariant=True, pageCompression=1)
c.setTitle("Next-hour Yellow Taxi demand | Phase 3 benchmark")
c.setAuthor("NYC TLC Yellow Taxi demand forecasting")
c.setSubject("December 2024 holdout, training protocol and model comparison")
F, B, D = "Helvetica", "Helvetica-Bold", "Times-Bold"
AMBER = "#F2BB3B"
MINT = "#E6F4F0"
PALE = "#F3F6F8"
WHITE = "#FFFFFF"
hexcolor = colors.HexColor
page_num = 0


def line(x1, y1, x2, y2, color=LIGHT, width=.6):
    c.setLineWidth(width)
    c.setStrokeColor(hexcolor(color))
    c.line(x1,H-y1,x2,H-y2)


def rect(x,y,w,h,color):
    c.setFillColor(hexcolor(color))
    c.rect(x,H-y-h,w,h,fill=1,stroke=0)


def txt(x,y,text,font=F,size=10,col=INK,align="left",limit=None):
    text = str(text)
    w = c.stringWidth(text,font,size)
    if limit is not None:
        require(w <= limit+0.5, f"Overlong text p{page_num}: {text} ({w:.1f} > {limit:.1f})")
    c.setFillColor(hexcolor(col))
    c.setFont(font,size)
    {"left":c.drawString,"right":c.drawRightString,"center":c.drawCentredString}[align](x,H-y,text)


def para(y,text,x=M,width=U,size=10.4,lead=14.5,col=INK,font=F):
    for row in simpleSplit(text,font,size,width):
        txt(x,y,row,font,size,col,limit=width)
        y += lead
    return y


def sub(y,label):
    txt(M,y,label,B,12.2,TEAL,limit=U)
    return y+18


def start(chapter,title,subtitle):
    global page_num
    page_num += 1
    rect(M,30,17,9,AMBER)
    rect(M+17,30,9,9,INK)
    txt(M+35,38,"NYC TLC    /    YELLOW TAXI                                         PHASE 03    /    BENCHMARK",B,8.5,INK)
    txt(W-M,38,chapter.upper(),B,8.5,TEAL,"right")
    line(M,51,W-M,51,INK,.9)
    txt(M,89,title,D,26,INK,limit=U)
    y = para(111,subtitle,size=11,lead=15,col=GRAY)
    return y+12


def end(y):
    require(y <= 790, f"Page {page_num} exceeds text area at {y}")
    print("Page",page_num,"end",round(y))
    line(M,800,W-M,800)
    txt(M,818,"DATA ANALYSIS     /     2024 TRIP RECORDS                                  PREDICTIVE MODELING",B,7.6,GRAY)
    txt(W-M,818,f"{page_num:02}    /    07",B,8.2,INK,"right")
    c.showPage()


def table(y,heads,rows,widths,high=(),left=(0,),rh=22,fs=9.4):
    require(abs(sum(widths)-100)<.01, "Column weights")
    for i, row in enumerate([heads]+rows):
        bg = INK if i==0 else MINT if i-1 in high else WHITE if i%2 else PALE
        rect(M,y,U,rh,bg)
        x=M
        for j,(cell,fraction) in enumerate(zip(row,widths,strict=True)):
            w=U*fraction/100
            a = j in left
            txt(x+6 if a else x+w-6,y+rh*.5+fs*.32,cell,
                B if i==0 or i-1 in high else F,fs-.65 if i==0 else fs,
                WHITE if not i else TEAL if i-1 in high else INK,
                "left" if a else "right",w-12)
            x+=w
        y+=rh
    line(M,y,W-M,y)
    return y+16


def chart(y,name,ratio,caption):
    h=U*ratio
    c.drawImage(ImageReader(str(fig/name)),M,H-y-h,U,h)
    return para(y+h+10,caption,size=9.1,lead=12.4,col=GRAY)+8


def note(y,header,body):
    rows=simpleSplit(body,F,10,U-30)
    h=36+len(rows)*13.4
    rect(M,y,U,h,PALE)
    rect(M,y,3,h,AMBER)
    txt(M+14,y+16,header,B,10,INK)
    para(y+32,body,x=M+14,width=U-30,size=10,lead=13.4)
    return y+h+12


# 1 | Findings
r=b.loc["Ridge"]
s=b.loc["Seasonal"]
tree=b.loc["FullTree"]
wins=int((zz.Ridge < zz.Seasonal).sum())
gain=100*(1-r.MAE/s.MAE)
y=start("01    Findings","Can recent pickups improve forecasts?",
        "One-hour-ahead predictions for 263 pickup zones. The model was chosen in November and evaluated across every local hour of December 2024.")
rect(M,y,U,81,INK)
for j,(v,l) in enumerate([(f"{r.MAE:.3f}","Ridge MAE"),(f"{gain:.1f}%","Lower MAE vs weekly mean"),
                          (f"{wins} / 263","Zones with lower MAE")]):
    x=M+14+j*(U/3)
    if j: line(x-14,y+15,x-14,y+66,"#466276")
    txt(x,y+36,v,B,21,AMBER if j==1 else WHITE)
    txt(x,y+57,l,F,9.1,WHITE)
y+=108
y=sub(y,"What a dispatcher would learn")
y=para(y,f"Ridge reduced mean absolute error from {s.MAE:.3f} to {r.MAE:.3f} pickups per zone-hour. All 53 busy zones improved. In most quiet zones the simpler weekly mean did better, so a citywide gain alone would be a poor reason to move vehicles everywhere.")+8
y=chart(y,"daily_mae.png",2.8/8,
        "Figure 1. Daily absolute error averaged across all 263 zones and 24 hours. Ridge beat the weekly mean on all 31 days. The previous hour was a stronger guide on December 24-26.")
y=sub(y+4,"What changed when recent history was removed")
y=para(y,f"With the same penalty, the calendar and weekly-mean version of Ridge scored {b.loc['SlowRidge'].MAE:.3f}. Adding the history block lowered MAE by {100*(1-r.MAE/b.loc['SlowRidge'].MAE):.1f}%. Boosting with 31 leaves also improved, from 5.613 to 3.529 MAE. These are predictive associations.")+7
y=note(y,"A close model comparison",f"Full boosting scored {tree.MAE:.3f} MAE and had a lower log-scale error than Ridge. The paired interval for their MAE difference includes zero. Ridge remains the November choice, with no established advantage over boosting across future months.")
end(y)

# 2 | Data and clock
y=start("02    Design","One forecast per zone, every hour",
        "Immediately before local hour t, predict the number of submitted Yellow Taxi pickups in [t, t + 1 hour). The result could guide vehicle staging for the next hour.")
y=sub(y,"From trips to a complete grid")
y=para(y,f"Twelve monthly TLC files contain {ledger.rows.sum():,} rows. We retained timestamps inside each file's named month and pickup IDs 1-263. The exclusions were {ledger.invalid_time.sum():,} out-of-month or missing times and {ledger.zone_out_of_scope.sum():,} further rows outside the zone range. This left {ledger.accepted.sum():,} recorded pickups before clock exclusions. No fare, dropoff, duration or speed filter was used.")+6
y=para(y,"The local grid has 8,784 clock labels per zone. An empty cell counts as zero reported pickups. A true lack of demand and a reporting gap cannot be distinguished. The January grid matches Phase 2 cell by cell.")+6
y=table(y,["Period (2024)","Purpose","Hours","Zone-hours"],
        [["Jan 1-7","History only","168","44,184"],
         ["Jan 8-Oct 31","Estimate parameters","7,151",f"{sel['train_rows']:,}"],
         ["Nov 1-30","Choose settings","719",f"{sel['validation_rows']:,}"],
         ["Dec 1-31","Locked test","744",f"{int(r.n):,}"]],[28,35,15,22],high=(3,),left=(0,1))
y=para(y,"This follows the Phase 1 plan. Ten months supply repeated weekly observations, November simulates the next month for model choice and December remains a later holdout. The first seven days supply historical context. All zones cross the boundaries together.")+5
y=sub(y+5,"Which information was available?")
y=para(y,"At each origin, observed counts from completed hours update lags and averages. Every candidate uses weights, split points and scaling statistics fitted on training data only. A December observation can affect a later December input only after its hour ends. This evaluates repeated one-step forecasts throughout the month.")+5
y=para(y,"The model never sees current counts, post-pickup fields, coverage flags, anomaly ranks or retrospective cluster labels. The zone key groups histories and is never treated as a numerical distance.")+7
y=note(y,"Local clock policy","The timestamps contain no UTC offset. We excluded March 10 at 02:00 and November 3 at 01:00 from fitting, scoring and history because those clock labels were skipped or repeated. Rolling windows omit these bins. A lag landing on either bin falls back to the target's past weekly mean. Lags use local clock slots.")
y=sub(y+12,"Example at the first test hour")
y=para(y,"To predict December 1 at 00:00 in zone 132, the newest possible observation is November 30 at 23:00 in that zone. Once the midnight hour ends, its count can update the forecast for 01:00. No weights or preprocessing parameters change at that point.")
end(y)

# 3 | Validation
y=start("03    Selection","Model selection on November data",
        "MAE gives every zone-hour equal weight and expresses the miss in pickups. We minimized it first, breaking ties by RMSE and then candidate ID. December was unavailable during selection.")
y=sub(y,"Features and comparison rules")
y=para(y,"The registered baseline averages all earlier observations for the same zone, weekday and clock hour. With no match it uses the past zone mean, then zero. We also tried the actual count one week earlier and one hour earlier.")+4
y=para(y,"The control has seven inputs. They are the weekly mean, sine and cosine of hour and weekday, a weekend flag and month. The full model adds lags of 1, 24 and 168 hours, past 24- and 168-hour means and sample standard deviations, the prior zone mean and the previous slot's seasonal reference.")+6
labels={"Seasonal":"Weekly mean", "LastHour":"Previous hour", "LastWeek":"Previous week",
        "SlowTree":"Boosting control", "FullTree":"Full boosting", "SlowRidge":"Ridge control", "Ridge":"Ridge"}
rows=[]
for key,v in g.iterrows():
    setting="Fixed rule" if key in ("Seasonal","LastHour","LastWeek") else (
        f"alpha = {10 if key=='SlowRidge' else key.split('-')[-1]}" if "Ridge" in key else key.split("-")[-1]+" leaves")
    rows.append([labels[v.family],setting,f"{v.MAE:.3f}",f"{v.RMSE:.3f}",f"{v.RMSLE:.3f}",f"{v.R2:.3f}"])
y=table(y,["November model","Setting","MAE","RMSE","RMSLE","R-squared"],rows,
        [26,21,12,13,14,14],high=(list(g.index).index("Ridge-10"),),left=(0,1),rh=20.5)
y=para(y,"The first nine rows formed the selection set. After Ridge won validation, we added the final row as a matched-penalty diagnostic before opening December. It was excluded from selection. Both tree variants independently selected 31 leaves.")+5
y=sub(y+3,"Fixed fitting choices")
y=para(y,"Ridge is a pooled linear regression with an L2 penalty. Each input was standardized on training rows only. Histogram gradient boosting used squared loss, 90 iterations, rate 0.1, 60 samples per leaf minimum, 128 bins and L2 penalty 1. Early stopping was disabled. The fixed seed was 20261108. All estimates were clipped at zero with no rounding.")
y=note(y+10,"Why these families?","Ridge pools information across zones with a common linear relationship. Boosted trees can learn thresholds and interactions, for example between hour of day and recent activity. Compact grids limit the number of choices made on a single validation month. Selection uses unrounded scores.")
end(y)

# 4 | Locked benchmark
y=start("04    Test results","December performance on unseen hours",
        f"Every row covers the same {int(r.n):,} zone-hours and {int(r.observed):,} pickups. Lower error is better. Volume bias is the percentage difference between predicted and observed totals.")
order=["Seasonal", "LastWeek", "LastHour", "SlowRidge", "Ridge", "SlowTree", "FullTree"]
rows=[]
for k in order:
    v=b.loc[k]
    rows.append([labels[k],f"{v.MAE:.3f}",f"{v.RMSE:.3f}",f"{v.RMSLE:.3f}",f"{v.R2:.3f}",f"{v.volume_bias_pct:+.2f}%"])
y=table(y,["Model","MAE","RMSE","RMSLE","R-squared","Vol. bias"],rows,
        [26,13,14,15,16,16],high=(4,),rh=22)
y=para(y,"RMSE penalizes large misses more strongly. RMSLE compares log(1 + count) values and is sensitive to small counts. Full boosting achieved the lowest RMSLE. Ridge did worse than the weekly mean on that measure. R-squared compares squared error with variation around the pooled test mean.")+6
y=sub(y+3,"How certain is the difference?")
y=chart(y,"paired_intervals.png",2.4/8,
        "Figure 2. Dots show mean paired differences. Lines show 95% percentile intervals from three-day blocks. A negative difference favors Ridge. Each resampled day includes its full set of zones.")
value=lambda other,w: ci[(ci.model=="Ridge")&(ci.reference==other)&(ci.block_days==w)].iloc[0]
a=value("Seasonal",3)
u=value("Seasonal",7)
v=value("FullTree",3)
y=para(y,f"The paired bootstrap drew 5,000 circular block samples of 31 days, truncating the last block. Ridge minus the weekly mean was {a.delta_MAE:.3f} [{a.lower:.3f}, {a.upper:.3f}]. Seven-day blocks gave [{u.lower:.3f}, {u.upper:.3f}]. Against full boosting the three-day result was {v.delta_MAE:.3f} [{v.lower:.3f}, {v.upper:.3f}].") + 5
y=para(y,"These intervals describe the variation between days in one held-out month, conditional on the fitted models. They do not measure retraining variability or establish performance in other seasons.")
end(y)

# 5 | Local performance
y=start("05    Subgroups","Where did the improvement occur?",
        "Zones were grouped by their mean pickups per training hour. The test month played no part in defining the boundaries. The table compares December MAE in pickups per zone-hour.")
piv=q[q.dimension=="volume"].pivot(index="group", columns="model",values="MAE")
rows=[]
for k, lab, lo, hi in [("Quiet","Quiet  /  below 1",0,1), ("Medium","Medium  /  1 to <10",1,10),
                        ("Busy","Busy  /  10 or more",10,np.inf)]:
    group=zz[(zz["mean"]>=lo)&(zz["mean"]<hi)]
    rows.append([lab,str(len(group)),f"{piv.loc[k,'Seasonal']:.3f}",f"{piv.loc[k,'Ridge']:.3f}",
                 f"{piv.loc[k,'FullTree']:.3f}",f"{(group.Ridge<group.Seasonal).sum()}/{len(group)}"])
y=table(y,["Training volume","Zones","Weekly mean","Ridge","Boosting","Ridge wins"],rows,[25,11,18,13,15,18],high=(2,),rh=23)
y=para(y,"Wins count zones where Ridge beat the weekly mean. The 53 busy zones held 95.8% of December pickups. Big reductions there outweighed small losses elsewhere. In quiet zones, Ridge overpredicted the total by 13.6%. A single method for all zones deserves caution.")+7
y=chart(y,"hourly_mae.png",2.45/8,
        "Figure 3. Absolute error by start hour, local time in December. Full boosting had lower MAE overnight (1.831 vs 2.022 from 00:00-05:59). Ridge led in the evening (4.924 vs 5.032 from 18:00-23:59).")
y=sub(y+3,"The three busiest zones in training")
rows=[]
for zone,v in zz.nlargest(3,"mean").iterrows():
    rows.append([str(zone),f"{v['mean']:.2f}",f"{v.Seasonal:.3f}",f"{v.Ridge:.3f}",f"{v.FullTree:.3f}"])
y=table(y,["Zone ID","Training mean","Weekly MAE","Ridge MAE","Boosting MAE"],rows,[14,23,21,20,22],rh=20)
y=para(y,"The January clusters show a related split. Across 111 evening-peak zones, Ridge cut MAE from 12.504 to 7.519. Across 145 morning-peak zones it rose from 0.535 to 0.568. These retrospective groups overlap with volume differences and were used only for diagnosis. Seven inactive zones remain separate.")
y=para(y+5,"The median zone saw MAE rise by 0.025 pickups. The overall MAE still fell because the busiest zones had much larger absolute improvements. For example, the drop in zone 237 alone was 46.32 pickups per hour.")
end(y)

# 6 | Error analysis
y=start("06    Failure cases","A small tail accounts for most squared error",
        "A large miss was defined in advance as an absolute error of at least 50 pickups in a zone-hour. Signed error is prediction minus observation. The examples below are descriptive.")
y=chart(y,"tail_concentration.png",1.61/8,
        "Figure 4. Share attributed to large Ridge misses. Together, 2,146 cells contributed 24.8% of absolute error and 62.9% of squared error. The remaining 193,526 cells each had an error below 50.")
rows=[]
for i,lab in enumerate(["Underprediction, both","Underprediction, Ridge only",
                        "Overprediction, both","Overprediction, Ridge only"]):
    v=types.iloc[i]
    rows.append([lab,f"{v.cells:,}",f"{v.share_abs_error:.1%}",f"{v.share_squared_error:.1%}"])
y=table(y,["Direction and models","Cells","Abs. error share","Sq. error share"],rows,[41,13,23,23],rh=20.5)
y=para(y,"Both means the weekly mean also missed by at least 50 in the same direction. Ridge only includes a smaller seasonal miss or a seasonal error in the opposite direction.",size=9.6,col=GRAY,lead=12.8)+7
y=sub(y+3,"Three of the largest misses")
rows=[]
for _,v in cases.iloc[[0,1,7]].iterrows():
    rows.append([pd.Timestamp(v.hour).strftime("%d %b, %H:%M"),str(v.zone_id),f"{v.previous:.0f}",
                 f"{v.actual:.0f}",f"{v.prediction:.1f}",f"{v.signed_error:+.1f}"])
y=table(y,["Local start","Zone","Prior hour","Actual","Ridge","Error"],rows,[25,11,17,15,16,16],rh=20)
y=para(y,"In zone 142, the jump from 287 to 666 pickups exceeded what the model inferred from recent observations. In zone 79, the historical weekly mean was 551.6, far above both the preceding hour and the realized 115. A recurring pattern can mislead when activity changes abruptly.")+8
y=note(y,"December 25 was the hardest day for Ridge","Ridge predicted 82,044 pickups against 54,570 recorded, an excess of 50.3%. Its MAE was 5.560 compared with 2.801 for the previous hour. The calendar lacks holiday indicators. This makes exceptional days a useful follow-up question, but the date alone cannot establish cause.")
end(y)

# 7 | Reproduction
y=start("07    Audit trail","Scope, limitations and reproducibility",
        "A complete evaluation can run offline from the supplied aggregate matrices. A second route rebuilds them from the public trip files using the acquisition ledger.")
y=sub(y,"What this result supports")
y=para(y,"Recent history helped on average in December, particularly in zones with many pickups. Underprediction could leave riders waiting and overprediction could send idle cars to the wrong place. Before operational use, estimate reporting delay, check low-volume bias and validate across additional months. No scheduling or incentive intervention was evaluated.")+6
y=para(y,"The monthly files are retrospective. The simulation assumes a separate source of completed counts at each hour boundary. Public release does not provide this live feed. Records describe submitted Yellow Taxi trips and omit unserved requests and other transport modes. A pickup forecast cannot measure total unmet demand.")+6
y=sub(y+2,"Reproducing the benchmark")
rows=[
    ["01   Source","data/phase3/sources.json","URLs, hashes, row accounting"],
    ["02   Protocol","configs/phase3.json","Boundaries, search, seed, thresholds"],
    ["03   Selection","validation_grid.csv, selection.json","November comparison and winner"],
    ["04   Test","benchmark.csv, paired_intervals.csv","Holdout metrics and uncertainty"],
    ["05   Diagnosis","subgroups.csv, largest_errors.csv","Local scores and ranked failures"],
    ["06   Verification","scripts/phase3_verify.py","Timing, score and integrity checks"]]
y=table(y,["Stage","File or path","Contents"],rows,[20,39,41],left=(0,1,2),rh=21,fs=9.0)
y=para(y,"Result paths above are under outputs/phase3/. Run python scripts/phase3_run.py from the root, then python scripts/build_phase3_report.py. The README includes full validation commands, the optional raw recount and environment details. The benchmark keeps all 263 zones.")+6
y=sub(y+3,"Privacy, governance and assistance")
y=para(y,"Only aggregates are released. Even small mobility cells can be sensitive. Avoid re-identification and individual targeting. Source terms apply and reporting completeness is unverified. AI assistance covered implementation, checks and writing. AI_USAGE.md records its scope and limits. The student is responsible for review and oral defense.")+7
y=sub(y+2,"Sources")
for label,url in [
    ("NYC TLC, trip records, 2024 monthly files and Yellow Taxi data dictionary","https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"),
    ("New York clock changes in 2024, timeanddate","https://www.timeanddate.com/time/change/usa/new-york?year=2024")]:
    txt(M,y,label,B,9.2)
    y+=12
    txt(M,y,url,F,9,TEAL)
    c.linkURL(url,(M,H-y-2,M+c.stringWidth(url,F,9),H-y+9),relative=0,thickness=0)
    y+=17
y=para(y,"Course specification, Section 7, pp. 10-12 and Sections 11-15. Project card, Phase 1 and Phase 2 reports in this repository.",size=9.2,lead=12.8,col=GRAY)
end(y)
c.save()
print(path)
