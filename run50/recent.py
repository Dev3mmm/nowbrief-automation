import requests,re
t=open('creds.txt').read()
a=(re.search(r'user:\s*(\S+)',t).group(1),re.search(r'app_password:\s*(.+)',t).group(1).strip())
r=requests.get('https://nowbrief.news/wp-json/wp/v2/posts?per_page=30&status=publish,future&_fields=id,date,title,link,categories',auth=a)
print(r.status_code)
for p in r.json(): print(p['id'],p['date'],p['link'],p['title']['rendered'])
