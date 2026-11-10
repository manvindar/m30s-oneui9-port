"""Pinned donor source/ABI and production-Java host tests. No APK or phone use."""
import hashlib
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

import patch_systemui_normal_panel_tint as patch
import patch_systemui_custom_alpha as shared
from test_smali_alpha_vm import invoke_suspend

ROOT = Path(__file__).resolve().parents[2]
BOUNDARY = ROOT/'tools/oneui/normal_panel_tint'
sys.path.insert(0,str(BOUNDARY))
from host_boundary import write_stubs


class TintSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources=patch.load_donor()
        cls.changed,cls.bindings=patch.patch_sources(cls.sources)

    def test_no_application_lifetime_collectors_and_attachment_hook_exists(self):
        provider=self.changed[patch.BASE+patch.PROVIDER+'.smali']
        self.assertNotIn('applicationScopeProvider',provider,'Tint collectors must not live in application scope')
        hook=self.changed[patch.ATTACH_PATH]
        self.assertIn('Lm30s/NormalPanelTint$Owner;->begin',hook)
        self.assertIn('Lkotlinx/coroutines/CoroutineScope;',hook)

    def test_factory_constructor_descriptor_matches_emitted_model(self):
        model=self.changed[patch.BASE+patch.MODEL+'.smali']
        provider=self.changed[patch.BASE+patch.PROVIDER+'.smali']
        declared=re.search(r'\.method public constructor (<init>\([^\n]+)',model).group(1)
        called=re.search(re.escape('L'+patch.MODEL+';->')+r'(<init>\([^\n]+)',provider).group(1)
        self.assertEqual(called,declared,'New owner must match the actual model constructor ABI')

    def test_guarded_tint_source_exists_for_review(self):
        self.assertTrue((BOUNDARY/'NormalPanelTint.java').is_file(),
                        'Missing normal-only tint source; shared alpha cannot be lowered globally')

    def test_exact_pinned_donor_set_and_three_source_files_change(self):
        self.assertEqual(len(self.sources),50)
        self.assertEqual(set(self.changed),{patch.BASE+name+'.smali' for name in [patch.MODEL,patch.PROVIDER]}|{patch.ATTACH_PATH})
        for path,data in self.sources.items():
            self.assertEqual(hashlib.sha256(data.encode()).hexdigest(),patch.PINS[path])

    def test_wrong_and_already_patched_sources_reject(self):
        wrong=dict(self.sources);wrong[patch.BASE+patch.MODEL+'.smali']+='\n'
        with self.assertRaises(ValueError):patch.patch_sources(wrong)
        with self.assertRaises(ValueError):patch.patch_sources({**self.sources,**self.changed})
        with self.assertRaises(ValueError):patch.patch_sources({})

    def test_source_preserves_every_unrelated_method_and_all_fields(self):
        for path,new in self.changed.items():
            old=self.sources[path]
            fields=lambda s:re.findall(r'^\.field .*$',s,re.M)
            self.assertEqual(fields(old),[f for f in fields(new) if ' tintOwner:' not in f],path)
            methods=lambda s:re.findall(r'(\.method [^\n]+\n.*?\.end method)',s,re.S)
            old_methods,new_methods=methods(old),methods(new)
            self.assertEqual(len(old_methods),len(new_methods),path)
            affected=0
            for a,b in zip(old_methods,new_methods):
                if a!=b:
                    affected+=1
                    self.assertTrue('<init>' in a or ' create(' in a or ' invokeSuspend(' in a,path)
            # Only three method bodies change; the model adds one explicit owner field.
            self.assertEqual(affected,1,path)

    def test_tint_view_context_and_model_assignment_are_separate_from_common(self):
        binder=self.sources[patch.BASE+patch.BINDER+'.smali']
        self.assertNotIn(patch.BASE+patch.BINDER+'.smali',self.changed)
        self.assertNotIn(patch.BASE+patch.FACTORY+'.smali',self.changed)
        model=self.changed[patch.BASE+patch.MODEL+'.smali']
        self.assertIn('Lm30s/NormalPanelTint$Owner;->getOutput()',model)
        self.assertNotIn('CommonInteractor;->maxAlpha:',model)
        self.assertIn('CommonInteractor;->updateBackgroundColor:',model)
        self.assertIn('CommonInteractor;->configurationForBackgroundChanged:',model)

    def test_all_twenty_guard_flows_match_actual_donor_public_field_descriptors(self):
        self.assertEqual([b['index'] for b in self.bindings],list(range(20)))
        for b in self.bindings:
            if b['field']:
                self.assertEqual(patch.field_type(self.sources,b['owner'],b['field']),b['descriptor'])
                self.assertTrue(b['descriptor'].startswith('Lkotlinx/coroutines/flow/'))
            if b['acquisition'].endswith('Provider'):
                self.assertEqual(patch.field_type(self.sources,patch.COMPONENT,b['acquisition']),'Ldagger/internal/Provider;')
        self.assertEqual(self.bindings[19]['field'],'transitionState')
        self.assertEqual(self.bindings[10]['field'],'detailedWakefulness')
        source=(BOUNDARY/'NormalPanelTint.java').read_text()
        self.assertIn('internalWakefulnessState!=WakefulnessState.AWAKE',source)
        self.assertNotIn('.isAwake()',source)

    def test_exact_donor_configuration_tuple_uses_theme_sequence(self):
        owner='com/android/systemui/blur/domain/interactor/SecBlurCustomColorInteractor$special$$inlined$map$1$2'
        fields=re.findall(r'Landroid/content/res/Configuration;->(\w+):I',patch.find_owner(self.sources,owner))
        self.assertEqual(fields,['uiMode','themeSeq','assetsSeq'])
        source=(BOUNDARY/'NormalPanelTint.java').read_text()
        self.assertIn('config.themeSeq).equals(tuple.getSecond())',source)
        self.assertNotIn('config.orientation',source)

    def test_only_donor_present_flow_overloads_are_referenced(self):
        flow=self.sources['SystemUI.decoded/smali_classes5/kotlinx/coroutines/flow/FlowKt.smali']
        for n,fn,ret in [(5,6,3),(4,5,2)]:
            desc='combine('+('Lkotlinx/coroutines/flow/Flow;'*n)+'Lkotlin/jvm/functions/Function'+str(fn)+';)Lkotlinx/coroutines/flow/FlowKt__ZipKt$combine$$inlined$combineUnsafe$FlowKt__ZipKt$'+str(ret)+';'
            self.assertIn('.method public static final '+desc,flow)
        self.assertIn('stateIn(Lkotlinx/coroutines/flow/Flow;Lkotlinx/coroutines/CoroutineScope;Lkotlinx/coroutines/flow/SharingStarted;Ljava/lang/Object;)Lkotlinx/coroutines/flow/ReadonlyStateFlow;',flow)
        companion=self.sources['SystemUI.decoded/smali_classes5/kotlinx/coroutines/flow/SharingStarted$Companion.smali']
        self.assertIn('.field public static final Eagerly:Lkotlinx/coroutines/flow/StartedEagerly;',companion)
        eager=self.sources['SystemUI.decoded/smali_classes5/kotlinx/coroutines/flow/StartedEagerly.smali']
        self.assertIn('SharingCommand;->START:',eager)

    def test_new_lifecycle_calls_exist_in_pinned_donor(self):
        owners={n:patch.find_owner(self.sources,n) for n in ['kotlinx/coroutines/Job','kotlinx/coroutines/JobImpl','kotlinx/coroutines/JobSupport','kotlinx/coroutines/CoroutineScopeKt','kotlinx/coroutines/flow/StateFlowImpl','kotlinx/coroutines/flow/ReadonlyStateFlow','kotlin/coroutines/CoroutineContext']}
        for owner,method in [
          ('kotlinx/coroutines/Job','invokeOnCompletion(ZZLkotlin/jvm/functions/Function1;)Lkotlinx/coroutines/DisposableHandle;'),
          ('kotlinx/coroutines/JobImpl','<init>(Lkotlinx/coroutines/Job;)V'),
          ('kotlinx/coroutines/JobSupport','childCancelled(Ljava/lang/Throwable;)Z'),
          ('kotlinx/coroutines/CoroutineScopeKt','CoroutineScope(Lkotlin/coroutines/CoroutineContext;)Lkotlinx/coroutines/internal/ContextScope;'),
          ('kotlinx/coroutines/flow/StateFlowImpl','<init>(Ljava/lang/Object;)V'),
          ('kotlinx/coroutines/flow/StateFlowImpl','setValue(Ljava/lang/Object;)V'),
          ('kotlinx/coroutines/flow/ReadonlyStateFlow','<init>(Lkotlinx/coroutines/flow/StateFlow;Lkotlinx/coroutines/Job;)V'),
          ('kotlin/coroutines/CoroutineContext','get(Lkotlin/coroutines/CoroutineContext$Key;)Lkotlin/coroutines/CoroutineContext$Element;'),
          ('kotlin/coroutines/CoroutineContext','plus(Lkotlin/coroutines/CoroutineContext;)Lkotlin/coroutines/CoroutineContext;')]:
            self.assertRegex(owners[owner],r'(?m)^\.method public [^\n]*'+re.escape(method)+r'$')

    def test_factory_low_register_calls_and_slots_are_bounded(self):
        text=self.changed[patch.BASE+patch.PROVIDER+'.smali']
        self.assertIn('.locals 14',text)
        self.assertIn('move-object/from16 v0, p0',text)
        self.assertEqual(text.count('aput-object v8, v6, v9'),20)
        self.assertIn('invoke-static {v6, v11}',text)
        body=text.split('.method public final create(',1)[1]
        for line in body.splitlines():
            if line.strip().startswith('invoke-') and '/range' not in line:
                self.assertNotRegex(line,r'\bp[01]\b')
                self.assertTrue(all(int(r)<16 for r in re.findall(r'\bv(\d+)\b',line)),line)

    def test_source_producer_is_host_only_and_new_output_guarded(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'proposal'
            first=subprocess.run([sys.executable,str(ROOT/'tools/oneui/patch_systemui_normal_panel_tint.py'),str(output)],capture_output=True,text=True)
            self.assertEqual(first.returncode,0,first.stderr)
            receipt=json.loads((output/'receipt.json').read_text())
            self.assertIn('NO_DONOR_DEX_NO_APK_NOT_RELEASED',receipt['state'])
            for name,h in receipt['output_pins'].items():self.assertEqual(hashlib.sha256((output/name).read_bytes()).hexdigest(),h)
            second=subprocess.run([sys.executable,str(ROOT/'tools/oneui/patch_systemui_normal_panel_tint.py'),str(output)],capture_output=True,text=True)
            self.assertNotEqual(second.returncode,0)
            self.assertIn('Output must be new',second.stderr)
            self.assertFalse(list(output.rglob('*.apk')))
            self.assertFalse(list(output.rglob('*.dex')))

    def test_production_java_guards_reactivity_and_actual_donor_alpha_cross_product(self):
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp);stubs=write_stubs(work/'test-only-abi',self.sources)
            fixtures=work/'donor-alpha.csv'
            src={name:patch.find_owner(self.sources,'com/android/systemui/blur/domain/interactor/'+name[:-6]) for name in shared.PINS}
            reviewed=shared.patch_sources(src)
            alpha=reviewed[shared.ALPHA]
            lines=[]
            for a,reduced,custom,massive,tablet in itertools.product(range(256),[False,True],[False,True],[False,True],[False,True]):
                color=(a<<24)|0xe9dfcd
                common,_=invoke_suspend(alpha,{'Z$0':reduced,'Z$1':custom},{0x7e0607d2:color},massive=massive,tablet=tablet)
                expected=.3 if a==255 and custom and not reduced and not tablet else common
                lines.append(f'{color:08x},{common},{int(reduced)},{int(custom)},{int(tablet)},{expected}')
            self.assertEqual(len(lines),4096);fixtures.write_text('\n'.join(lines)+'\n')
            classes=work/'classes';classes.mkdir()
            compile=subprocess.run(['javac','--release','8','-encoding','UTF-8','-d',str(classes)]+[str(p) for p in stubs]+[str(BOUNDARY/'NormalPanelTint.java'),str(BOUNDARY/'TintLifetime.java'),str(BOUNDARY/'TestNormalPanelTint.java')],capture_output=True,text=True)
            self.assertEqual(compile.returncode,0,compile.stderr)
            run=subprocess.run(['java','-Xmx192m','-cp',str(classes),'m30s.TestNormalPanelTint',str(fixtures)],capture_output=True,text=True,timeout=60)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn('PASS ',run.stdout);self.assertIn('not Android runtime',run.stdout)
            dis=subprocess.run(['javap','-classpath',str(classes),'-c','-p','m30s.NormalPanelTint$Owner'],capture_output=True,text=True)
            self.assertEqual(dis.returncode,0,dis.stderr)
            self.assertIn('SharingStarted$Companion.Eagerly:',dis.stdout)
            self.assertIn('FlowKt__ZipKt$combine$$inlined$combineUnsafe$FlowKt__ZipKt$3',dis.stdout)
            self.assertIn('FlowKt__ZipKt$combine$$inlined$combineUnsafe$FlowKt__ZipKt$2',dis.stdout)
            # Match actual JVM field references against owning pinned donor files.
            verbose=subprocess.run(['javap','-classpath',str(classes),'-verbose','-p','m30s.NormalPanelTint','m30s.NormalPanelTint$Owner'],capture_output=True,text=True)
            self.assertEqual(verbose.returncode,0,verbose.stderr)
            refs=re.findall(r'Fieldref\s+.*?// ([\w/$]+)\.(\w+):(\S+)',verbose.stdout)
            linked=0
            for owner,field,descriptor in refs:
                if owner.startswith('com/android/systemui/') or owner in ['kotlinx/coroutines/flow/SharingStarted','kotlinx/coroutines/flow/SharingStarted$Companion']:
                    declaration=patch.find_owner(self.sources,owner)
                    self.assertRegex(declaration,r'(?m)^\.field public .*?'+re.escape(field+':'+descriptor)+r'$')
                    linked+=1
            self.assertGreaterEqual(linked,9)
            # No actual source is overwritten for mutation sensitivity checks.
            for name,mutated,expected_failure in [
              ('keep-opaque',(BOUNDARY/'NormalPanelTint.java').read_text().replace('return Float.valueOf(NORMAL_ALPHA);','return fallback;'),'opaque themed normal tint'),
              ('stop-guard-collector',(BOUNDARY/'NormalPanelTint.java').read_text().replace('SharingStarted.Companion.Eagerly','SharingStarted.Companion.WhileSubscribed$default(SharingStarted.Companion,0L,3)'),'Guard collector must stay active across tint detach'),
              ('force-low-alpha',(BOUNDARY/'NormalPanelTint.java').read_text().replace('if(values==null || values.length!=20','if(values!=null)return Float.valueOf(NORMAL_ALPHA);\n  if(values==null || values.length!=20'),'guards/alpha 0/0')]:
                mutant=work/name;mutant.mkdir();source=mutant/'NormalPanelTint.java';source.write_text(mutated)
                target=mutant/'classes';target.mkdir()
                built=subprocess.run(['javac','--release','8','-d',str(target)]+[str(p) for p in stubs]+[str(source),str(BOUNDARY/'TintLifetime.java'),str(BOUNDARY/'TestNormalPanelTint.java')],capture_output=True,text=True)
                self.assertEqual(built.returncode,0,built.stderr)
                rejected=subprocess.run(['java','-cp',str(target),'m30s.TestNormalPanelTint',str(fixtures)],capture_output=True,text=True,timeout=60)
                self.assertNotEqual(rejected.returncode,0)
                self.assertIn(expected_failure,rejected.stderr)
            classes_produced=sorted(p.name for p in classes.glob('m30s/*.class') if not p.name.startswith('Test'))
            print(run.stdout.strip()+'; donor JVM field links='+str(linked)+'; 3 behavior/lifecycle mutations rejected; helper JVM classes='+str(len(classes_produced)))

if __name__=='__main__':unittest.main()
