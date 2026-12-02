from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[2]
s=(root/'apk-analysis/tsl9-v4160-runtime-loop-2026-10-21/review/run-final-mutants.ps1').read_text(encoding='utf-8-sig')
s=s.replace('experiments/tsl9-v4160-runtime-loop','experiments/tsl9-v4160-system-clock-query').replace('src/runtime_loop.c','src/system_clock_query.c')
s=s.replace('final-mutants/','mutants/')
s=s.replace("('/I'+$mutResident)","('/I'+$mutResident),('/I'+(Join-Path $mutRepo 'experiments/tsl9-v4160-runtime-loop/src'))")
(here/'run-mutants.ps1').write_text(s,encoding='utf8')
