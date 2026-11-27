import json,io,base64,sys,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
# usage: python3 pack.py [scale=0.5] [webp_q=80]  -> atlas.png, atlas.webp, atlas.json, atlas.final.png
from PIL import Image
J=json.load(open('jobs.json')); S=float(sys.argv[1]) if len(sys.argv)>1 else 0.5
CW,CH=300,440
fr=[]
for name,pose,az,el in J:
    im=Image.open(f'frames/{name}.png').convert('RGBA')
    im=im.resize((round(CW*S),round(CH*S)),Image.LANCZOS)
    bb=im.getchannel('A').point(lambda a:255 if a>8 else 0).getbbox()
    x0,y0,x1,y1=bb; x0=max(0,x0-1);y0=max(0,y0-1);x1=min(im.width,x1+1);y1=min(im.height,y1+1)
    crop=im.crop((x0,y0,x1,y1))
    fr.append(dict(n=name,im=crop,ox=x0-im.width/2,oy=y1-im.height))  # ox: left edge vs root x; bottom = ground
# shelf pack, width ~ 1024
W=1024; x=y=rowh=0
for f in sorted(fr,key=lambda f:-f['im'].height):
    w,h=f['im'].size
    if x+w>W: x=0;y+=rowh+1;rowh=0
    f['x'],f['y']=x,y; x+=w+1; rowh=max(rowh,h)
H=y+rowh
at=Image.new('RGBA',(W,H),(0,0,0,0))
for f in fr: at.alpha_composite(f['im'],(f['x'],f['y']))
# trim width
bb=at.getbbox(); at=at.crop((0,0,bb[2],H))
at.save('atlas.png')
res={}
for q in (70,80,88):
    b=io.BytesIO(); at.save(b,'WEBP',quality=q,alpha_quality=80,method=6); res[q]=b.getvalue(); print('webp q',q,len(b.getvalue()))
b=io.BytesIO(); at.quantize(64,method=Image.Quantize.FASTOCTREE).save(b,'PNG',optimize=True); print('png64',len(b.getvalue()))
# atlas.final.png = the 96-colour palette PNG that build.py inlines (budget ~<= 90 KB)
at.quantize(96,method=Image.Quantize.FASTOCTREE).save('atlas.final.png','PNG',optimize=True); print('atlas.final.png',os.path.getsize('atlas.final.png'))
q=int(sys.argv[2]) if len(sys.argv)>2 else 80
open('atlas.webp','wb').write(res[q])
m={"w":at.width,"h":at.height,"scale":S,"q":q,"frames":{f['n']:[f['x'],f['y'],f['im'].width,f['im'].height,round(f['ox']),round(f['oy'])] for f in fr},
   "note":"[x,y,w,h,ox,oy]: ox = left edge relative to body root x; oy = bottom edge relative to ground (<=0)"}
json.dump(m,open('atlas.json','w'),separators=(',',':'))
print(at.size, 'json',len(json.dumps(m)))
