"""Bind three local callback shapes and reset handoff in retained ELF metadata."""
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent;BASE=HERE.parent.parent
OLD=BASE/"fifty-fifth-round/independent-service-events-contract"
sys.path.insert(0,str(OLD))
from elf_service_events import body,own_relocs,parse,sha


def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v


def instructions(raw):
    result=[];off=0
    while off<len(raw):
        h=int.from_bytes(raw[off:off+2],"little");size=2 if h&3!=3 else 4
        w=int.from_bytes(raw[off:off+size],"little");r={"offset":off,"bytes":raw[off:off+size].hex(),"width":size}
        if size==4:
            op=w&127;rd=w>>7&31;rs1=w>>15&31;f=w>>12&7
            if op==0x37:r.update(op="LUI",rd=rd,immediate=w&0xfffff000)
            elif op==0x13 and f==0:r.update(op="ADDI",rd=rd,rs1=rs1,immediate=sx(w>>20,12))
            elif op==3 and f==2:r.update(op="LW",rd=rd,rs1=rs1,immediate=sx(w>>20,12))
            elif op==0x67 and f==0:r.update(op="JALR",rd=rd,rs1=rs1,immediate=sx(w>>20,12))
        elif h&0xe003==0x4000:
            r.update(op="LW",rd=8+(h>>2&7),rs1=8+(h>>7&7),immediate=((h>>10&7)<<3)|((h>>6&1)<<2)|((h>>5&1)<<6))
        elif h&0xf07f==0x9002 and h>>7&31:
            r.update(op="JALR",rd=1,rs1=h>>7&31,immediate=0)
        result.append(r);off+=size
    assert off==len(raw)
    return result


def main():
    layoutpath=BASE/"fifty-first-round/independent-runtime-memory/parent-initial-observed-reset-layouts.json"
    layout=json.loads(layoutpath.read_text())["runtime"]
    assert (layout["gp"],layout["data_start"],layout["data_end"],layout["bss_start"],layout["bss_end"],layout["rom_entry"])==(0x20004000,0x20004000,0x20004088,0x20004088,0x2000c950,0x40000)
    guard={str(p):sha(p) for p in [Path(__file__),OLD/"elf_service_events.py",layoutpath]};results=[]
    for mode in ("c","cpp"):
        p=BASE/"fifty-sixth-round"/("platform-"+mode+".json");j=json.loads(p.read_text());obj=Path(j["object"])
        assert sha(obj)==j["object_sha256"];e=parse(obj);guard[str(p)]=sha(p);guard[str(obj)]=sha(obj)
        chains=[]
        for name,location in (("tsl9_ble_bb_irq",0x20000004),("tsl9_entry_main_8180",0x20000000)):
            ins=instructions(body(e,name));matches=[]
            for i,o in enumerate(ins[:-1]):
                nxt=ins[i+1]
                if o.get("op")=="LW" and nxt.get("op")=="JALR" and nxt["rs1"]==o["rd"] and nxt["rd"]==1 and nxt["immediate"]==0:
                    base=[v for v in ins[:i] if v.get("op")=="LUI" and v["rd"]==o["rs1"] and v["immediate"]==0x20000000]
                    assert len(base)==1 and base[0]["immediate"]+o["immediate"]==location
                    matches.append({"symbol":name,"location":hex(location),"base_definition":base[0],"load":o,"transfer":nxt,
                                    "local_load_to_transfer_same_register":True,"arguments":"entry raw a0..a7 not normalized; a5 holds callback word",
                                    "loop_or_opaque_callee_register_retention":"unknown"})
            assert len(matches)==1;chains.extend(matches)
        ins=instructions(body(e,"tsl9_ble_lle_irq"));matches=[]
        for i,o in enumerate(ins[:-2]):
            load,transfer=ins[i+1:i+3]
            if o.get("op")=="ADDI" and o.get("rs1")==3 and o.get("immediate")==384:
                assert o["rd"]==11 and load.get("op")=="LW" and load["rd"]==10 and load["rs1"]==11 and load["immediate"]==0
                assert transfer.get("op")=="JALR" and transfer["rd"]==1 and transfer["rs1"]==10 and transfer["immediate"]==0 and transfer["width"]==4
                matches.append({"symbol":"tsl9_ble_lle_irq","location":"gp+384","conditional_numeric_location":"0x20004180",
                                "address_definition":o,"load":load,"transfer":transfer,"arguments":{"a0":"loaded callback pointer itself","a1":"gp+384 address","a2_a7":"raw interrupted values"},
                                "local_load_to_transfer_same_register":True,"entry_GP_value_and_provider_retention":"unknown"})
        assert len(matches)==1;chains.extend(matches)
        name="tsl9_reset_entry";raw=body(e,name);rels=own_relocs(e,name)
        rom=[r for r in rels if r["type"]==17 and r["symbol"]["name"]=="__tsl9_rom_entry"]
        assert len(rom)==1 and not rom[0]["symbol"]["section"] and rom[0]["addend"]==0
        off=rom[0]["relative_offset"];w=struct.unpack_from("<I",raw,off)[0]
        assert w&127==0x6f and w>>7&31==0
        assert raw[off+4:]==bytes.fromhex("730020307300203001a0")
        mepc=bytes.fromhex("73901234");assert raw.count(mepc)==1
        runtime=[r for r in rels if r["type"]==23 and r["symbol"]["name"]=="__tsl9_runtime_entry"]
        assert len(runtime)==1 and runtime[0]["symbol"]["section"]
        handoff={"reset_symbol":name,"runtime_address_HI_relocation_offset":runtime[0]["relative_offset"],
                 "mepc_CSR_write_encoding":mepc.hex(),"ROM_JAL_offset":off,"ROM_JAL_rd":0,
                 "ROM_symbol":"__tsl9_rom_entry","final_ROM_symbol_resolved":False,"original_candidate":"0x40000",
                 "suffix":"MRET,MRET,self-loop","suffix_presence_proves_startup_executes_MRET":False,
                 "ROM_return_to_runtime_mechanism":"unproved"}
        # Product C source bytes must match the compiled producer's native inputs.
        source_bind=[]
        for source,want in j["source_sha256"].items():
            if source.endswith(".c"):
                current=Path(r"C:\Users\locky\Documents\projects\re-tsl9\experiments\tsl9-contract-model\src")/Path(source).name
                assert sha(current)==want;source_bind.append({"file":current.name,"sha256":want})
        assert len(source_bind)==26
        results.append({"mode":mode,"callback_chains":chains,"handoff":handoff,"compiled_source_inputs_match_current_product":source_bind})
    assert all(sha(Path(p))==v for p,v in guard.items())
    locations=[]
    for address in (0x20000000,0x20000004,0x20000008,0x20004180):
        inside_data=layout["data_start"]<=address and address+4<=layout["data_end"]
        inside_bss=layout["bss_start"]<=address and address+4<=layout["bss_end"]
        locations.append({"address":hex(address),"width":4,"observed_original_reset_coverage":"data" if inside_data else "bss" if inside_bss else "outside",
                          "reset_effect":"zero-if-BSS-loop-completes-with-matching-valid-final-layout" if inside_bss else "not-covered-by-observed-copy-or-BSS-loops",
                          "actual_memory_value":"not-read-unproved"})
    print(json.dumps({"schema":"r57-critical-local-provider-witness-binding-v1","pass":True,"guards":guard,"results":results,
                      "original_layout_metadata":layout,"provider_range_coverage":locations,
                      "native_final_layout_symbols_still_unresolved":True,"new_original_body_or_data_read":False,
                      "physical_provider_callability_proved":False,"GP_retention_across_external_code_proved":False,
                      "target_compiled":False,"target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))


if __name__=="__main__":main()
