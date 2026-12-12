import cv2, numpy as np
DPI=600.0; PXMM=DPI/25.4
PAD_MM=4.5; NMS_MM=12.0

def detect(path, roi, n_expect):
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    x0,y0,x1,y1 = roi
    sub = img[y0:y1, x0:x1]
    hsv = cv2.cvtColor(sub, cv2.COLOR_BGR2HSV)
    sat = hsv[:,:,1].astype(np.float32)
    g   = sub[:,:,1].astype(np.float32)
    # thread = dark AND unsaturated; yellow kapton is bright and saturated
    thr = np.percentile(g, 8)
    mask = ((g < max(thr,60)) & (sat < 60)).astype(np.float32)
    # kill anything near tape: blur the saturation and veto high-sat neighbourhoods
    satblur = cv2.blur(sat, (int(PAD_MM*PXMM)|1,)*2)
    k = int(PAD_MM*PXMM)|1
    dens = cv2.blur(mask,(k,k))
    dens[satblur > 45] = 0
    r = int(NMS_MM*PXMM)|1
    mx = cv2.dilate(dens, np.ones((r,r),np.uint8))
    cand = np.argwhere((dens >= mx-1e-9) & (dens > 0.25))
    keep=[]; sep=NMS_MM*PXMM
    for yy,xx in sorted(cand, key=lambda p:-dens[p[0],p[1]]):
        if all((yy-Y)**2+(xx-X)**2 > sep**2 for Y,X in keep): keep.append((yy,xx))
        if len(keep)>=n_expect: break
    # centroid refine inside a pad-sized window
    h=int(PAD_MM*PXMM/2)
    pts=[]
    for yy,xx in keep:
        w = mask[max(0,yy-h):yy+h, max(0,xx-h):xx+h]
        if w.sum()<10: pts.append((xx+x0, yy+y0)); continue
        ys,xs = np.nonzero(w)
        pts.append((xs.mean()+max(0,xx-h)+x0, ys.mean()+max(0,yy-h)+y0))
    return img, np.array(pts,float)

def cluster(v, tol):
    s=np.sort(v); gs=[[s[0]]]
    for x in s[1:]:
        (gs[-1] if x-gs[-1][-1]<=tol else gs.append([]) or gs[-1]).append(x)
    return [float(np.mean(g)) for g in gs],[len(g) for g in gs]

out={}
for name, roi in [("cols",(1700,850,5400,3150)), ("rows",(3000,700,6300,3300))]:
    img, pts = detect(f"{name}.png", roi, 35)
    cx,nx = cluster(pts[:,0], 6*PXMM); cy,ny = cluster(pts[:,1], 6*PXMM)
    print(f"=== {name}: {len(pts)} pads   x-groups {nx}   y-groups {ny}")
    print("   x mm:", " ".join(f"{v/PXMM:7.2f}" for v in cx))
    print("   y mm:", " ".join(f"{v/PXMM:7.2f}" for v in cy))
    print("   dx  :", " ".join(f"{(b-a)/PXMM:7.2f}" for a,b in zip(cx,cx[1:])))
    print("   dy  :", " ".join(f"{(b-a)/PXMM:7.2f}" for a,b in zip(cy,cy[1:])))
    np.save(f"_{name}_pts.npy", pts)
    ov=img.copy()
    for x,y in pts: cv2.rectangle(ov,(int(x-55),int(y-55)),(int(x+55),int(y+55)),(0,0,255),6)
    cv2.imwrite(f"_ov_{name}.png", cv2.resize(ov,(1400,990)))
