"""New packaging-only preflight; no generation, image decode/edit, GUI, EXE/build or install."""
import argparse,json,subprocess,sys,time
from pathlib import Path
from packaging_contract import *
from build_windows_qa import inspect,inno_text
p=argparse.ArgumentParser();p.add_argument('--prior-verified-qa',required=True,type=Path);a=p.parse_args()
prior=a.prior_verified_qa.resolve();source=prior/'fonte';manifest=prior/'manifesto-fonte.json';generator=prior/'gerar_fixtures_qa.py';old=prior/'local-preview'
checks={};start=time.monotonic()
def ck(k,v):checks[k]=bool(v);assert v,k
def reject(fn):
 try:fn()
 except (ValueError,RuntimeError,OSError):return True
 return False
report=inspect(source,manifest,generator)
ck('exact_33_candidate_source_files',report['source_verified']==33 and report['source_commit']==SOURCE_COMMIT)
ck('source_manifest_hash_pinned',sha(manifest)==SOURCE_MANIFEST_SHA)
ck('fixture_generator_hash_pinned',sha(generator)==GENERATOR_SHA)
prior_assets=verify_prior_assets(old);ck('three_previously_generated_asset_bytes_match',len(prior_assets)==3 and all(x['matches_prior_receipt'] for x in prior_assets.values()))
ck('four_static_web_assets_exact_source',all(file(source,'app/studio_web/'+n).is_file() for n in WEB[:4]))
ck('missing_bundle_assets_or_brand_refused',reject(lambda:bundle_record(source)))
ck('wrong_manifest_rejected',reject(lambda:verify_source(source,generator,generator)))
ck('wrong_generator_rejected',reject(lambda:verify_source(source,manifest,manifest)))
ck('missing_source_rejected',reject(lambda:verify_source(source/'missing',manifest,generator)))
ck('current_platform_build_blocked',not report['windows_x64_python312'])
ck('exact_dependency_mismatch_detected',not all(x['exact'] for x in report['dependencies'].values()))
ck('non_pe_refused',reject(lambda:pe_machine(Path(__file__))))
out=Path(__file__).resolve().parent/'must-not-create-build'
assert not out.exists()
r=subprocess.run([sys.executable,'-B','build_windows_qa.py','build','--source',str(source),'--manifest',str(manifest),'--generator',str(generator),'--output',str(out)],capture_output=True,text=True,timeout=20)
blocked=json.loads(r.stdout)
ck('actual_build_command_refuses_without_output',r.returncode==2 and blocked['state']=='blocked_or_failed' and not out.exists())
template=Path('setup.iss.template');iss=inno_text(template,out/'payload',out/'icon.ico',out/'setup')
ck('installer_config_separate_appid_dir',f'AppId={{{{{APP_ID}}}' in iss and '{localappdata}\\Programs\\FotonStudioV4QA' in iss)
ck('installer_per_user_desktop_optional', 'PrivilegesRequired=lowest' in iss and 'Flags: unchecked' in iss)
ck('no_updater_run_or_external_download',all(s not in iss.lower() for s in ('[run]','powershell','executionpolicy','downloadtemporaryfile','[installDelete]'.lower(),'http://','https://')))
ck('template_substitutions_complete',all(s not in iss for s in ('@OUTPUT@','@ICON@','@PAYLOAD@')))
ck('no_production_package',report['build_performed'] is False)
proof={'schema':'foton.v4.qa-package-static/1','checks':checks,'elapsed_seconds':time.monotonic()-start,'preflight':report,'previous_asset_hashes':prior_assets,'build_blocked_reason':blocked['reason'],'sources':{n:sha(n) for n in ('packaging_contract.py','launcher.py','build_windows_qa.py','setup.iss.template','requirements-windows-qa1.txt')},'build_performed':False,'executables_created':0,'image_processing_executed':False,'installer_executed':False,'notes':'Static/preflight only. Existing prior authorial assets verified by byte hashes; no generation. Native Windows EXE+ISCC build and selfcheck/install/rollback still pending.'}
Path('proof-packaging-static.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
print(json.dumps(proof))
