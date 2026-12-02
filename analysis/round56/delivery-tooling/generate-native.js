function generateQueueNative(candidate,oldVerifier,oldBridgeSource,oldBridgeVerifier){
 const ids={0x13156:"tsl9_runtime_unported_13156",0x13960:"tsl9_ble_queue_copy_13960",0x13cac:"tsl9_ble_queue_route_13cac",0x13cc8:"tsl9_runtime_unported_13cc8",0x8cfa:"tsl9_internal_ble_frame_8cfa"};
 const pub=new Set([0x13156,0x13cc8]);
 const ps=x=>Array.isArray(x)?"@("+x.map(ps).join(",")+")":x&&typeof x==="object"?"@{"+Object.entries(x).map(([k,v])=>k+"="+ps(v)).join(";")+"}":typeof x==="boolean"?(x?"$true":"$false"):typeof x==="string"?"'"+x.replaceAll("'","''")+"'":String(x);
 const specs=[];let source='#include "target_ble_queue_callbacks.h"\n#if !defined(__riscv) || __riscv_xlen != 32\n#error "RV32 only; never execute on the host."\n#endif\n#define TSL9_NATIVE __attribute__((naked,noinline,used))\n/* V4.1.00 raw register entries; ROM semantics and physical ABI remain unproved.\n * No initialized data, allocation layout or replacement target callees are embedded. */\n#ifdef __cplusplus\nextern "C" {\n#endif\nextern unsigned char __tsl9_config_records[];\nextern void tsl9_internal_ble_frame_8cfa(void);\n#ifdef __cplusplus\n}\n#endif\n';
 for(const f of candidate.functions)if(!pub.has(f.start))source+='static TSL9_NATIVE void '+ids[f.start]+'(void) __asm__("'+ids[f.start]+'");\n';
 let red=source;
 for(const f of candidate.functions){
  const name=ids[f.start];if(!name)throw Error("unknown selected body");
  const sp={name,start:f.start,bytes:f.bytes,calls:[],pairs:[]};
  const pairs=new Map(),labels=new Set();
  for(let i=0;i<f.ops.length;i++){
   const op=f.ops[i],m=op.opcode.match(/^auipc (\w+), (0x[0-9a-f]+)$/);
   if(m){const lo=f.ops[i+1];if(!lo||lo.size!==4)throw Error("non-adjacent pair");const low=lo.opcode.match(/(?:, |,)(-?\d+)(?:\(|$)/);if(!low)throw Error("low immediate missing");
    const target=(op.addr+parseInt(m[2],16)*4096+Number(low[1]))>>>0;if(target!==0x2000c790)throw Error("new data outside C790");
    const store=lo.opcode.startsWith("sb ");const p={offset:op.addr-f.start,lo_offset:lo.addr-f.start,original_target:target,symbol:"__tsl9_config_records",addend:0,lo_type:store?25:24,defined:false,role:"data-address",low_opcode:lo.opcode.split(" ")[0]};sp.pairs.push(p);pairs.set(op.addr,{kind:"hi",reg:m[1],p});pairs.set(lo.addr,{kind:"lo",p,anchor:op.addr});
   }
   if(op.jump!==undefined){
    if(op.jump>=f.start&&op.jump<f.end)labels.add(op.jump);
    else{const target=ids[op.jump];if(!target||!/^jal ra,|^j /.test(op.opcode))throw Error("unexpected external edge");sp.calls.push({offset:op.addr-f.start,width:op.size,target:op.jump,name:target,rd:op.opcode.startsWith("jal ra,")?1:0,defined:op.jump!==0x8cfa});}
   }
  }
  specs.push(sp);
  const decl=(pub.has(f.start)?"":"static ")+'TSL9_NATIVE __attribute__((section(".text.'+name+'"))) void '+name+'(void)';
  source+='\n/* Original0x'+f.start.toString(16)+'..0x'+f.end.toString(16)+': '+f.instructions+' instructions/'+f.bytes+' bytes. */\n'+decl+'\n{\n    __asm__ volatile (\n';
  red+='\n'+decl+'\n{\n    __asm__ volatile ("ret");\n}\n';
  const asm=[];
  asm.push(".option push",".option norelax");
  for(const op of f.ops){
   if(labels.has(op.addr))asm.push(".Lqb56_"+f.start.toString(16)+"_"+op.addr.toString(16)+":");
   asm.push(op.size===2?".option rvc":".option norvc");
   const pair=pairs.get(op.addr);let code=op.opcode;
   if(pair?.kind==="hi"){asm.push(".Lqb56pc_"+op.addr.toString(16)+":");code="auipc "+pair.reg+", %pcrel_hi(__tsl9_config_records)";}
   else if(pair?.kind==="lo")code=code.replace(/-?\d+(?=\(|$)/,"%pcrel_lo(.Lqb56pc_"+pair.anchor.toString(16)+")");
   else if(op.jump!==undefined){if(op.jump>=f.start&&op.jump<f.end)code=code.replace(/0x[0-9a-f]+$/,".Lqb56_"+f.start.toString(16)+"_"+op.jump.toString(16));else code=(op.opcode.startsWith("jal ra,")?"jal ra, ":"jal zero, ")+ids[op.jump];}
   asm.push(code+" # original "+op.addr.toString(16));
  }
  asm.push(".option pop");
  source+=asm.map(x=>"        "+JSON.stringify(x+"\n")).join("\n")+"\n    );\n}\n";
 }
 let verifier=oldVerifier.replaceAll("target_ble_service_events","target_ble_queue_callbacks").replaceAll("target-ble-service-events","target-ble-queue-callbacks").replaceAll("serviceEvent","queueCallback").replaceAll("service_event","queue_callback");
 const allow=/@\('__tsl9_ble_connections_36'[^)]*\)/g;if((verifier.match(allow)||[]).length!==2)throw Error("allowlist template mismatch");
 verifier=verifier.replace(allow,"@('__tsl9_config_records','tsl9_internal_ble_frame_8cfa')");
 verifier=verifier.replace("@('tsl9_runtime_unported_112be','tsl9_runtime_unported_196b0')","@('tsl9_runtime_unported_13156','tsl9_runtime_unported_13cc8')");
 verifier=verifier.replace("$nativePassed=$nativeUndefined.Count -eq 9","$nativePassed=$nativeUndefined.Count -eq 2");
 verifier=verifier.replace(/^\$queueCallbackSpecs=.*$/m,"$queueCallbackSpecs="+ps(specs));
 verifier=verifier.replace("$nativeRelocations -ne 56","$nativeRelocations -ne 8").replace("symbolic_jumps=12;pc_relative_pairs=22","symbolic_jumps=4;pc_relative_pairs=2");
 const header='#ifndef TSL9_TARGET_BLE_QUEUE_CALLBACKS_H\n#define TSL9_TARGET_BLE_QUEUE_CALLBACKS_H\n#ifdef __cplusplus\nextern "C" {\n#endif\n/* Original RV32 register entries; no portable host or proven physical ABI. */\nvoid tsl9_runtime_unported_13156(void);\nvoid tsl9_runtime_unported_13cc8(void);\n#ifdef __cplusplus\n}\n#endif\n#endif\n';
 const alias='\n/* Shared original0x8CFA body; strong hidden alias, no duplicate implementation. */\n#ifdef __cplusplus\nextern "C" {\n#endif\nextern void tsl9_internal_ble_frame_8cfa(void) __attribute__((alias("tsl9_ble_frame_8cfa"),visibility("hidden")));\n#ifdef __cplusplus\n}\n#endif\n';
 const bridgeSource=oldBridgeSource.trimEnd()+"\n"+alias;
 let bv=oldBridgeVerifier;
 bv=bv.replace("type=($nativeBytes[$offset+12]-band15)}","type=($nativeBytes[$offset+12]-band15);binding=($nativeBytes[$offset+12]-shr4);visibility=($nativeBytes[$offset+13]-band3)}");
 bv=bv.replace("if($nativeGlobals.Count -ne 1){throw 'Unexpected public ABI symbols'}","if($nativeGlobals.Count -notin @(1,2) -or @($nativeGlobals|Where-Object {$_ -notin @('tsl9_runtime_unported_82c8','tsl9_internal_ble_frame_8cfa')}).Count){throw 'Unexpected public ABI symbols'}");
 const aliasCheck="$nativeAlias=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq 'tsl9_internal_ble_frame_8cfa'})\n$nativeAliasBody=@($nativeSymbolLookup.Values|Where-Object {$_.name -eq 'tsl9_ble_frame_8cfa'})\n$nativeAliasOk=$false\nif($nativeAlias.Count -eq 1 -and $nativeAliasBody.Count -eq 1){\n $a=$nativeAlias[0];$b=$nativeAliasBody[0]\n $nativeAliasOk=$a.index -ne 0 -and $a.index -eq $b.index -and $a.value -eq $b.value -and $a.size -eq 280 -and $a.size -eq $b.size -and $a.type -eq 2 -and $b.type -eq 2 -and $a.binding -eq 1 -and $a.visibility -eq 2 -and $b.binding -eq 0\n}\n$nativeInternalAliases=@([pscustomobject]@{alias='tsl9_internal_ble_frame_8cfa';body='tsl9_ble_frame_8cfa';original_va=0x8cfa;bytes=280;strong_hidden_same_body=$nativeAliasOk})\n$nativePassed=$nativePassed -and $nativeAliasOk -and $nativeGlobals.Count -eq 2\n";
 bv=bv.replace("$nativePassed=$nativePassed -and $bridgeFrameAllPassed","$nativePassed=$nativePassed -and $bridgeFrameAllPassed\n"+aliasCheck);
 bv=bv.replace("bridge_frame_bodies=$bridgeFrameBodies;","bridge_frame_bodies=$bridgeFrameBodies;internal_aliases=$nativeInternalAliases;");
 return {source,header,verifier,specs,red,bridgeSource,bridgeVerifier:bv};
}
