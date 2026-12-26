"""Render the standalone report using aggregate files only."""
import json, pathlib, sys
p=pathlib.Path('scale')
bundle={name:json.loads((p/(key+'.json')).read_text()) for name,key in
        [('bench','summary'),('dry','diagnostic'),('tele','telemetry'),('safety','safety/comparison'),('confirm','confirm-score')]}
if '--partial' not in sys.argv:
 assert bundle['bench']['observed']==350 and bundle['bench']['probes']==14
 assert bundle['tele']['snapshot']['results']==364
template=pathlib.Path(__file__).with_name('template.html').read_text()
assert template.count('__DATA__')==1
(p/'report.html').write_text(template.replace('__DATA__',json.dumps(bundle,separators=(',',':')).replace('<','\\u003c')))
