import json,sys,base64,subprocess,time,os
from playwright.sync_api import sync_playwright
def run(jobs,outdir):
    os.makedirs(outdir,exist_ok=True)
    srv=subprocess.Popen(["python3","-m","http.server","8765","--bind","127.0.0.1"],cwd=os.path.dirname(os.path.abspath(__file__)),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
      with sync_playwright() as p:
        b=p.chromium.launch(args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        pg=b.new_page(); errs=[]
        pg.on("console",lambda m: errs.append(m.text) if m.type=="error" else None)
        pg.goto("http://127.0.0.1:8765/render.html"); pg.wait_for_function("window.READY===true",timeout=90000)
        print("info",pg.evaluate("JSON.stringify(window.info)")[-80:])
        for name,pose,az,el in jobs:
            d=pg.evaluate("([p,a,e])=>snap(p,a,e)",[pose,az,el])
            open(f"{outdir}/{name}.png","wb").write(base64.b64decode(d.split(",")[1]))
        print("errors",errs)
        b.close()
    finally: srv.kill()
if __name__=="__main__":
    # usage: python3 drive.py [jobs.json] [frames]
    here=os.path.dirname(os.path.abspath(__file__))
    jp=sys.argv[1] if len(sys.argv)>1 else os.path.join(here,"jobs.json")
    od=sys.argv[2] if len(sys.argv)>2 else os.path.join(here,"frames")
    jobs=json.load(open(jp)); run(jobs,od)
