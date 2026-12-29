import sys,re,json
src=open('nbpub.py',encoding='utf8').read().split('now=dt.datetime')[0]
sys.argv=[sys.argv[0]]+sys.argv[1:]
exec(src)
IDS={k:A[k]['post_id'] for k in A}
for k in ORDER:
    a=A[k]; pid=IDS[k]; assert pid>=305,pid
    body={'title':a['title'],'slug':a['slug'],'content':build(a),'excerpt':a['dek']}
    r=S.post(B+f'/wp/v2/posts/{pid}',json=body); j=r.json(); print(k,pid,r.status_code,j.get('status'),j.get('link'),j.get('date_gmt'))
    fm=j.get('featured_media')
    if fm: S.post(B+f'/wp/v2/media/{fm}',json={'alt_text':a['img_alt'],'caption':a['img_caption'],'title':a['img_alt']})
    r=S.post(B+'/rankmath/v1/updateMeta',json={'objectID':pid,'objectType':'post','meta':{'rank_math_focus_keyword':a['focus'],'rank_math_title':a['seo'],'rank_math_description':a['meta']}}); print(k,'rankmath',r.status_code)
