/* Verifies this frozen metadata evidence package; no target execution. */
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const h=b=>crypto.createHash('sha256').update(b).digest('hex');
const file=path.join(__dirname,'final-audit.json'),a=JSON.parse(fs.readFileSync(file,'utf8'));
for(const x of a.files){const p=path.resolve(__dirname,x.file);if(!p.startsWith(__dirname+path.sep))throw Error('path escape');const b=fs.readFileSync(p);if(b.length!==x.bytes||h(b)!==x.sha256)throw Error('sealed evidence drift '+x.file);}
console.log(JSON.stringify({passed:true,conditional:true,sealed_files:a.files.length,source_inputs_recorded:a.source_inputs.length,final_audit_sha256:h(fs.readFileSync(file)),target_executed:false,network:false}));
