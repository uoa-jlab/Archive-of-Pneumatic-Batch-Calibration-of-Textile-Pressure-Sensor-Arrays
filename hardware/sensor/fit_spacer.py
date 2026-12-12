"""Fit the real pad grids from the scans, measure the layer-to-layer mismatch,
and emit a spacer whose holes sit where the pads actually are."""
import cv2, csv, numpy as np
DPI=600.0; PXMM=DPI/25.4
NCOL,NROW=7,5; TRACE=4.0; ALIGN_ERR=0.5

def to_grid(pts):
    """Order scattered centres as grid[r][c], top row first."""
    p = pts[np.argsort(pts[:,1])]
    bands = [p[i*NCOL:(i+1)*NCOL] for i in range(NROW)]
    return np.array([b[np.argsort(b[:,0])] for b in bands])   # (NROW,NCOL,2)

def pad_extent(path, pts):
    """Median pad block size, from the stitch mask around each centre."""
    img=cv2.imread(path); hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV)
    g=img[:,:,1].astype(np.float32); sat=hsv[:,:,1].astype(np.float32)
    m=((g<max(np.percentile(g,8),60))&(sat<60)).astype(np.uint8)
    h=int(5.0*PXMM)
    ws,hs=[],[]
    for x,y in pts:
        w=m[int(y)-h:int(y)+h, int(x)-h:int(x)+h]
        if w.size==0: continue
        cs=w.sum(0); rs=w.sum(1)
        ws.append((cs>0.5*cs.max()).sum()/PXMM); hs.append((rs>0.5*rs.max()).sum()/PXMM)
    return float(np.median(ws)), float(np.median(hs))

def kabsch_resid(A,B):
    Ac,Bc=A-A.mean(0),B-B.mean(0)
    U,_,Vt=np.linalg.svd(Bc.T@Ac); d=np.sign(np.linalg.det(Vt.T@U.T))
    R=Vt.T@np.diag([1,d])@U.T
    return np.linalg.norm(Ac-Bc@R.T,axis=1)

def derotate(G):
    """Rotate the measured grid so its mean row direction lies along +x."""
    rowdir=(G[:,-1,:]-G[:,0,:]).mean(0); th=np.arctan2(rowdir[1],rowdir[0])
    R=np.array([[np.cos(-th),-np.sin(-th)],[np.sin(-th),np.cos(-th)]])
    F=(G.reshape(-1,2)@R.T)
    return F.reshape(G.shape), np.degrees(th)

G={}
for n in ("rows","cols"):
    pts=np.load(f"_{n}_pts.npy")/PXMM
    G[n]=to_grid(pts)
    pw,ph=pad_extent(f"{n}.png", np.load(f"_{n}_pts.npy"))
    sx=(G[n][:,-1,0]-G[n][:,0,0]).mean(); sy=(G[n][-1,:,1]-G[n][0,:,1]).mean()
    print(f"{n}:  x span {sx:6.2f} (scale {sx/120:.4f})   "
          f"y span {sy:6.2f} (scale {sy/80:.4f})   pad {pw:.2f} x {ph:.2f} mm")
    with open(f"{n}_pads.csv","w",newline="") as f:
        w=csv.writer(f); w.writerow(["col","row","x_mm","y_mm"])
        for r in range(NROW):
            for c in range(NCOL): w.writerow([c,r,f"{G[n][r,c,0]:.3f}",f"{G[n][r,c,1]:.3f}"])

A=G["rows"].reshape(-1,2); B=G["cols"].reshape(-1,2)
best=None
for fc in (False,True):
    for fr in (False,True):
        Bv=G["cols"][::-1] if fr else G["cols"]
        Bv=Bv[:,::-1] if fc else Bv
        res=kabsch_resid(A,Bv.reshape(-1,2))
        if best is None or res.max()<best[0].max(): best=(res,fc,fr)
res,fc,fr=best
print(f"\nlayer fit (cols flipped: cols={fc} rows={fr})")
print(f"  mismatch  rms {res.mean():.2f}  max {res.max():.2f} mm")
print(f"  worst-node pad overlap: {max(0,4.0-res.max()):.2f} / 4.00 mm "
      f"({max(0,(4.0-res.max())/4)*100:.0f} %)")

PAD_EFF=max(pad_extent('rows.png', np.load('_rows_pts.npy')))
need_a=PAD_EFF+2*ALIGN_ERR; need_l=TRACE+2*res.max()
hole=max(8.0, np.ceil(max(need_a,need_l)*2)/2)
print(f"\nhole: pad{PAD_EFF:.1f}+align needs {need_a:.1f}, "
      f"trace+mismatch needs {need_l:.1f}  ->  {hole:.1f} mm")

F,th=derotate(G["rows"]); print(f"rows scan rotation removed: {th:+.2f} deg")
np.save("_rows_fit.npy", F.reshape(-1,2)); np.save("_hole.npy", np.array([hole]))
