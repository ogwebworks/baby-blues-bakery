"""Turns the blush icing of the cake films baby blue, leaving flowers, jam, sponge and cream as they are.
The films were rendered with blush icing; film_pack.py runs every frame through turn()."""
import numpy as np
from PIL import Image, ImageFilter
M1=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]],np.float32); M2=np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]],np.float32)
I1=np.linalg.inv(M1).astype(np.float32); I2=np.linalg.inv(M2).astype(np.float32)
lin=lambda c: np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); srgb=lambda c: np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055)
def lab(rgb): return np.cbrt(np.maximum(lin(rgb)@M1.T,0))@M2.T
def rgb(L): return srgb(np.clip(((L@I2.T)**3)@I1.T,0,1))
hx=lambda h: np.array([int(h[i:i+2],16)/255 for i in (1,3,5)],np.float32)
P,B=lab(hx('#f9c6d3')),lab(hx('#a9d3f0')); hp=np.arctan2(P[2],P[1]); cp=np.hypot(P[1],P[2])/P[0]; hb=np.arctan2(B[2],B[1]); cb=np.hypot(B[1],B[2])/B[0]
st=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def turn(im,hi=(.102,.132),r=None):
    a=np.asarray(im.convert('RGBA')).astype(np.float32)/255; L=lab(a[...,:3]); C=np.hypot(L[...,1],L[...,2]); h=np.arctan2(L[...,2],L[...,1]); s=C/np.maximum(L[...,0],1e-3)
    dh=np.abs((h-hp+np.pi)%(2*np.pi)-np.pi); m=(1-st(np.radians(38),np.radians(62),dh))*(1-st(*hi,s))*st(.012,.035,s)*st(.16,.3,L[...,0])
    r=r or max(2,round(max(im.size)/130)); g=Image.fromarray((m*(a[...,3]>.5)*255).astype(np.uint8)); core=g.filter(ImageFilter.GaussianBlur(.8)).filter(ImageFilter.MinFilter(2*r+1)).filter(ImageFilter.MaxFilter(2*r+1+4)).filter(ImageFilter.GaussianBlur(1.2)); wide=core.filter(ImageFilter.MaxFilter(4*r+1)).filter(ImageFilter.GaussianBlur(1.2)); q=lambda x: np.asarray(x).astype(np.float32)/255; m=np.maximum(m*q(core),m*q(wide)*(1-st(.075,.1,s)))  # big smooth surfaces, then their paler edges
    # icing share: how pink this pixel is, compared with plain icing; the same share becomes blue
    k=s/cp; h2=hb-np.radians(4.5)+((h-hp+np.pi)%(2*np.pi)-np.pi)*.35; C2=L[...,0]*cb*np.minimum(k,1.9)*.93; L2=L.copy(); L2[...,0]=L[...,0]*(1+B[0]-P[0]+.028); L2[...,1]=C2*np.cos(h2); L2[...,2]=C2*np.sin(h2); o=a.copy(); o[...,:3]=rgb(L*(1-m[...,None])+L2*m[...,None])
    w=(1-st(.034,.058,s))*(1-st(np.radians(45),np.radians(70),dh))*(1-m); n=np.maximum(L[...,0],1e-3); L3=L.copy(); L3[...,1]=L[...,1]*.12-.004*n; L3[...,2]=L[...,2]*.12-.006*n; o[...,:3]=o[...,:3]*(1-w[...,None])+rgb(L3)*w[...,None]  # bounce light
    return Image.fromarray((np.clip(o,0,1)*255+.5).astype(np.uint8),'RGBA')
