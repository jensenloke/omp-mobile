from data import *
for s in ['train','cal']:
 used.update(key(x['q']) for x in json.load(open('classifier/'+s+'.json')))
rows=split(open('classifier/test.txt').read())
print(len(rows),[sum(x['label']==k for x in rows) for k in ['battery','storage','pass']])
json.dump(rows,open('classifier/test.json','w'))
