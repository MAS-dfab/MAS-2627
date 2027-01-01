# Stage 8d-1 study, off the canvas (2027-01-01). Run with env mas26_t1.
"""Stage 8d-1: drawing of the M4 tongue joint, true size in mm. Bead 3 mm, layer 1.3 mm."""
import sys,numpy as np,matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Polygon
CA,CB,CC,CM="#2b6ca3","#d9822b","#4f9d69","#333333"
fig,ax=plt.subplots(1,3,figsize=(19.2,10.8),gridspec_kw=dict(width_ratios=(1,1,.86)),dpi=100); fig.subplots_adjust(.02,.03,.985,.84,.05)
view=[(-62,88,-78,92),(-62,88,-78,92),(-45,90,-80,90)]
for a,v in zip(ax,view): a.set_xlim(v[0],v[1]); a.set_ylim(v[2],v[3]); a.set_aspect("equal"); a.axis("off")
fig.canvas.draw()
def bead(a,pts,c,w=3.0,z=3):
    k=a.transData.transform([(0,0),(1,0)]); s=(k[1,0]-k[0,0])*72/fig.dpi
    a.plot(*np.array(pts,float).T,color=c,lw=w*s,solid_capstyle="butt",solid_joinstyle="miter",zorder=z)
def note(a,t,xy,to,ha="left"): a.annotate(t,xy,to,fontsize=12.5,ha=ha,va="center",arrowprops=dict(arrowstyle="-",color="#555",lw=1),zorder=20)
# y up = away from the room. face centre line y=1.5, second wall 19.5, back 47.5 (40 mm of air in all), tongue 51 + 54, 0.5 mm of play
F,I,B,T=1.5,19.5,47.5,51.0
def tray_a(a):
    bead(a,[(-62,F),(-3.5,F)],CA); bead(a,[(-62,I),(-3.5,I)],CA); bead(a,[(-2,0),(-2,B)],CA)                      # face, second wall, side wall
    bead(a,[(-62,B),(-10,B),(-4,T),(37,T)],CA); bead(a,[(-5,T+3),(37,T+3)],CA)                                     # back, stepping behind the neighbour: 2 beads
    bead(a,[(8,T+4.5),(8,T+10.9),(28,T+10.9),(28,T+4.5)],CA)                                                     # nut pocket
def tray_b(a,dy=0):
    bead(a,[(1.5,F+dy),(11.5,F+dy)],CB); bead(a,[(24.5,F+dy),(88,F+dy)],CB); bead(a,[(1.5,I+dy),(11.5,I+dy)],CB); bead(a,[(24.5,I+dy),(88,I+dy)],CB)
    bead(a,[(1.5,B+dy),(15.6,B+dy)],CB); bead(a,[(20.4,B+dy),(88,B+dy)],CB)
    bead(a,[(7.5,B-3+dy),(15.6,B-3+dy)],CB); bead(a,[(20.4,B-3+dy),(28.5,B-3+dy)],CB)                              # second bead under the screw head
    for x in(10,26): bead(a,[(x,F+dy),(x,B+dy)],CB)                                                              # channel = two ribs
def bolt(a,y):  # y = underside of the head
    a.add_patch(Rectangle((13.5,y-.8),9,.8,color="#999",zorder=8)); a.add_patch(Rectangle((14.5,y-4.8),7,4,color=CM,zorder=8)); a.add_patch(Rectangle((16,y),4,16,color=CM,zorder=7))
def nut(a): 
    for x in(14.5,20): a.add_patch(Rectangle((x,T+4.6),1.5,3.2,color="#777",zorder=9))
def cap(a,y): bead(a,[(10.6,y-1.2),(25.4,y-1.2)],CC,2.4,10); bead(a,[(12.4,y),(12.4,y+9)],CC,1.8,10); bead(a,[(23.6,y),(23.6,y+9)],CC,1.8,10)
# 1 before
a=ax[0]; tray_a(a); nut(a); tray_b(a,-42); bolt(a,-18); cap(a,-56)
a.annotate("",(70,38),(70,14),arrowprops=dict(arrowstyle="-|>",lw=2.5,color="#555")); a.set_title("1  Side seam, before: the next tray is put on from the room",fontsize=15,loc="left")
note(a,"tongue: the back line of tray A\nruns on behind its neighbour",(34,T+1.5),(44,76)); note(a,"M4 nut, put into its pocket\nbefore assembly",(15,T+7),(-60,80)); note(a,"tray A",(-40,F),(-58,12)); note(a,"tray B",(60,F-42),(66,-52)); note(a,"cap",(25,-57),(38,-57))
# 2 fastened
a=ax[1]; tray_a(a); tray_b(a); nut(a); bolt(a,B-4.5); cap(a,0)
a.add_patch(Rectangle((16,-62),4,44,color="#bbb",zorder=5)); a.annotate("",(18,-5),(18,-17),arrowprops=dict(arrowstyle="-|>",lw=2,color="#999"))
a.set_title("2  Fastened: one M4 x 16, all work from the room side",fontsize=15,loc="left")
note(a,"channel between two ribs guides the bolt\nand keeps the cavity closed",(26,32),(36,70)); note(a,"shared side wall: tray A closes tray B",(-2,10),(-60,-14)); note(a,"screwdriver, then cap",(18,-45),(28,-45)); note(a,"second wall",(-40,I),(-58,30)); note(a,"face (room side)",(70,F),(44,-14)); note(a,"back",(-45,B),(-58,58))
a.annotate("",(85,3),(85,46),arrowprops=dict(arrowstyle="<->",lw=1,color="#555")); a.text(83,36,"about 43 mm",rotation=90,ha="right",va="center",fontsize=11)
# 3 end seam, cut along the build direction (vertical = printing direction)
a=ax[2]; off=lambda y:y-3
seam=0
bead(a,[(F,-75),(F,-1)],CA); bead(a,[(I,-75),(I,-1)],CA); bead(a,[(B,-75),(B,-12),(T,0),(T,36)],CA); bead(a,[(T+3,-2),(T+3,36)],CA); bead(a,[(T+4.5,3),(T+10.9,15),(T+10.9,36)],CA)
bead(a,[(F,1),(F,10)],CB); bead(a,[(F,27),(F,79)],CB); bead(a,[(I,1),(I,10)],CB); bead(a,[(I,27),(I,79)],CB); bead(a,[(B,1),(B,16)],CB); bead(a,[(B,22),(B,79)],CB); bead(a,[(B-3,9),(B-3,16)],CB); bead(a,[(B-3,22),(B-3,29)],CB); bead(a,[(0,2),(49,2)],CB,3.9)
a.add_patch(Rectangle((B-4.5,17),16,4,color=CM,zorder=7)); a.add_patch(Rectangle((B-9.3,15.5),4,7,color=CM,zorder=8)); a.add_patch(Rectangle((B-5.3,14.5),.8,9,color="#999",zorder=8))
for y in(15.5,21): a.add_patch(Rectangle((T+4.6,y),3.2,1.5,color="#777",zorder=9))
bead(a,[(-1.2,10.5),(-1.2,26.5)],CC,2.4,10)
a.annotate("",(-22,-20),(-22,-66),arrowprops=dict(arrowstyle="-|>",lw=3,color="#555")); a.text(-26,-43,"printing direction",rotation=90,ha="right",va="center",fontsize=12.5)
a.set_title("3  End seam: tongue on top of the print",fontsize=15,loc="left")
note(a,"leans under 30°,\nno supports",(50,-6),(58,-34)); note(a,"closed end of\ntray B: 3 layers\non the bed",(6,2),(-44,40)); note(a,"tray B",(F,66),(-22,70)); note(a,"tray A",(F,-60),(8,-66))
fig.text(.02,.945,"M4 tongue joint between trays",fontsize=24,weight="bold"); fig.text(.02,.905,"Sections at true proportions, mm. Blue: tray already mounted. Orange: next tray. Green: cap. Walls are 3 mm beads, tongue and bolt seat are two beads.",fontsize=14)
plt.savefig("data/v2_stage8d_joint.png"); 
