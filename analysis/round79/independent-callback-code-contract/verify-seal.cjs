/* Host-only file/hash verification; never executes a target. */
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const root=path.resolve(__dirname,'../../../..');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const s=JSON.parse(fs.readFileSync(path.join(__dirname,'seal.json'),'utf8'));
let checked=0;
for(const x of s.files){const p=path.resolve(__dirname,x.path);if(!p.startsWith(__dirname+path.sep))throw Error('seal path escape');const b=fs.readFileSync(p);if(b.length!==x.bytes||hash(b)!==x.sha256)throw Error('sealed file drift: '+x.path);checked++;}
for(const x of Object.values(s.inputs)){const p=path.resolve(root,x.path);if(!p.startsWith(root+path.sep))throw Error('input path escape');const b=fs.readFileSync(p);if(b.length!==x.bytes||hash(b)!==x.sha256)throw Error('input drift: '+x.path);}
console.log(JSON.stringify({passed:true,sealed_files:checked,pinned_inputs:Object.keys(s.inputs).length,seal_sha256:hash(fs.readFileSync(path.join(__dirname,'seal.json'))),target_executed:false,emulation:false,network:false}));
