import json,statistics as st
d=json.load(open('classifier/phone.json'))
ks=['regex','hybrid','strict','tfidf50','tfidf90','tfidf','mini50','mini90','mini']
def stats(rows,k):
 return [sum(x['label']==x[k]==l for x in rows)for l in ['battery','storage']]+[sum(x['label']=='pass' and x[k]!='pass' for x in rows),sum(x['label']!='pass' and x[k] not in ('pass',x['label']) for x in rows)]
if __name__=='__main__':
 for k in ks:print(k,stats(d['rows'],k),stats(d['old'],k))
 for k,v in d['times'].items():print(k,len(v),st.median(v),sorted(v)[int(len(v)*.95)])
