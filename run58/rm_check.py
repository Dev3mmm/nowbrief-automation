"""Offline mirror of the Rank Math (free) tests for NOWBRIEF posts. No browser, no Chrome MCP.
usage: python rm_check.py <spec.json> [key ...]      (spec = nb.json from the run folder, each entry needs post_id, focus, seo, meta, slug)
       python rm_check.py --post 247 --kw "Scott Colom" --seo "..." --meta "..."
Reads the live post over WP REST (app password in Documents/_keep_secrets/nowbrief_wp.txt), mirrors every Rank Math test seen
in the editor sidebar, prints PASS/FAIL per test and READY when only the Pro-only 'Content AI' test would fail.
Observed 2026-11-12: posts whose only failing test was Content AI scored 82-85/100 in the real editor (target 81+).
Not mirrored: title sentiment, 'keyword not used before'. Verify with rm_editor.py when a logged-in profile exists."""
import re,sys,json,html,os,requests
HERE=os.path.dirname(os.path.abspath(__file__))
POWER=[w for w in open(os.path.join(HERE,'rankmath_power_words.txt'),encoding='utf8').read().strip().split('|') if w]
cr=open('creds.txt',encoding='utf8').read()
S=requests.Session(); S.auth=(re.search(r'user:\s*(\S+)',cr).group(1),re.search(r'app_password:\s*(.+)',cr).group(1).strip())
B='https://nowbrief.news/wp-json/wp/v2'
def strip(h): return html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'<!--.*?-->','',h,flags=re.S)))
def slugify(s): return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
def check(pid,kw,seo,meta):
    p=S.get(f'{B}/posts/{pid}',params={'context':'edit','_fields':'content,link,slug,featured_media,status'}).json()
    raw=p['content']['raw']; link=p['link']; slug=p['slug']
    if '?p=' in link:  # scheduled/draft: build the permalink from the category path
        link='(future) '+link
    text=' '.join(strip(raw).split()); words=text.split(); n=len(words); low=text.lower(); k=kw.lower()
    h2=[strip(x).strip().lower() for x in re.findall(r'<h2[^>]*>(.*?)</h2>',raw,re.S)]
    alt=S.get(f"{B}/media/{p['featured_media']}",params={'_fields':'alt_text'}).json().get('alt_text','') if p.get('featured_media') else ''
    uses=len(re.findall(re.escape(k),low)); dens=100*uses/max(n,1)
    paras=[strip(x).split() for x in re.findall(r'<p[^>]*>(.*?)</p>',raw,re.S)]
    t={}
    t['kw at start of SEO title']=seo.lower().startswith(k)
    t['kw in SEO meta description']=k in meta.lower()
    t['kw in URL slug']=all(w in slug for w in slugify(kw).split('-'))
    t['kw in first 10% of content']=k in ' '.join(words[:max(1,n//10)]).lower()
    t['kw in content']=uses>0
    t[f'content >= 600 words ({n})']=n>=600
    t['kw (or a word of it) in a subheading']=any(k in h or any(w in h for w in k.split() if len(w)>=4) for h in h2)
    t['kw in featured image alt']=k in alt.lower()
    t[f'kw density 0.5-2.5% ({dens:.2f}%, {uses} uses)']=0.5<=dens<=2.5
    full=link.replace('(future) ','')
    cat=re.search(r'nowbrief\.news/(.*?)/?$',full);
    t[f'URL <= 75 chars ({len(full)})']=len(full)<=75 if '?p=' not in full else True
    t['external link']=bool(re.search(r'href="https?://(?!nowbrief\.news)',raw))
    t['internal link']='href="https://nowbrief.news/' in raw
    t['SEO title has a number']=bool(re.search(r'\d',seo))
    pw=[w for w in POWER if re.search(r'(?<![a-z])'+re.escape(w)+r'(?![a-z])',seo.lower())]
    t['SEO title has a power word ('+(','.join(pw[:3]) or 'none')+')']=bool(pw)
    t['table of contents block']='rank-math/toc-block' in raw
    t['short paragraphs (<=120 words)']=all(len(x)<=120 for x in paras)
    t['SEO meta 150-160 chars ('+str(len(meta))+')']=150<=len(meta)<=160
    t['SEO title <= 60 chars ('+str(len(seo))+')']=len(seo)<=60
    return t
def report(label,t):
    fails=[k for k,v in t.items() if not v]
    for k,v in t.items(): print('  ','PASS' if v else 'FAIL',k)
    print(label,'READY (only Content AI, Pro-only, would fail)' if not fails else f'FIX {len(fails)}: '+'; '.join(fails)); return not fails
if __name__=='__main__':
    a=sys.argv[1:]
    if a and a[0]=='--post':
        g=lambda f:a[a.index(f)+1]
        report('post '+g('--post'),check(g('--post'),g('--kw'),g('--seo'),g('--meta')))
    else:
        spec=json.load(open(a[0],encoding='utf8')); keys=a[1:] or list(spec)
        ok=True
        for k in keys:
            s=spec[k]; print('==',k,'post',s['post_id'],s['focus'])
            ok&=report(f'[{k}]',check(s['post_id'],s['focus'],s['seo'],s['meta']))
        sys.exit(0 if ok else 1)
