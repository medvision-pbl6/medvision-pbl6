import {execFileSync} from 'node:child_process';
import {writeFile} from 'node:fs/promises';
const run=(args)=>execFileSync('docker',args,{encoding:'utf8',windowsHide:true,stdio:['ignore','pipe','inherit'],maxBuffer:10*1024*1024});
const code="import hashlib,json\nfrom pathlib import Path\nimport psycopg\nfrom sqlalchemy.engine import make_url\nfrom app.core.config import settings\nurl=make_url(settings.DATABASE_URL).set(drivername=\"postgresql\").render_as_string(hide_password=False)\nwith psycopg.connect(url) as db:\n    snapshot={}\n    for table in (\"users\",\"patients\",\"studies\",\"ai_results\",\"doctor_review_items\",\"reports\",\"report_versions\"):\n        snapshot[table]=db.execute(\"SELECT count(*) FROM \"+table).fetchone()[0]\n    snapshot[\"reports_digest\"]=hashlib.sha256(str(db.execute(\"SELECT id,content,signed_at,released_at FROM report_versions ORDER BY id\").fetchall()).encode()).hexdigest()\n    files=db.execute(\"SELECT storage_key,checksum FROM imaging_instances UNION ALL SELECT storage_key,checksum FROM clinical_documents ORDER BY storage_key\").fetchall()\n    for key,checksum in files:\n        assert hashlib.sha256((Path(settings.STORAGE_ROOT)/key).read_bytes()).hexdigest()==checksum\n    snapshot[\"verified_original_files\"]=len(files)\n    snapshot[\"postgres_version\"]=db.execute(\"SELECT version()\").fetchone()[0]\n    snapshot[\"pgvector\"]=db.execute(\"SELECT extversion FROM pg_extension WHERE extname='vector'\").fetchone()[0]\n    print(json.dumps(snapshot))\n";
const before=JSON.parse(run(['compose','exec','-T','backend','python','-c',code]));
console.log('PERSISTENCE_BASELINE',JSON.stringify(before));
console.log(run(['compose','down']));
console.log(run(['compose','--profile','tools','up','-d']));
const deadline=Date.now()+60000;
while(true){try{const r=await fetch('http://localhost:8000/api/v1/ready');if(r.ok)break}catch{}if(Date.now()>deadline)throw Error('Backend readiness timed out');await new Promise(r=>setTimeout(r,1000))}
const after=JSON.parse(run(['compose','exec','-T','backend','python','-c',code]));
if(JSON.stringify(before)!==JSON.stringify(after))throw Error('Persistence snapshot mismatch');
console.log('POSTGRES_AND_ORIGINAL_FILES_PERSISTENCE PASS');
console.log(run(['compose','exec','-T','redis','redis-cli','ping']).trim());
await writeFile('docs/verification/mvp-persistence.json',JSON.stringify({before,after,status:'PASS'},null,2)+'\n');
