import ast,hashlib,json,re,subprocess,sys,tempfile
from pathlib import Path
import packaging_contract as contract
from build_windows_qa import inspect,stage_source,inno_text
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'foton-v4-fixtures-r1-20261223'
DIV=ROOT.parent/'foton-v4-header-mobile-r1-20261224'
BASE_DIV=ROOT.parent/'foton-v4-narrow-header-r1-20261224'
source=BASE/'fonte';manifest=BASE/'manifesto-fonte.json';generator=BASE/'gerar_fixtures_qa.py'
overlay=DIV/'candidate';overmanifest=ROOT/'overlay-manifest.json'
prior=ROOT/'prior_recipe'
proof=json.loads((prior/'proof-build-sanitized.json').read_bytes())['build']
checks={}
def check(n,v):checks[n]=bool(v);assert checks[n],n
def refuses(fn):
 try:fn()
 except (ValueError,OSError):return True
 return False
rows=contract.verify_source(source,manifest,generator)
check('base_manifest_and_generator_33_source_exact',len(rows)==33)
m=contract.verify_overlay(source,overlay,overmanifest)
check('three_overlay_source_actual_bytes',len(m['replace'])==3)
check('historical_receipt_hash',contract.sha(prior/'proof-build-sanitized.json')==m['prior_receipt_sha256'])
old=proof['bundle']['assets'];new=m['final_assets']
check('exactly_one_asset_change_from_QA3144',set(old)==set(new) and {k for k in old if old[k]!=new[k]}=={'app/studio_web/style.css'})
check('five_prior_generated_assets_pinned',len(m['reuse_assets'])==5 and all(old[k]==v==new[k] for k,v in m['reuse_assets'].items()))
check('icon_svg_unchanged',old['app/studio_web/icone.svg']==new['app/studio_web/icone.svg'])
check('same_QA_app_id',contract.APP_ID==proof['app_id'])
check('new_version',contract.VERSION=='4.0.0-qa.314.5')
check('same_effective_runtime_deps',contract.IMPORT_VERSIONS==proof['bundle']['dependencies'])
check('same_dist_versions',contract.DIST_VERSIONS=={k:v['expected'] for k,v in proof['platform']['dependencies'].items()})
r=inspect(source,manifest,generator,overlay,overmanifest)
check('inspect_without_assets_is_not_ready',r['source_verified']==33 and r['overlay_verified']==3 and r['ready_assets']is False and r['prior_assets_verified']==0 and r['build_performed']is False)
check('reject_overlay_wrong_bytes',refuses(lambda:contract.verify_overlay(source,BASE_DIV/'candidate',overmanifest)))
check('reject_manifest_wrong_bytes',refuses(lambda:contract.verify_overlay(source,overlay,manifest)))
check('reject_missing_prior_assets',refuses(lambda:contract.verify_reused_assets(ROOT/'absent')))
check('reject_prior_cloud_fixture_profile',refuses(lambda:contract.verify_reused_assets(BASE/'fonte')))
out=ROOT/'must-not-be-created'
check('stage_fails_before_creation_on_missing_assets',refuses(lambda:stage_source(source,manifest,generator,overlay,overmanifest,ROOT/'absent',out)) and not out.exists())
check('stage_fails_before_creation_on_wrong_overlay',refuses(lambda:stage_source(source,manifest,generator,BASE_DIV/'candidate',overmanifest,ROOT/'absent',out))and not out.exists())
check('bundle_refuses_incomplete_assets',refuses(lambda:contract.bundle_record(source)))
template=(ROOT/'setup.iss.template').read_text();oldtemplate=(prior/'setup.iss.template').read_text()
check('setup_only_version_fields_change',template==oldtemplate.replace('4.0.0-qa.314.4','4.0.0-qa.314.5').replace('4.0.314.4','4.0.314.5'))
check('setup_executable_and_install_dir_preserved',r'DefaultDirName={localappdata}\Programs\FotonStudioV4QA314' in template and r'FotonStudioV4QA314.exe' in template and 'VersionInfoVersion=4.0.314.5' in template)
check('launcher_identical',contract.sha(ROOT/'launcher.py')==contract.sha(prior/'launcher.py'))
rendered=inno_text(ROOT/'setup.iss.template',ROOT/'payload',ROOT/'test.ico',ROOT/'setup')
check('inno_tokens_expand_and_no_old_setup_name','@PAYLOAD@' not in rendered and '4.0.0-qa.314.4' not in rendered and 'FotonStudioV4QA314-4.0.0-qa.314.5-Setup' in rendered)
build=(ROOT/'build_windows_qa.py').read_text()
check('no_asset_generator_execution','spec.loader.exec_module' not in build and 'module.materialize' not in build and 'ferramentas.gerar_identidade' not in build)
check('real_build_preserves_new_absolute_output_guard','not args.output.is_absolute() or args.output.exists()' in build)
check('expected_asset_hashes_bound_in_runtime_manifest',contract.EXPECTED_ASSETS==new and 'overlay_manifest_sha256' in (ROOT/'packaging_contract.py').read_text())
cli=subprocess.run([sys.executable,'-B',str(ROOT/'build_windows_qa.py'),'build','--source',str(source),'--manifest',str(manifest),'--generator',str(generator),'--overlay',str(overlay),'--overlay-manifest',str(overmanifest),'--output',str(out)],capture_output=True,text=True,timeout=10)
check('real_build_cli_refuses_linux_no_output',cli.returncode==2 and 'Windows x64' in json.loads(cli.stdout)['reason'] and not out.exists())
check('no_stage_or_build_performed',not out.exists())
proof={'schema':'foton.qa3145.overlay-static-proof/1','status':'source_only_waiting_actual_prior_assets_windows_build','checks':checks,'passed':sum(checks.values()),'total':len(checks),'source_verified':len(rows),'overlay_verified':len(m['replace']),'prior_assets_metadata_verified':len(m['reuse_assets']),'prior_assets_bytes_verified':0,'overlay_manifest_sha256':contract.OVERLAY_MANIFEST_SHA,'base_source_commit':contract.SOURCE_COMMIT,'overlay_commit':contract.OVERLAY_COMMIT,'prior_package_commit':contract.PRIOR_PACKAGE_COMMIT,'version':contract.VERSION,'app_id':contract.APP_ID,'planned_final_assets':new,'scope':'Actual source and overlay byte checks; historical receipt not independently authenticated, SHA pin only; prior five byte assets absent on cloud, full stage not executed. No render, Windows build, install, browser or GUI.'}
with (ROOT/'proof-overlay-static.json').open('x',encoding='utf8') as h:json.dump(proof,h,indent=2);h.write('\n')
print(json.dumps(proof,indent=2))
