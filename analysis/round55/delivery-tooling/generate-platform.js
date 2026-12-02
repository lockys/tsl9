function generatePlatform(old,u){
let v=old;const edits=[];
function changeLine(predicate,transform){const hits=v.split("\n").filter(predicate);if(hits.length!==1)throw Error("linehits "+hits.length);const a=hits[0],b=transform(a);if(a===b)throw Error("nochange");v=v.replace(a,b);edits.push([a,b]);}
changeLine(l=>l.startsWith("$nativeFiles="),l=>l.replace("'src/target_mode_setup.h'","'src/target_mode_setup.h','src/target_ble_service_events.c','src/target_ble_service_events.h'"));
changeLine(l=>l.startsWith("foreach($nativeUnit in "),l=>l.replace("'target_mode_setup'","'target_mode_setup','target_ble_service_events'"));
const wl=old.split("\n").find(l=>l.includes("$nativeRelocation.symbol -notin @("));const a0=wl.indexOf("@(",wl.indexOf("-notin ")),a1=wl.indexOf(")",a0)+1,oldArr=wl.slice(a0,a1);const names=[...oldArr.matchAll(/'([^']+)'/g)].map(x=>x[1]);if(names.length!==119)throw Error("oldUndcount");const n=[...new Set(names.filter(x=>!["tsl9_runtime_unported_112be","tsl9_runtime_unported_196b0"].includes(x)).concat(["tsl9_runtime_unported_13156","tsl9_runtime_unported_13cc8","tsl9_runtime_unported_15378"]))].sort();if(n.length!==120)throw Error("newUndcount");const newArr="@("+n.map(x=>"'"+x+"'").join(",")+")";
for(const l of v.split("\n").filter(l=>l.includes(oldArr))){const b=l.replace(oldArr,newArr).replace("$nativeUndefined.Count -ne 119","$nativeUndefined.Count -ne 120");v=v.replace(l,b);edits.push([l,b]);}
changeLine(l=>l.startsWith("if($nativeGlobals.Count"),l=>l.replace("-ne 51","-ne 53"));
changeLine(l=>l.startsWith("if($nativeHidden.Count"),l=>l.replace("-ne 25","-ne 26").replace("twenty-five","twenty-six"));
changeLine(l=>l.startsWith("foreach($aliasSpec in "),l=>l.slice(0,-3)+",@{name='tsl9_internal_rtc_select_1950c';target='tsl9_rtc_startup_1950c';bytes=6})){");
changeLine(l=>l.startsWith("foreach($nativeApi in "),l=>l.replace("@('tsl9_runtime_unported_105c8'","@('tsl9_runtime_unported_112be','tsl9_runtime_unported_196b0','tsl9_runtime_unported_105c8'"));
changeLine(l=>l.startsWith("if($nativeRelocations -ne "),l=>l.replace("-ne 822","-ne 878"));
changeLine(l=>l.startsWith("[pscustomobject]@{suite="),l=>l.replace("passed=$nativePassed;","passed=$nativePassed;service_event_bodies=$serviceEventBodies;service_event_symbolic_jumps=12;service_event_pc_relative_pairs=22;"));
changeLine(l=>l.startsWith("$servicesSpecs="),l=>l.replaceAll("symbol=\'tsl9_runtime_unported_112be\';addend=0;lo_type=24;defined=$false","symbol=\'tsl9_runtime_unported_112be\';addend=0;lo_type=24;defined=$true").replaceAll("symbol=\'tsl9_runtime_unported_196b0\';addend=0;lo_type=24;defined=$false","symbol=\'tsl9_runtime_unported_196b0\';addend=0;lo_type=24;defined=$true"));
const body=u.slice(u.indexOf("$serviceEventSpecs="),u.indexOf("if(@($nativeSections|Where-Object")).replaceAll("name=\'tsl9_internal_scheduler_register_9102\';rd=1;defined=$false","name=\'tsl9_internal_scheduler_register_9102\';rd=1;defined=$true").replaceAll("name=\'tsl9_internal_rtc_select_1950c\';rd=1;defined=$false","name=\'tsl9_internal_rtc_select_1950c\';rd=1;defined=$true");
const marker="foreach($nativePath in $nativeBefore.Keys){if((Get-FileHash -LiteralPath $nativePath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $nativeBefore[$nativePath]){throw 'Native module input changed'}}";if(!v.includes(marker))throw Error("inputmarker");v=v.replace(marker,body+"\n"+marker);
return{code:v,edits,body,marker,undefined:n};
}
