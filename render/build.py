# build.py: inline atlas.final.png + atlas.json into asimov-walker.src.js -> ../asimov-walker.js
# usage: python3 build.py [out_path]   (default: ../asimov-walker.js, the repo root)
import base64,json,os,sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
out=sys.argv[1] if len(sys.argv)>1 else '../asimov-walker.js'
s=open('asimov-walker.src.js',encoding='utf-8').read()
m=json.load(open('atlas.json')); m.pop('q',None); m['png']='96-colour palette PNG'
s=s.replace('__ATLAS_B64__',base64.b64encode(open('atlas.final.png','rb').read()).decode()).replace('__ATLAS_MAP__',json.dumps(m,separators=(',',':')))
d=os.path.dirname(out)
if d: os.makedirs(d,exist_ok=True)
open(out,'w',encoding='utf-8').write(s); print(out,len(s.encode()),'bytes')
