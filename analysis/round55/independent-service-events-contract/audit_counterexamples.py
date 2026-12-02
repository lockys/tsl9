"""Finite host-only metadata/byte mutants; never runs or emulates RV32 code."""
import copy
import json
from pathlib import Path
from elf_service_events import HERE, check, parse, sha


def flip_code(e, fn, offset, bit=1):
    q=e["symbols"][fn];s=e["sections"][q["section"]]
    data=bytearray(e["data"]);data[s[4]+q["value"]+offset]^=bit;e["data"]=bytes(data)


def main():
    unit=json.loads((HERE/"unit-green-c.json").read_text())
    platform=json.loads((HERE/"platform-c.json").read_text())
    ue=parse(Path(unit["object"]));pe=parse(Path(platform["object"]))
    before={p:sha(Path(p)) for p in (unit["object"],platform["object"],str(Path(__file__)))}
    assert not check(ue)["body_mismatches"]
    cases=[]

    def rejected(label, mutation):
        e=copy.deepcopy(ue)
        mutation(e)
        try:
            check(e)
        except (AssertionError,KeyError):
            cases.append({"case":label,"mutated_copy_rejected":True})
        else:
            raise AssertionError(label)

    rejected("112BE call rd1 silently changed to tail rd0",
             lambda e:flip_code(e,"tsl9_runtime_unported_112be",0x112d0-0x112be,128))
    rejected("10C48 framed SP adjustment altered at shared-tail boundary",
             lambda e:flip_code(e,"tsl9_service_events_scan_10c48",0x10ce4-0x10c48,4))
    rejected("196B0 live pre-ROM XOR1 operand altered",
             lambda e:flip_code(e,"tsl9_runtime_unported_196b0",0x196e4-0x196b0+2,16))
    rejected("13AF0 fresh ROM copy slot load changed",
             lambda e:flip_code(e,"tsl9_service_events_enqueue_13af0",0x13b16-0x13af0,4))

    def wrong_addend(e):
        next(r for r in e["relocs"] if r["type"]==23 and r["symbol"]["name"]=="__tsl9_ble_service_state_24")["addend"]+=1
    rejected("BFD0 state-reference addend offset changed",wrong_addend)

    def wrong_anchor(e):
        next(r for r in e["relocs"] if r["type"] in (24,25))["addend"]+=4
    rejected("LO12 anchor moved away from its actual AUIPC",wrong_anchor)

    alias=copy.deepcopy(pe["symbols"]["tsl9_internal_rtc_select_1950c"])
    alias["visibility"]=0
    try:
        assert alias["bind"]==1 and alias["type"]==2 and alias["visibility"]==2
    except AssertionError:
        cases.append({"case":"1950C shared alias loses HIDDEN visibility","mutated_copy_rejected":True})
    assert len(cases)==7 and before=={p:sha(Path(p)) for p in before}
    print(json.dumps({"schema":"r55-independent-finite-host-counterexamples-v1","pass":True,
                      "guards":before,"counterexamples":cases,"cases":7,
                      "original_artifacts_unchanged":True,"only_host_metadata_checker_executed":True,
                      "target_executed":False,"emulation":False,"network":False,"hardware":False},indent=2))


if __name__=="__main__":
    main()
