"""Emit the spacer at the measured pad positions (run fit_spacer.py first)."""
import numpy as np, struct
from pathlib import Path
OUT=Path(__file__).parent
THICK=0.8; EDGE_MARGIN=10.0; PAD_EFF=4.78; ALIGN=0.5

def write_svg(p,W,H,holes,sizes):
    fy=lambda y:H-y
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}mm" height="{H:.2f}mm" viewBox="0 0 {W:.2f} {H:.2f}">',
       f'<rect x="0" y="0" width="{W:.2f}" height="{H:.2f}" fill="none" stroke="#000" stroke-width="0.2"/>']
    for (cx,cy),k in zip(holes,sizes):
        s.append(f'<rect x="{cx-k/2:.3f}" y="{fy(cy+k/2):.3f}" width="{k:.3f}" height="{k:.3f}" rx="1" fill="none" stroke="#000" stroke-width="0.2"/>')
    s.append('</svg>'); p.write_text("\n".join(s))

def write_stl(p,W,H,holes,sizes,t):
    rects=[(cx-k/2,cx+k/2,cy-k/2,cy+k/2) for (cx,cy),k in zip(holes,sizes)]
    xs=sorted({0.0,W}|{v for r in rects for v in r[:2]})
    ys=sorted({0.0,H}|{v for r in rects for v in r[2:]})
    def solid(i,j):
        if not(0<=i<len(xs)-1 and 0<=j<len(ys)-1): return False
        mx,my=(xs[i]+xs[i+1])/2,(ys[j]+ys[j+1])/2
        return not any(a<mx<b and c<my<d for a,b,c,d in rects)
    T=[]
    q=lambda a,b,c,d:(T.append((a,b,c)),T.append((a,c,d)))
    for j in range(len(ys)-1):
        for i in range(len(xs)-1):
            if not solid(i,j): continue
            x0,x1,y0,y1=xs[i],xs[i+1],ys[j],ys[j+1]
            q((x0,y0,t),(x1,y0,t),(x1,y1,t),(x0,y1,t)); q((x0,y0,0),(x0,y1,0),(x1,y1,0),(x1,y0,0))
            if not solid(i,j-1): q((x0,y0,0),(x1,y0,0),(x1,y0,t),(x0,y0,t))
            if not solid(i,j+1): q((x1,y1,0),(x0,y1,0),(x0,y1,t),(x1,y1,t))
            if not solid(i-1,j): q((x0,y1,0),(x0,y0,0),(x0,y0,t),(x0,y1,t))
            if not solid(i+1,j): q((x1,y0,0),(x1,y1,0),(x1,y1,t),(x1,y0,t))
    with p.open("wb") as f:
        f.write(b"\0"*80); f.write(struct.pack("<I",len(T)))
        for a,b,c in T:
            n=np.cross(np.subtract(b,a),np.subtract(c,a)); n=n/(np.linalg.norm(n) or 1)
            f.write(struct.pack("<3f",*n))
            for v in (a,b,c): f.write(struct.pack("<3f",*v))
            f.write(b"\0\0")
    return len(T)

def window(hole, pad=PAD_EFF, align=ALIGN):
    return hole/2 + pad/2 + align, hole - 0.5

g0=np.load("_rows_fit.npy")

for name,sizes in [("spacer_5x7_h9_t08",[9.0]*35),
                   ("spacer_5x7_h8_t08",[8.0]*35),
                   ("spacer_5x7_h10_t08",[10.0]*35)]:
    half=max(sizes)/2
    g=g0-g0.min(0)+half+EDGE_MARGIN
    W=float(g[:,0].max()+half+EDGE_MARGIN); H=float(g[:,1].max()+half+EDGE_MARGIN)
    write_svg(OUT/f"{name}.svg",W,H,g,sizes)
    n=write_stl(OUT/f"{name}.stl",W,H,g,sizes,THICK)
    lo,hi=window(max(sizes))
    print(f"{name}: sheet {W:.1f} x {H:.1f} x {THICK}   hole(1,1) at ({g[0,0]:.2f}, {g[0,1]:.2f})   {n} tris")
    for s in sorted(set(sizes)):
        a,b=window(s); print(f"    hole {s:>4.1f} -> patch {a:.1f}-{b:.1f} mm (aim {(a+b)/2:.1f})")
print(f"\nborder: {EDGE_MARGIN:.0f} mm from hole edge to sheet edge")
