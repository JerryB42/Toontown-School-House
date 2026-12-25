import sys, base64, time
sys.path.insert(0, sys.argv[1]); from cdp import Page
p = Page(int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]) if len(sys.argv) > 6 else 1)
p.call('Page.navigate', url='file:///' + sys.argv[2].replace('\\', '/')); time.sleep(1.2)
p.call('Runtime.evaluate', expression='document.fonts.ready.then(()=>1)', awaitPromise=True)
p.call('Emulation.setDefaultBackgroundColorOverride', color={'r': 0, 'g': 0, 'b': 0, 'a': 0})
open(sys.argv[3], 'wb').write(base64.b64decode(p.call('Page.captureScreenshot', format='png')['data']))
import urllib.request; urllib.request.urlopen('http://127.0.0.1:9333/json/close/' + p.info['id'])
print('drawn')
