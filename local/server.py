#!/usr/bin/env python3
"""Local-only Print Studio server. No image uploads to external services."""
import base64, io, json, os, re, sys, tempfile, subprocess, shutil, webbrowser, threading, importlib.util
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote
ROOT=Path(__file__).resolve().parent
AI=all(importlib.util.find_spec(m) is not None for m in ['torch','transformers','PIL','numpy','sentencepiece'])
LOCK=threading.Lock(); models=None

def segment(payload):
    global models
    import torch, numpy as np
    from PIL import Image, ImageFilter
    from transformers import AutoProcessor, CLIPSegForImageSegmentation, AutoTokenizer, AutoModelForSeq2SeqLM
    img=Image.open(io.BytesIO(base64.b64decode(payload['image'].split(',',1)[1]))).convert('RGB')
    text=payload['prompt'].strip()[:500]
    text=re.sub(r'(?i)\b(scontorna|ritaglia|seleziona|isola|mantieni|estrai)\b','',text)
    text=re.split(r'(?i)[,;]?\s*(?:elimina|rimuovi|senza)\s+(?:lo\s+|il\s+)?sfondo',text)[0]
    parts=[s.strip(' .,!') for s in re.split(r'(?i)\s+(?:e|ed|and)\s+|[,;\n]+',text) if s.strip(' .,!')][:8]
    if not parts: raise ValueError('Indica uno o più soggetti da mantenere.')
    with LOCK:
        if models is None:
            mid='CIDAS/clipseg-rd64-refined'; tid='Helsinki-NLP/opus-mt-it-en'
            models=(AutoProcessor.from_pretrained(mid),CLIPSegForImageSegmentation.from_pretrained(mid).eval(),AutoTokenizer.from_pretrained(tid),AutoModelForSeq2SeqLM.from_pretrained(tid).eval())
        proc,model,tok,trans=models
        with torch.inference_mode():
            tokens=tok(parts,return_tensors='pt',padding=True,truncation=True)
            prompts=tok.batch_decode(trans.generate(**tokens,max_new_tokens=64),skip_special_tokens=True)
            inputs=proc(text=prompts,images=[img]*len(prompts),padding=True,return_tensors='pt')
            logits=model(**inputs).logits
            if logits.ndim==2: logits=logits.unsqueeze(0)
            probs=torch.sigmoid(logits).amax(dim=0).cpu().numpy()
    threshold=max(.05,min(.95,float(payload.get('threshold',.45))))
    a=np.clip((probs-threshold+.035)/.07,0,1)
    m=Image.fromarray((a*255).astype('uint8')).resize(img.size,Image.Resampling.BICUBIC)
    out=io.BytesIO(); m.save(out,format='PNG'); return out.getvalue()

def convert(data,name):
    from PIL import Image
    ext=Path(name).suffix.lower()
    if ext=='.pdf':
        import fitz
        with fitz.open(stream=data,filetype='pdf') as doc:
            p=doc[0]; scale=min(300/72,3600/max(p.rect.width,p.rect.height)); return p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=True).tobytes('png')
    if ext in ('.eps','.ps'):
        gs=next((x for x in ['gs','gswin64c','gswin32c'] if shutil.which(x)),None)
        if not gs: raise ValueError('Per importare EPS installa Ghostscript e aggiungilo al PATH.')
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/'input.eps'; out=Path(td)/'out.png';src.write_bytes(data)
            subprocess.run([gs,'-dSAFER','-dBATCH','-dNOPAUSE','-dEPSCrop','-dFirstPage=1','-dLastPage=1','-sDEVICE=pngalpha','-r200',f'-sOutputFile={out}',str(src)],check=True,timeout=60,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            return out.read_bytes()
    try:
        import pillow_heif; pillow_heif.register_heif_opener()
    except ImportError: pass
    img=Image.open(io.BytesIO(data)); img.thumbnail((3600,3600)); out=io.BytesIO(); img.convert('RGBA').save(out,format='PNG');return out.getvalue()

class Handler(BaseHTTPRequestHandler):
    def respond(self,data,typ='text/plain; charset=utf-8',code=200):
        self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path in ('/','/PrintStudio.html'): self.respond((ROOT/'PrintStudio.html').read_bytes(),'text/html; charset=utf-8')
        elif self.path=='/api/status': self.respond(json.dumps({'ai':AI}).encode(),'application/json')
        else: self.respond(b'Not found',code=404)
    def do_POST(self):
        origin=self.headers.get('Origin');host=self.headers.get('Host','')
        if origin and origin not in ('http://'+host,'https://'+host): return self.respond(b'Origin not allowed',code=403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=100*1024*1024: raise ValueError('File vuoto o oltre 100 MB.')
            data=self.rfile.read(n)
            if self.path=='/api/segment':
                if not AI: raise ValueError('Installa requirements-ai.txt.')
                out=segment(json.loads(data))
            elif self.path=='/api/convert':out=convert(data,unquote(self.headers.get('X-Filename','image')))
            else:return self.respond(b'Not found',code=404)
            self.respond(out,'image/png')
        except Exception as e: self.respond(str(e).encode('utf-8'),code=400)
if __name__=='__main__':
    host='0.0.0.0' if '--lan' in sys.argv else '127.0.0.1'; port=8765
    httpd=ThreadingHTTPServer((host,port),Handler)
    print(f'Print Studio: http://127.0.0.1:{port} | AI: {AI}',flush=True)
    if host=='0.0.0.0': print('LAN attiva: usa solo una rete Wi-Fi fidata; apri http://IP-del-PC:8765 sul dispositivo.',flush=True)
    threading.Timer(.6,lambda:webbrowser.open(f'http://127.0.0.1:{port}')).start()
    try:httpd.serve_forever()
    except KeyboardInterrupt:pass
