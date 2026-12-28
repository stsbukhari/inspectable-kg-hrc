import json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from kg_repair import wilson
fa=[];fb=[]
for s in range(4):
    r=json.load(open(f'results_seed{s}.json')); fa+=[x for x in r['fa_records'] if x['flipped']]; fb+=r['FB']
kinds=[('con','Contrastive (system)'),('shared','Shared neighbours'),('rand','Random shared triples'),('nbr','Term neighbours')]
groups=['Term-local\nfalse triples','Batch error\n(100 triples)','Batch error\n(400 triples)']
vals={}
for k,_ in kinds:
    a=wilson(sum(x['hit_'+k] for x in fa),len(fa))
    row=[a]
    for b in (100,400):
        x=[y for y in fb if y['b']==b]; br=sum(y['broken'] for y in x)
        row.append(wilson(sum(y['hits'][k] for y in x),br))
    vals[k]=row
cols=['#1f4e79','#5b9bd5','#a5a5a5','#d9d9d9']
fig,ax=plt.subplots(figsize=(6.4,3.2))
w=0.2
for i,(k,lab) in enumerate(kinds):
    xs=[g+(i-1.5)*w for g in range(3)]
    p=[v[0] for v in vals[k]]; lo=[v[0]-max(0,v[1]) for v in vals[k]]; hi=[v[2]-v[0] for v in vals[k]]
    ax.bar(xs,p,w,color=cols[i],edgecolor='black',linewidth=0.4,label=lab,yerr=[lo,hi],capsize=2,error_kw={'linewidth':0.6})
ax.axhline(0.5,color='black',linestyle=':',linewidth=0.8)
ax.set_xticks(range(3)); ax.set_xticklabels(groups,fontsize=8)
ax.set_ylabel('Share of changed decisions whose\nfive shown triples contain a fault',fontsize=8)
ax.set_ylim(0,1.05); ax.tick_params(axis='y',labelsize=8)
for s in ['top','right']: ax.spines[s].set_visible(False)
ax.legend(fontsize=7,frameon=False,ncol=2,loc='upper right')
import sys
out = sys.argv[1] if len(sys.argv) > 1 else 'fig_hits.pdf'
fig.tight_layout(); fig.savefig(out)
print(vals)
