"""Recreate the two vector figures from summary.csv."""
from pathlib import Path
import csv,sys
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import numpy as np
ROOT=Path(__file__).resolve().parent
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"figures"
OUT.mkdir(parents=True,exist_ok=True)
mpl.rcParams.update({"pdf.fonttype":42,"font.family":"DejaVu Sans","font.size":9.5,
    "axes.spines.top":False,"axes.spines.left":False,"axes.spines.right":False,
    "axes.edgecolor":"#b4c4cf","text.color":"#172e42","xtick.color":"#345067",
    "ytick.color":"#345067","axes.labelcolor":"#172e42","axes.titleweight":"bold",
    "axes.titlesize":10,"xtick.major.size":3,"ytick.major.size":0})
navy="#153650"; teal="#007C77"; grey="#b2c4d2"; orange="#be5227"
with (ROOT/"results"/"summary.csv").open() as f:
    D=[r for r in csv.DictReader(f) if r['mode']=='all']
def vals(rows,k): return 100*np.array([float(r[k]) for r in rows])
def export(fig,n):
    fig.savefig(OUT/(n+".pdf"),bbox_inches="tight",pad_inches=.04,
        metadata={"CreationDate":None,"ModDate":None})
    plt.close(fig)
def base(ax):
    ax.set_axisbelow(True)
    ax.grid(axis="x",lw=.55,color="#dce4eb")
    ax.axvline(0,color=navy,lw=.85,ls="--",zorder=0)
def key(c,width,s):return Line2D([],[],color=c,lw=width,label=s)
def dot(c,m,s):return Line2D([],[],color=c,marker=m,lw=0,ms=5,label=s)
rows=[r for r in D if r['dataset']=='arguana' and r['k']=='1' and r['rival']=='b70']
y=np.arange(4)[::-1]
fig,axes=plt.subplots(1,2,figsize=(7.0,2.65),gridspec_kw={'wspace':.34})
for ax,title,pre,xlim,ticks,color in zip(axes,["A   Separate orders","B   Shared order (expanded)"],
        ['ind','pair'],[(-8.4,8.4),(-.68,1.85)],[[-8,-4,0,4,8],[-.5,0,.5,1,1.5]],[navy,teal]):
    base(ax);ax.set_title(title,loc='left',pad=8)
    ax.set_xlim(*xlim);ax.set_xticks(ticks)
    ax.set_ylim(-.5,3.5);ax.set_yticks(y,['Raw','8 bits','6 bits','4 bits'])
    lo,hi=[vals(rows,pre+side) for side in ('_lo','_hi')]
    ax.hlines(y,lo,hi,color=color,lw=3)
    ax.vlines(np.r_[lo,hi],np.r_[y,y]-.11,np.r_[y,y]+.11,lw=1.3,color=color)
    ax.scatter(vals(rows,'mean'),y,s=23,color=orange,edgecolor="white",lw=.6,zorder=5)
    ax.scatter(vals(rows,'doc'),y+.17,s=19,marker='D',facecolor=navy,edgecolor='white',lw=.4,zorder=4)
fig.supxlabel("Recall@1 difference (percentage points)",y=-.095,fontsize=10)
fig.legend(handles=[dot(orange,'o','Uniform-order mean'),dot(navy,'D','Ascending document ID')],
           loc="lower center",ncol=2,bbox_to_anchor=(.5,-.29),frameon=False,handletextpad=.2)
export(fig,"arguana")
fig,axes=plt.subplots(1,4,figsize=(7.15,3.22),gridspec_kw={'wspace':.24})
for ax,ds,title in zip(axes,['scifact','nfcorpus','arguana','scidocs'],['SciFact','NFCorpus','ArguAna','SCIDOCS']):
    rows=sorted([r for r in D if r['dataset']==ds and r['pair_sign']=='both'],
                key=lambda r:float(r['pair_width']))
    y=np.arange(len(rows))
    base(ax)
    ax.hlines(y,vals(rows,'pair_lo'),vals(rows,'pair_hi'),color=grey,lw=4.3)
    ax.hlines(y,vals(rows,'global_lo_seen'),vals(rows,'global_hi_seen'),color=teal,lw=1.9)
    ax.set_ylim(-1,len(rows));ax.set_yticks([])
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4,steps=[1,2,2.5,5,10]))
    ax.set_title(title+" ("+str(len(rows))+")",pad=7)
    ax.tick_params(axis='x',labelsize=8.5)
fig.supxlabel("Recall difference (percentage points)",y=-.058,fontsize=10)
fig.legend(handles=[key(grey,5,'Exact query-specific bounds'),key(teal,2,'Extremes observed with global orders')],
    loc="lower center",ncol=2,bbox_to_anchor=(.5,-.218),frameon=False,fontsize=9.1,handlelength=1.8)
export(fig,"global")
