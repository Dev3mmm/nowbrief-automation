import json,re,io,html,uuid,random,sys,datetime as dt,requests
t=open('creds.txt',encoding='utf8').read()
S=requests.Session(); S.auth=(re.search(r'user:\s*(\S+)',t).group(1),re.search(r'app_password:\s*(.+)',t).group(1).strip())
B='https://nowbrief.news/wp-json'
A=json.load(open('nb.json',encoding='utf8'))
ORDER=sys.argv[1].split(',') if len(sys.argv)>1 else ['1','2','3','4']
DRY='--dry' in sys.argv
def esc(s): return html.escape(s,quote=False)
def inline(s):
    out='';pos=0
    for m in re.finditer(r'\[([^\]]+)\]\(([^)]+)\)',s):
        out+=esc(s[pos:m.start()])+f'<a href="{m.group(2)}">{esc(m.group(1))}</a>'; pos=m.end()
    return out+esc(s[pos:])
def anchor(x): return re.sub(r'[^a-z0-9]+','-',x.lower().replace("'",'')).strip('-')
_IMG={}
def img_block(spec):
    path,alt,cap=[x.strip() for x in spec[5:].split('|',2)]
    if path not in _IMG:
        with open(path,'rb') as f:
            r=S.post(B+'/wp/v2/media',data=f.read(),headers={'Content-Disposition':'attachment; filename="'+re.sub(r'[^a-z0-9.]+','-',path.lower().split('/')[-1].split(chr(92))[-1])+'"','Content-Type':'image/webp'})
        m=r.json(); S.post(B+f'/wp/v2/media/{m["id"]}',json={'alt_text':alt,'caption':cap,'title':alt}); _IMG[path]=(m['id'],m['source_url'])
    i,u=_IMG[path]
    return (f'<!-- wp:image {{"id":{i},"sizeSlug":"large"}} -->\n<figure class="wp-block-image size-large"><img src="{u}" alt="{esc(alt)}" class="wp-image-{i}"/><figcaption class="wp-element-caption">{esc(cap)}</figcaption></figure>\n<!-- /wp:image -->')
def build(a):
    blocks=[b.strip() for b in io.open(a['src'],encoding='utf8').read().strip().split('\n\n') if b.strip()]
    kps=[b[2:].strip() for b in blocks if b.startswith('- ')]; body=[b for b in blocks if not b.startswith('- ')]  # '!img path | alt | caption' lines = inline images
    assert len(kps)==3,len(kps)
    h2s=[('Key points','key-points')]+[(b[3:],anchor(b[3:])) for b in body if b.startswith('## ')]
    kp=('<!-- wp:group {"className":"nb-key-points","layout":{"type":"default"}} -->\n<div class="wp-block-group nb-key-points"><!-- wp:heading {"className":"nb-key-points-title"} -->\n<h2 class="wp-block-heading nb-key-points-title" id="key-points">Key points</h2>\n<!-- /wp:heading -->\n<!-- wp:list -->\n<ul class="wp-block-list">'
        +''.join(f'<!-- wp:list-item -->\n<li>{inline(k)}</li>\n<!-- /wp:list-item -->' for k in kps)+'</ul>\n<!-- /wp:list --></div>\n<!-- /wp:group -->')
    heads=[{"key":str(uuid.uuid4()),"content":x,"level":2,"link":'#'+l,"disable":False,"isUpdated":False,"isGeneratedLink":True} for x,l in h2s]
    lis=''.join(f'<li class=""><a href="#{l}">{esc(x)}</a></li>' for x,l in h2s)
    toc=('<!-- wp:rank-math/toc-block '+json.dumps({"headings":heads,"listStyle":"ul"},separators=(',',':'))+' -->\n'
         f'<div class="wp-block-rank-math-toc-block" id="rank-math-toc"><nav><ul>{lis}</ul></nav></div>\n<!-- /wp:rank-math/toc-block -->')
    parts=[kp,toc] if a.get('toc',True) else [kp]
    for b in body:
        if b.startswith('## Sources'):
            ls=[x[2:].strip() for x in b.split('\n')[1:] if x.startswith('- ')]
            items=''.join(f'<!-- wp:list-item -->\n<li>{inline(l)}</li>\n<!-- /wp:list-item -->' for l in ls)
            parts.append('<!-- wp:heading -->\n<h2 class="wp-block-heading nb-sources-title" id="sources">Sources</h2>\n<!-- /wp:heading -->')
            parts.append('<!-- wp:list {"className":"nb-sources"} -->\n<ul class="wp-block-list nb-sources">'+items+'</ul>\n<!-- /wp:list -->')
        elif b.startswith('## '): parts.append(f'<!-- wp:heading -->\n<h2 class="wp-block-heading" id="{anchor(b[3:])}">{esc(b[3:])}</h2>\n<!-- /wp:heading -->')
        elif b.startswith('!img '): parts.append(img_block(b))
        else: parts.append(f'<!-- wp:paragraph -->\n<p>{inline(b)}</p>\n<!-- /wp:paragraph -->')
    return '\n\n'.join(parts)
now=dt.datetime.now(dt.timezone.utc)
when=now+dt.timedelta(minutes=4); prev=None
for k in ORDER:
    a=A[k]; content=build(a)
    assert '—' not in content
    if DRY: print(k,len(content)); continue
    with open(a['img'],'rb') as f:
        r=S.post(B+'/wp/v2/media',data=f.read(),headers={'Content-Disposition':f'attachment; filename="{a["slug"]}.webp"','Content-Type':'image/webp'})
    m=r.json(); print(k,'media',r.status_code,m.get('id'))
    S.post(B+f'/wp/v2/media/{m["id"]}',json={'alt_text':a['img_alt'],'caption':a['img_caption'],'title':a['img_alt']})
    body={'title':a['title'],'slug':a['slug'],'content':content,'excerpt':a['dek'],'categories':[a['cat']],'featured_media':m['id']}
    if prev is None: body['status']='publish'
    else:
        when=when+dt.timedelta(minutes=random.randint(40,180)); body['status']='future'; body['date_gmt']=when.strftime('%Y-%m-%dT%H:%M:%S')
    prev=1
    r=S.post(B+'/wp/v2/posts',json=body); p=r.json(); A[k]['post_id']=p.get('id'); json.dump(A,open('nb.json','w',encoding='utf8'),indent=1,ensure_ascii=False); print(k,'post',r.status_code,p.get('id'),p.get('status'),p.get('date_gmt'),p.get('link'))
    r=S.post(B+'/rankmath/v1/updateMeta',json={'objectID':p['id'],'objectType':'post','meta':{'rank_math_focus_keyword':a['focus'],'rank_math_title':a['seo'],'rank_math_description':a['meta']}}); print(k,'rankmath',r.status_code)
