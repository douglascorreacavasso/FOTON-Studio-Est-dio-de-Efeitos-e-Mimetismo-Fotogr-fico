"""FOTON fallback: SSIM RGB 8-bit, Lab D65 and CIEDE2000 (kL=kC=kH=1).
Requires only NumPy and OpenCV already used by the vision backend.
"""
import numpy as np
import cv2

def ssim_rgb8(a,b,*,data_range=255,channel_axis=-1,win_size=7):
    a=np.asarray(a); b=np.asarray(b)
    if a.shape!=b.shape or a.ndim!=3 or a.shape[-1]!=3 or a.dtype!=np.uint8 or b.dtype!=np.uint8 or min(a.shape[:2])<7 or (data_range,channel_axis,win_size)!=(255,-1,7):
        raise ValueError("Fallback SSIM exige RGB uint8 alinhado, >=7 px, janela 7 e intervalo 255.")
    x,y=a.astype(np.float64),b.astype(np.float64)
    mean=lambda z:cv2.boxFilter(z,-1,(7,7),normalize=True,borderType=cv2.BORDER_REFLECT)
    ux,uy=mean(x),mean(y)
    correction=49/48
    vx=correction*(mean(x*x)-ux*ux); vy=correction*(mean(y*y)-uy*uy)
    vxy=correction*(mean(x*y)-ux*uy)
    c1=(.01*255)**2;c2=(.03*255)**2
    score=(2*ux*uy+c1)*(2*vxy+c2)/((ux*ux+uy*uy+c1)*(vx+vy+c2))
    return float(score[3:-3,3:-3,:].mean(dtype=np.float64))

def rgb2lab_d65(rgb):
    a=np.asarray(rgb)
    if a.ndim<1 or a.shape[-1]!=3 or a.dtype!=np.uint8:raise ValueError("Lab exige RGB uint8.")
    s=a.astype(np.float64)/255.
    z=np.where(s>.04045,((s+.055)/1.055)**2.4,s/12.92)
    xyz=z @ np.array([[.412453,.357580,.180423],[.212671,.715160,.072169],[.019334,.119193,.950227]]).T
    xyz/=np.array([.95047,1.,1.08883])
    f=np.where(xyz>.008856,np.cbrt(xyz),7.787*xyz+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],axis=-1)

def delta_e_2000(lab1,lab2):
    x,y=np.asarray(lab1,dtype=np.float64),np.asarray(lab2,dtype=np.float64)
    if x.shape!=y.shape or x.ndim<1 or x.shape[-1]!=3 or not np.isfinite(x).all() or not np.isfinite(y).all():raise ValueError("Pares Lab finitos e alinhados requeridos.")
    L1,a1,b1=np.moveaxis(x,-1,0);L2,a2,b2=np.moveaxis(y,-1,0)
    C1=np.hypot(a1,b1);C2=np.hypot(a2,b2);C=(C1+C2)/2
    G=.5*(1-np.sqrt(C**7/(C**7+25**7)))
    aa1=(1+G)*a1; aa2=(1+G)*a2
    c1=np.hypot(aa1,b1);c2=np.hypot(aa2,b2)
    h1=np.mod(np.degrees(np.arctan2(b1,aa1)),360);h2=np.mod(np.degrees(np.arctan2(b2,aa2)),360)
    h1=np.where(c1==0,0,h1);h2=np.where(c2==0,0,h2)
    dL=L2-L1; dc=c2-c1
    dh=h2-h1; zero=c1*c2==0
    dh=np.where(zero,0,np.where(dh>180,dh-360,np.where(dh < -180,dh+360,dh)))
    dH=2*np.sqrt(c1*c2)*np.sin(np.radians(dh/2))
    lm=(L1+L2)/2;cm=(c1+c2)/2;hs=h1+h2
    hm=np.where(zero,hs,np.where(np.abs(h1-h2)<=180,hs/2,np.where(hs<360,(hs+360)/2,(hs-360)/2)))
    cos=lambda r:np.cos(np.radians(r))
    T=1-.17*cos(hm-30)+.24*cos(2*hm)+.32*cos(3*hm+6)-.20*cos(4*hm-63)
    sl=1+.015*(lm-50)**2/np.sqrt(20+(lm-50)**2)
    sc=1+.045*cm;sh=1+.015*cm*T
    theta=30*np.exp(-((hm-275)/25)**2)
    rt=-2*np.sqrt(cm**7/(cm**7+25**7))*np.sin(np.radians(2*theta))
    l,c,h=dL/sl,dc/sc,dH/sh
    return np.sqrt(np.maximum(0,l*l+c*c+h*h+rt*c*h))
