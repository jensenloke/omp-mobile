from pathlib import Path
p=Path('natural')
s=Path('selective/device.mjs').read_text().replace("'./engine.mjs'","'../selective/engine.mjs'").replace('const qs=read(phase+\'Inputs\')',"const qs=JSON.parse(fs.readFileSync('natural/inputs.json'))").replace("const stem=dir+k+'-'+phase","const stem='natural/'+k")
(p/'core.mjs').write_text(s)
s=Path('selective/older.mjs').read_text().replace('selective/testInputs','natural/inputs').replace('selective/older','natural/older')
(p/'older.mjs').write_text(s)
s=Path('selective/monitor.py').read_text().replace("Path('selective')","Path('natural')").replace("if (root/'done.flag').exists():break","if 'gate' not in sys.argv and (root/'done.flag').exists():break")
(p/'monitor.py').write_text(s)
