"""AST/guard preservation and explicit source-diff audit of the complete fork."""
from pathlib import Path
from collections import Counter
import ast,difflib,hashlib,json
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[2];SHA=lambda b:hashlib.sha256(b).hexdigest()
def main():
 original=(ROOT/'frozen-parent.py').read_bytes();parent=W/'experiments/tsl9-v4160-startup/verify-table-extension.py';assert parent.read_bytes()==original and SHA(original)=='20241839b9a419514087efa2d41d3786190d6b5b9356a92570bfe85c0567aabd';old=original.decode();new=(ROOT/'verify-data-anchor-extension.py').read_text();a=ast.parse(old);b=ast.parse(new);normalized=ast.parse(new.replace('ID2966-native-data-anchor-extension-spec-v1','ID2966-native-table-extension-spec-v1'));dump=lambda n:ast.dump(n,include_attributes=False)
 calls=lambda tree,name:Counter(dump(n)for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id==name)
 oldguards=calls(a,'need');newguards=calls(normalized,'need');assert not oldguards-newguards,'Original guard changed/removed';assert sum(oldguards.values())>70
 def functions(tree):return {n.name:n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)}
 af=functions(a);bf=functions(b);same=[]
 for name in ['local','run','check_chain','normalized','check_ram','check_new_providers','check_code_views','check_relative_providers']:
  assert dump(af[name])==dump(bf[name]),name;same.append(name)
 oldbody=[dump(n)for n in af['inspect_module'].body];newbody=[dump(n)for n in bf['inspect_module'].body];pos=0
 for statement in newbody:
  if pos<len(oldbody)and statement==oldbody[pos]:pos+=1
 assert pos==len(oldbody),'Original complete module gate retained as statement subsequence'
 oldroot=next(n for n in a.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='ROOT'for t in n.targets));newroot=next(n for n in b.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='ROOT'for t in n.targets));assert dump(oldroot)==dump(newroot)
 need={n.name for n in b.body if isinstance(n,ast.FunctionDef)};assert {'anchor_validate_proof','anchor_check_fields','anchor_actual_countercases','anchor_check_inherited_relative','anchor_symbol_record'}<=need
 assert 'anchor-gates.py'not in new and "runpy.run_path(str(ROOT/'verify.py'))"in new and "ROOT/'verify-table-extension.py'"in new
 assert "entry,'--spec',local(spec['baseline_spec'])"in new and "set(data_anchors)"in new and 'required_inherited_providers'in new and 'expected_inherited_relative32_expression_count'in new
 diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='frozen-parent.py',tofile='verify-data-anchor-extension.py'));(ROOT/'parent-to-engine.diff').write_bytes(diff.encode('utf-8'))
 result=dict(schema='ID2966-data-anchor-complete-engine-AST-audit-v1',passed=True,parent_sha256=SHA(original),parent_current_unchanged=True,parent_lines=len(old.splitlines()),engine_sha256=SHA((ROOT/'verify-data-anchor-extension.py').read_bytes()),engine_lines=len(new.splitlines()),all_original_need_guards_preserved=True,original_need_call_count=sum(oldguards.values()),new_need_call_count=sum(newguards.values()),only_old_guard_literal_normalized='spec schema name intentional extension',unchanged_complete_nested_functions=same,complete_original_inspect_module_statement_subsequence=True,default_ROOT_deployed_script_parent_unchanged=True,no_runtime_sidecar=True,source_diff_sha256=SHA((ROOT/'parent-to-engine.diff').read_bytes()),source_files={name:SHA((ROOT/name).read_bytes())for name in ['frozen-parent.py','anchor-gates.py','build-engine.py','verify-data-anchor-extension.py','audit-engine.py']},new_schema='ID2966-native-data-anchor-extension-spec-v1',new_report_schema='ID2966-native-data-anchor-extension-report-v1',target_executed=False,emulation=False,network=False,hardware=False)
 (ROOT/'ast-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in ['passed','parent_lines','engine_lines','original_need_call_count','new_need_call_count','no_runtime_sidecar']}))
if __name__=='__main__':main()
