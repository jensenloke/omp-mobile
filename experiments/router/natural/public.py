from screen import *
import random
def pick():
 seen=set();people=set();out=[]
 for src,rows in [('android',[x for f in sorted(p.glob('*[12].json')) if f.stem[:-1] in 'battery storage charging space charge charger plugged disk'.split() for x in json.loads(f.read_text())]),('wild',json.loads((p/'wild.json').read_text()))]:
  random.Random(20261225).shuffle(rows)
  for x in rows:
   q=x['q'];who=x.get('author',x['id'])
   if not who or who in people or not q.isascii() or len(q)>120 or '\n' in q or key(q) in seen or any(w in q for w in ['http','@','<','>']):continue
   if src=='wild' and '?' not in q:continue
   dup,s,_=check(q)
   if s>=.85 or dup:continue
   out.append(dict(**x,src=src,near=s));people.add(who);seen.add(key(q))
 return out
if __name__=='__main__':
 a=pick()
 for s in ['android','wild']:
  z=[x for x in a if x['src']==s];print(s,len(z))
  for x in z:
   q=x['q'].lower()
   if (any(t in q for t in ['my ','battery status','battery level','battery health','available space','space left','free space','is charging','battery temperature','percentage','how much','currently','this phone','space available','is phone','how full']) and not q.startswith(('why','how to','how can','what happens','how do','can i','is it possible'))):print(x['id'],q[:78])
