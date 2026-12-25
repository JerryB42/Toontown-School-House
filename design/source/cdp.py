import base64, json, os, socket, struct, sys, time, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); BASE = 'http://127.0.0.1:9333'
class Page:
    def __init__(self, w, h, scale=1.25):
        r = urllib.request.Request(BASE + '/json/new?about:blank', method='PUT'); self.info = json.load(urllib.request.urlopen(r))
        path = self.info['webSocketDebuggerUrl'].split('9333', 1)[1]; self.s = socket.create_connection(('127.0.0.1', 9333), 20); self.n = 0; self.events = []
        self.s.sendall(('GET %s HTTP/1.1\r\nHost: 127.0.0.1:9333\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n' % (path, base64.b64encode(os.urandom(16)).decode())).encode())
        b = b''
        while b'\r\n\r\n' not in b: b += self.s.recv(1)
        self.call('Runtime.enable'); self.call('Page.enable'); self.call('Log.enable'); self.call('Network.enable'); self.call('Network.setCacheDisabled', cacheDisabled=True)
        self.call('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=scale, mobile=False)
    def take(self, n):
        b = b''
        while len(b) < n: b += self.s.recv(n - len(b))
        return b
    def read(self):
        data = b''
        while True:
            a, l = self.take(2); l &= 127
            if l == 126: l = struct.unpack('>H', self.take(2))[0]
            elif l == 127: l = struct.unpack('>Q', self.take(8))[0]
            data += self.take(l)
            if a & 128: return json.loads(data)
    def call(self, method, **params):
        self.n += 1; p = json.dumps({'id': self.n, 'method': method, 'params': params}).encode(); m = os.urandom(4)
        head = bytes([129]) + (bytes([128 | len(p)]) if len(p) < 126 else bytes([254]) + struct.pack('>H', len(p)) if len(p) < 65536 else bytes([255]) + struct.pack('>Q', len(p)))
        self.s.sendall(head + m + bytes(c ^ m[i % 4] for i, c in enumerate(p)))
        while True:
            r = self.read()
            if r.get('id') == self.n:
                if 'error' in r: raise RuntimeError(r['error'])
                return r['result']
            if r.get('method') in ('Runtime.exceptionThrown', 'Log.entryAdded'): self.events.append(json.dumps(r['params'])[:300])
    def js(self, code):
        r = self.call('Runtime.evaluate', expression=code, awaitPromise=True, returnByValue=True)
        if 'exceptionDetails' in r: raise RuntimeError(r['exceptionDetails'].get('exception', {}).get('description'))
        return r['result'].get('value')
    def open(self, url):
        self.call('Page.navigate', url=url); time.sleep(.3)
        self.js("(async()=>{while(document.readyState!='complete')await new Promise(r=>setTimeout(r,30));await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode().catch(()=>0)));await new Promise(r=>setTimeout(r,250))})()")
    def shot(self, name):
        open(H + '/ui_%s.png' % name, 'wb').write(base64.b64decode(self.call('Page.captureScreenshot', format='png')['data']))
    def close(self): urllib.request.urlopen(BASE + '/json/close/' + self.info['id']).read()
