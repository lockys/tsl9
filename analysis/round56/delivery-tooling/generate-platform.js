function generateQueuePlatform(oldPlatform,newUnitVerifier){
 let f=oldPlatform;
 const once=(a,b)=>{if(f.split(a).length-1!==1)throw Error("platform unique patch mismatch "+a.slice(0,65));f=f.replace(a,b);};
 once("'src/target_ble_service_events.h'|","'src/target_ble_service_events.h','src/target_ble_queue_callbacks.c','src/target_ble_queue_callbacks.h'|");
 once("'target_ble_service_events'))","'target_ble_service_events','target_ble_queue_callbacks'))");
 once("if($nativeGlobals.Count -ne 53)","if($nativeGlobals.Count -ne 55)");
 once("if($nativeHidden.Count -ne 26){throw 'Expected exactly twenty-six hidden internal aliases'}","if($nativeHidden.Count -ne 27){throw 'Expected exactly twenty-seven hidden internal aliases'}");
 once("@{name='tsl9_internal_rtc_select_1950c';target='tsl9_rtc_startup_1950c';bytes=6}))","@{name='tsl9_internal_rtc_select_1950c';target='tsl9_rtc_startup_1950c';bytes=6},@{name='tsl9_internal_ble_frame_8cfa';target='tsl9_ble_frame_8cfa';bytes=280}))");
 once("$nativeUndefined.Count -ne 120","$nativeUndefined.Count -ne 118");
 once("if($nativeRelocations -ne 878)","if($nativeRelocations -ne 886)");
 const lines=f.split("\n");
 for(const prefix of [" if(-not $nativeRelocation.defined","if($nativeWritable.Count -or"]){
 const i=lines.findIndex(l=>l.startsWith(prefix));if(i<0)throw Error("allowlist line absent");
 for(const name of ["tsl9_runtime_unported_13156","tsl9_runtime_unported_13cc8"]){const item="'"+name+"',";if(lines[i].split(item).length-1!==1)throw Error("missing prior UND");lines[i]=lines[i].replace(item,"");}
 }
 f=lines.join("\n");
 once("foreach($nativeApi in @('tsl9_runtime_unported_112be'","foreach($nativeApi in @('tsl9_runtime_unported_13156','tsl9_runtime_unported_13cc8','tsl9_runtime_unported_112be'");
 for(const name of ["tsl9_runtime_unported_13156","tsl9_runtime_unported_13cc8"]){
 once("symbol='"+name+"';addend=0;lo_type=24;defined=$false;role='deferred-callback-address'","symbol='"+name+"';addend=0;lo_type=24;defined=$true;role='callback-address'");
 }
 const start=newUnitVerifier.indexOf("$queueCallbackSpecs="),endMarker="$nativePassed=$nativePassed -and $queueCallbackAllPassed",end=newUnitVerifier.indexOf(endMarker,start)+endMarker.length;
 if(start<0||end<endMarker.length)throw Error("unit verifier block missing");
 let block=newUnitVerifier.slice(start,end);let count=0;
 block=block.replace(/name='tsl9_internal_ble_frame_8cfa';rd=([01]);defined=\$false/g,(_,rd)=>{count++;return "name='tsl9_internal_ble_frame_8cfa';rd="+rd+";defined=$true";});
 if(count!==2)throw Error("expected two shared body edges");
 once("$serviceEventSpecs=",block+"\n\n$serviceEventSpecs=");
 once("passed=$nativePassed;service_event_bodies=","passed=$nativePassed;queue_callback_bodies=$queueCallbackBodies;queue_callback_symbolic_jumps=4;queue_callback_pc_relative_pairs=2;service_event_bodies=");
 return f;
}
