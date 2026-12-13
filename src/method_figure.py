from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
ROOT=Path(__file__).resolve().parents[1]
fig,axes=plt.subplots(1,4,figsize=(7.1,1.9))
for i,ax in enumerate(axes):
    ax.set(xlim=(0,1),ylim=(0,1),aspect='equal');ax.axis('off')
    ax.plot([.05,.36],[.46,.46],c='#263645',lw=3);ax.plot([.65,.95],[.46,.46],c='#263645',lw=3);ax.plot([.62,.84],[.75,.95],c='#263645',lw=3)
    ax.scatter([.36,.65,.62],[.46,.46,.75],s=18,c='#263645',zorder=4)
    if i in [1,2]:
        ax.plot([.36,.65],[.46,.46],'--',c='#6a99b6',lw=1.5);ax.plot([.36,.62],[.46,.75],'--',c='#d49669',lw=1.5)
    if i==2:ax.text(.54,.78,'reject',color='#a45c3a',fontsize=8);ax.text(.47,.32,'keep',color='#29745b',fontsize=8)
    if i==3:ax.plot([.36,.65],[.46,.46],c='#29745b',lw=3)
    ax.set_title(['Observed raster','Local proposals','Geometry + margin\n+ obstacle/contact','Editable bridge'][i],fontsize=8)
fig.tight_layout();fig.savefig(ROOT/'figures/method.pdf')
