import os, json, urllib.request, datetime as dt
from pathlib import Path
from collections import Counter
from html import escape

USER = os.environ['GITHUB_USER']
TOKEN = os.environ['GITHUB_TOKEN']
OUT = Path('dist'); OUT.mkdir(exist_ok=True)

def api(url, payload=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode() if payload else None, headers={'Authorization': 'Bearer '+TOKEN, 'User-Agent':'profile-analytics','Accept':'application/vnd.github+json','Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=45) as r: return json.load(r)

def graphql(query, variables):
    result = api('https://api.github.com/graphql', {'query':query,'variables':variables})
    if result.get('errors'): raise RuntimeError(str(result['errors']))
    return result['data']

def txt(x,y,s,size=16,color='#C9D1D9',anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(str(s))}</text>'

def save(name,w,h,body):
    (OUT/name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="Arial,sans-serif"><rect width="{w}" height="{h}" rx="12" fill="#0D1117"/><rect x="1" y="1" width="{w-2}" height="{h-2}" rx="11" fill="none" stroke="#30363D"/>{body}</svg>',encoding='utf-8')

def main():
    today=dt.datetime.now(dt.timezone.utc).date()
    data=graphql('''query($login:String!){user(login:$login){followers{totalCount} contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}''',{'login':USER})['user']
    cal=data['contributionsCollection']['contributionCalendar']
    repos=[]; page=1
    while True:
        batch=api(f'https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}')
        repos.extend(batch)
        if len(batch)<100: break
        page+=1
    langs=Counter()
    for repo in repos:
        if not repo['fork'] and not repo['private']:
            langs.update(api(repo['languages_url']))
    body=txt(24,36,'GitHub statistics',22,'#818CF8')
    metrics=[('Public repositories',len(repos)),('Stars earned',sum(r['stargazers_count'] for r in repos)),('Followers',data['followers']['totalCount']),('Contributions (past year)',cal['totalContributions'])]
    for i,(label,value) in enumerate(metrics):
        y=72+i*35; body+=txt(24,y,label)+txt(456,y,value,20,'#22D3EE','end')
    body+=txt(24,218,'Updated '+str(today)+' UTC',12,'#8B949E'); save('github-stats.svg',480,236,body)
    body=txt(24,36,'Top languages',22,'#818CF8'); total=sum(langs.values()); colors=['#818CF8','#22D3EE','#34D399','#FBBF24','#F472B6','#94A3B8']
    entries=langs.most_common(5); other=total-sum(v for _,v in entries)
    if other: entries.append(('Other',other))
    for i,(name,n) in enumerate(entries):
        y=65+i*35; p=n/total; body+=txt(24,y,name,13)+txt(456,y,f'{p:.1%}',13,'#C9D1D9','end')+f'<rect x="24" y="{y+6}" width="432" height="5" rx="2" fill="#21262D"/><rect x="24" y="{y+6}" width="{432*p:.2f}" height="5" rx="2" fill="{colors[i]}"/>'
    if not entries: body+=txt(24,80,'No language data available')
    body+=txt(24,294,'Public non-fork repositories · code bytes',12,'#8B949E'); save('top-languages.svg',480,310,body)
    days={d['date']:d['contributionCount'] for w in cal['weeks'] for d in w['contributionDays']}; dates=[today-dt.timedelta(days=i) for i in range(29,-1,-1)]; vals=[days.get(str(d),0) for d in dates]; peak=max(1,max(vals)); step=max(1,(peak+3)//4); top=step*4
    body=txt(24,36,'Contribution activity · last 30 days',22,'#818CF8')
    for i in range(5):
        y=210-i*36; body+=f'<path d="M52 {y} H776" stroke="#30363D" stroke-dasharray="4 4"/>'+txt(44,y+4,i*step,11,'#8B949E','end')
    points=[(52+i*724/29,210-v*144/top) for i,v in enumerate(vals)]; line=' '.join(f'{x:.1f},{y:.1f}' for x,y in points)
    body+=f'<polygon points="52,210 {line} 776,210" fill="#22D3EE" opacity=".13"/><polyline points="{line}" fill="none" stroke="#22D3EE" stroke-width="2.5"/>'
    for i in [0,7,14,21,29]: body+=txt(points[i][0],232,dates[i].strftime('%b %d'),11,'#8B949E','middle')
    body+=txt(24,260,f'{sum(vals)} contributions · UTC dates',12,'#8B949E'); save('activity-graph.svg',800,278,body)

if __name__=='__main__': main()
