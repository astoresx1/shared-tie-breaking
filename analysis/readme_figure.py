"""Draw the Chinese ArguAna case study from the included summary.csv."""
from pathlib import Path
from fractions import Fraction
import csv
from matplotlib import use
use("Agg")
from matplotlib import pyplot as plt, font_manager
from matplotlib.ticker import FixedLocator

root = Path(__file__).resolve().parent
fonts = {f.name for f in font_manager.fontManager.ttflist}
family = next((x for x in ["Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC",
                           "Source Han Sans SC", "SimHei", "WenQuanYi Zen Hei"] if x in fonts),None)
if family is None:
    raise SystemExit("Install a Simplified Chinese font, for example Noto Sans CJK SC.")
plt.rcParams.update({"font.family":family, "axes.unicode_minus":False})
with (root/"results"/"summary.csv").open(encoding="utf8") as f:
    data = {int(r["bits"]):r for r in csv.DictReader(f)
            if (r["mode"],r["dataset"],r["k"],r["rival"])==("all","arguana","1","b70")}
fig = plt.figure(figsize=(10,4.55),facecolor="#f8fafc")
ax = fig.add_axes([.148,.19,.795,.58],facecolor="none")
navy, muted, green, warm = "#102f47","#48627a","#00746b","#b74b22"
fig.text(.048,.882,"同一对检索系统，命中数能相差多少？",weight="bold",fontsize=19,color=navy)
fig.text(.049,.805,"ArguAna  ·  1,406 条查询  ·  只看第一名  ·  BM25 参数 0.75 减去 0.70",fontsize=11.4,color=muted)
ax.set_xlim(-11,27)
ax.set_ylim(-.55,3.55)
ax.xaxis.set_major_locator(FixedLocator([-10,-5,0,5,10,15,20,25]))
ax.set_yticks([3,2,1,0],["原始分数","8 位","6 位","4 位"])
ax.tick_params(axis="both",length=0,labelsize=11,colors=muted,pad=9)
ax.grid(axis="x",color="#dce5ec",lw=.9)
ax.axvline(0,color=navy,lw=1.2,ls=(0,(3,3)))
for spine in ax.spines.values():
    spine.set_visible(False)
for i,b in enumerate((0,8,6,4)):
    y=3-i
    row=data[b]
    vals=[Fraction(row[k+"_fraction"])*int(row["queries"]) for k in ("pair_lo","pair_hi")]
    assert all(n.denominator==1 for n in vals)
    l,h=map(int,vals)
    assert row["global_low_exact"]==row["global_high_exact"]=="1"
    def label(x):
        return f"+{x}" if x>0 else str(x)
    if l<h:
        ax.plot([l,h],[y,y],lw=5,color=green,solid_capstyle="round")
        if l<0: ax.plot([l,0],[y,y],lw=5,color=warm,solid_capstyle="round")
        ax.text(l-.68,y,label(l),color=warm if l<0 else green,ha="right",va="center",weight="bold",fontsize=12)
    ax.scatter([l,h],[y,y],s=79,c=[warm if l<0 else green,green],edgecolor="#f8fafc",lw=1,zorder=4)
    ax.text(h+.68,y,label(h),color=green,ha="left",va="center",weight="bold",fontsize=12)
fig.text(.05,.036,"横轴为两套系统的命中数之差。负值表示参数 0.70 领先，正值表示参数 0.75 领先。",color=muted,fontsize=11)
fig.savefig(root.parent/"assets"/"arguana.png",dpi=180)
