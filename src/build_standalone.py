"""Construit un fichier HTML unique (images, données et polices intégrées) à partir de index.html et assets/."""
import base64, json, re, sys, urllib.request, os
root=os.path.dirname(os.path.abspath(__file__))
out=sys.argv[1] if len(sys.argv)>1 else os.path.join(root,'..','fichier_unique','index.html')   # hors dépôt (.gitignore)
os.makedirs(os.path.dirname(os.path.abspath(out)),exist_ok=True)
s=open(os.path.join(root,'index.html'),encoding='utf-8').read()
b64=lambda b:base64.b64encode(b).decode()
rd=lambda f:open(os.path.join(root,'assets',f),'rb').read()
# polices : sous-ensembles latins intégrés
# fichier des polices : 2e argument, sinon fonts/fonts.css à côté du script
css=open(sys.argv[2]).read() if len(sys.argv)>2 else open(os.path.join(root,'fonts','fonts.css')).read()
faces=[]
for blk in re.findall(r'/\* latin \*/\s*(@font-face\s*\{[^}]*\})',css):
    url=re.search(r'url\((https://[^)]+)\)',blk).group(1)
    # copie locale dans fonts/ si elle existe (pas besoin de réseau), sinon téléchargement
    loc=os.path.join(root,'fonts','-'.join(url.split('/')[-3:-2]+url.split('/')[-1:]))
    data=open(loc,'rb').read() if os.path.exists(loc) else urllib.request.urlopen(url).read()
    faces.append(blk.replace(url,'data:font/woff2;base64,'+b64(data)))
s=re.sub(r'<link rel="preconnect"[^>]*>\n?','',s)
s=re.sub(r'<link href="https://fonts.googleapis.com[^>]*>','<style>'+'\n'.join(faces)+'</style>',s)
sj=json.loads(rd('sprites.json'));tj=json.loads(rd('trucks.json'))
imgs=['bg.webp','trucks.webp']+sj['_sheets']
emb='const EMB={sj:'+json.dumps(sj,separators=(',',':'))+',tj:'+json.dumps(tj)+',im:['+','.join('"data:image/webp;base64,'+b64(rd(f))+'"' for f in imgs)+']};'
a=s.index('async function load(){');b=s.index("\n}",s.index("$('go').disabled=false;",a))+2
ready=s[s.index("$('go').disabled=false;",a):b-2]
s=s[:a]+emb+"""
async function load(){
  const ims=await Promise.all(EMB.im.map(u=>new Promise((ok,ko)=>{const im=new Image();im.onload=()=>ok(im);im.onerror=ko;im.src=u})));
  const bm=await Promise.all(ims.map(im=>window.createImageBitmap?createImageBitmap(im).catch(()=>im):im));
  SP=EMB.sj;TR=EMB.tj;[IMG.bg,IMG.tr,...IMG.sheets]=bm;IMG.sp=1;
  """+ready+"""
}"""+s[b:]

# écran visible quand le fichier est ouvert dans une visionneuse qui n'exécute pas le JavaScript
# (aperçu WhatsApp, aperçu iPhone…) : le script qui suit le retire dès que le jeu peut tourner.
NOJS="""<div id="nojs" style="position:fixed;inset:0;z-index:99;background:#0a0f1c;color:#fff;font:18px/1.45 Barlow,Arial,sans-serif;display:flex;align-items:center;justify-content:center;padding:20px;text-align:center;overflow:auto">
<div style="max-width:560px">
<div style="font:44px/1 'Bebas Neue',Impact,sans-serif;color:#ffd23f;margin-bottom:14px">Simulateur gendarmes mobiles</div>
<p style="margin:0 0 18px;font-size:21px;font-weight:700">Ce simulateur ne peut pas démarrer dans cet aperçu.<br>Ouvrez ce fichier dans Chrome ou Safari.</p>
<div style="text-align:left;background:#ffffff12;border-radius:12px;padding:14px 18px;margin-bottom:12px">
<b style="color:#ffd23f">Android</b> : touchez <b>⋮</b> en haut à droite (ou <b>Partager</b>), puis <b>Ouvrir avec</b> → <b>Chrome</b>.</div>
<div style="text-align:left;background:#ffffff12;border-radius:12px;padding:14px 18px">
<b style="color:#ffd23f">iPhone / iPad</b> : touchez <b>Partager</b> (carré avec une flèche), puis choisissez <b>Safari</b> ou <b>Chrome</b> s'ils sont proposés.</div>
<p style="margin:16px 0 0;font-size:15px;color:#ffffffa0">Jouez en mode paysage, en plein écran.</p>
</div></div>
<script>document.getElementById('nojs').remove()</script>
"""
s=s.replace('<body>','<body>\n'+NOJS,1)
s=s.replace("const CROWD='assets/crowd.mp3'","const CROWD='data:audio/mpeg;base64,"+b64(rd('crowd.mp3'))+"'")
for f in ('intro1.webp','intro2.webp','intro_street.webp','intro_truck.webp','intro_wheel.webp'):s=s.replace('src="assets/'+f+'"','src="data:image/webp;base64,'+b64(rd(f))+'"')
open(out,'w',encoding='utf-8').write(s)
print(out,len(s)//1024,'Ko,',len(faces),'polices')
