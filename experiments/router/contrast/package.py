from pathlib import Path
import json,zipfile
p=Path('contrast')
with zipfile.ZipFile(p/'find-n5-router.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in ['vocab.txt','package.json','package-lock.json','contrast/tuned.onnx','contrast/net.bin','contrast/encoder.mjs','contrast/model.mjs','contrast/try.mjs']:z.write(f)
 meta=json.loads((p/'net.json').read_text());meta['threshold']=.994
 z.writestr('contrast/net.json',json.dumps(meta))
 z.writestr('README.md',"""# Find N5 dry-run router

This experimental Node.js demo only predicts a proposed reading. It has no tool adapter and must not be used for authorisation. No phone data or training questions are bundled.

On a supported Node 20 platform run npm ci --ignore-scripts and then node contrast/try.mjs "Please check my battery level" "Don't read my battery level" from the extracted directory. The CLI prints raw predictions, including the proposed tool or pass. Run locally after dependency installation. The read cutoff is 0.994, the primary device benchmark setting.

Base model sentence-transformers/all-MiniLM-L6-v2, checkpoint fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9. The six transformer blocks and seven-task classifier were updated on a DGX Spark. The ONNX model is quantised for ARM64. Intended for private testing only. The trained model can propose incorrect reads, including other devices and compound requests.
""")
