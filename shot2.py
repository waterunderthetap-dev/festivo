import json, subprocess, time, urllib.request, base64, websocket
PORT = 9399
proc = subprocess.Popen(["google-chrome","--headless=new","--no-sandbox","--disable-gpu",f"--remote-debugging-port={PORT}","--remote-allow-origins=*","--user-data-dir=/tmp/cdp-shot2","about:blank"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(3)
tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
ws = websocket.create_connection([t for t in tabs if t["type"]=="page"][0]["webSocketDebuggerUrl"], timeout=40)
_id=0
def call(m, **p):
    global _id; _id+=1; ws.send(json.dumps({"id":_id,"method":m,"params":p}))
    while True:
        r=json.loads(ws.recv())
        if r.get("id")==_id: return r.get("result",{})
def ev(x): return call("Runtime.evaluate",expression=x,returnByValue=True,awaitPromise=True).get("result",{}).get("value")
def shot(n):
    d=call("Page.captureScreenshot",format="png")["data"]; open(f"/app/conversations/6b227066d190b2d508078af6/{n}.png","wb").write(base64.b64decode(d))
call("Page.enable"); call("Runtime.enable"); call("Network.enable"); call("Network.setBlockedURLs",urls=["*telegram.org/js/*"])
call("Emulation.setDeviceMetricsOverride",width=390,height=844,deviceScaleFactor=2,mobile=True)
call("Emulation.setTouchEmulationEnabled",enabled=True)
call("Page.addScriptToEvaluateOnNewDocument", source=open("/tmp/inject.js").read())
call("Page.navigate",url="http://127.0.0.1:8095/"); time.sleep(6)
ev("document.querySelectorAll('.tabbar button')[1].click()"); time.sleep(2)
ev("(()=>{const b=[...document.querySelectorAll('button')].find(b=>/Humo Arena/.test(b.textContent));b.click()})()"); time.sleep(2.5)
shot("s_sheet_open")
ev("document.querySelectorAll('.tabbar button')[2].click()"); time.sleep(2)
ev("(()=>{const b=[...document.querySelectorAll('button')].find(b=>/Навруз/.test(b.textContent));if(b)b.click()})()"); time.sleep(2)
shot("s_ticket")
proc.terminate()
