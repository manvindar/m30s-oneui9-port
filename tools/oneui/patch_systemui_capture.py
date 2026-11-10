"""Pinned SystemUI-only transport candidate; host-only, runtime unverified."""
import hashlib
PROVIDER_SHA256='c8ad159eebbd15e399ef682fb2e9f8e9d44c6c089e6797bdc852720cff8f0685'
METHOD_SHA256='edeeb123dcdf9a3bbba57e7fafa26df7335cdea8360ae402e7fb5824be0236ec'
ANCHOR='.method public final getScreenShot()Landroid/graphics/Bitmap;'
REPLACEMENT=""".method public final getScreenShot()Landroid/graphics/Bitmap;
    .locals 1

    iget-object v0, p0, Lcom/android/systemui/blur/domain/interactor/WindowManagerScreenShotProvider;->context:Landroid/content/Context;

    invoke-static {v0}, Lm30s/SceneCapture;->capture(Landroid/content/Context;)Landroid/graphics/Bitmap;

    move-result-object v0

    return-object v0
.end method"""
def patch_provider(text):
    if hashlib.sha256(text.encode()).hexdigest()!=PROVIDER_SHA256:
        raise ValueError('Unexpected or already-patched provider source')
    if text.count(ANCHOR)!=1:raise ValueError('Ambiguous capture method')
    at=text.index(ANCHOR);end=text.index('.end method',at)+len('.end method')
    if hashlib.sha256(text[at:end].encode()).hexdigest()!=METHOD_SHA256:raise ValueError('Capture method changed')
    return text[:at]+REPLACEMENT+text[end:]

import argparse,io,json,shutil,struct,subprocess,tempfile,zipfile
from patch_camera_lens import splice_dex,verify_splice,eocd,central_entries
SOURCE_SHA256='05845fb982248cb1889a8921d936bc690e94d8f305025284acfc5cd092c060da'
DEX_SHA256='d9546688f564dd2876a5e9ba831d07d690e7da8438ac20e7cf26598530b0eb5a'
PROVIDER='smali_classes2/com/android/systemui/blur/domain/interactor/WindowManagerScreenShotProvider.smali'
HERE=__import__('pathlib').Path(__file__).resolve().parent

def run(command):
    r=subprocess.run([str(v) for v in command],capture_output=True,text=True)
    if r.returncode:raise ValueError('Command failed: '+str(command[0])+'\n'+(r.stdout+r.stderr)[-1600:])
    return r.stdout+r.stderr

def splice_capture(raw,dex):
    result=bytearray(splice_dex(raw,{'classes2.dex':dex}))
    _,count,_,cd=eocd(result);entries,_=central_entries(result,cd,count)
    entry=entries['classes2.dex'];needed=struct.unpack_from('<H',result,entry+6)[0]
    local=struct.unpack_from('<I',result,entry+42)[0];struct.pack_into('<H',result,local+4,needed)
    result=bytes(result);verify_splice(raw,result,{'classes2.dex':dex});return result

def build(source,output,receipt,work,apktool,javac,d8,android_jar):
    if any(p.exists() or p.is_symlink() for p in [output,receipt,work]):raise ValueError('Output/receipt/work must be new')
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA256:raise ValueError('Unsupported or already-patched source APK')
    with zipfile.ZipFile(io.BytesIO(raw)) as original:
        if hashlib.sha256(original.read('classes2.dex')).hexdigest()!=DEX_SHA256:raise ValueError('Source DEX changed')
        manifest=original.read('AndroidManifest.xml')
    work.mkdir(parents=True)
    helper_classes=work/'helper-classes';helper_classes.mkdir()
    helper_dex=work/'helper-dex';helper_dex.mkdir()
    java_sources=[HERE/'shade_capture/CaptureTicket.java',HERE/'shade_capture/CaptureFlight.java',HERE/'shade_capture/SceneCapture.java']
    compile_log=run([javac,'-source','8','-target','8','-Xlint:-options','-cp',android_jar,'-d',helper_classes,*java_sources])
    dex_log=run([d8,'--min-api','29','--lib',android_jar,'--output',helper_dex,*sorted(helper_classes.rglob('*.class'))])
    helper_apk=work/'helper-only.apk'
    with zipfile.ZipFile(helper_apk,'x') as z:
        z.writestr('AndroidManifest.xml',manifest);z.writestr('classes.dex',(helper_dex/'classes.dex').read_bytes())
    decoded=work/'decoded';helper_decoded=work/'helper-decoded'
    decode_log=run([apktool,'d','-r','-f','-j','2','-o',decoded,source])
    run([apktool,'d','-r','-f','-j','2','-o',helper_decoded,helper_apk])
    target=decoded/PROVIDER;target.write_text(patch_provider(target.read_text()))
    if (decoded/'smali_classes2/m30s').exists():raise ValueError('Helper namespace occupied')
    shutil.copytree(helper_decoded/'smali/m30s',decoded/'smali_classes2/m30s')
    rebuilt=work/'rebuilt.apk';build_log=run([apktool,'b','-j','2','-o',rebuilt,decoded])
    with zipfile.ZipFile(rebuilt) as z:dex=z.read('classes2.dex')
    patched=splice_capture(raw,dex)
    with output.open('xb') as stream:stream.write(patched)
    result={'state':'HOST_CANDIDATE_RUNTIME_UNVERIFIED','source_apk_sha256':SOURCE_SHA256,'source_dex_sha256':DEX_SHA256,
            'output_apk_sha256':hashlib.sha256(patched).hexdigest(),'output_dex_sha256':hashlib.sha256(dex).hexdigest(),
            'source_provider_sha256':PROVIDER_SHA256,'source_method_sha256':METHOD_SHA256,'changed_zip_members':['classes2.dex'],
            'provider_method':'WindowManagerScreenShotProvider.getScreenShot()Landroid/graphics/Bitmap;',
            'helper_sources':{str(s.relative_to(HERE)):hashlib.sha256(s.read_bytes()).hexdigest() for s in java_sources},
            'helper_dex_sha256':hashlib.sha256((helper_dex/'classes.dex').read_bytes()).hexdigest(),
            'compile_log':compile_log,'dex_log':dex_log,'decode_log':decode_log,'build_log':build_log,
            'signature':'INVALID ordinary APK signature; signing block bytes retained; no enforcement changes',
            'scope':'capture transport only; original stock filter, face nullguard and forced transparency accessor retained',
            'runtime_required':'normal SystemUI uid/domain/permissions, own-layer/secure exclusion, callback/buffer lifetime, actual compact/full rendering and awake timings'}
    with receipt.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ['source','output','receipt','work','apktool','javac','d8','android-jar']:p.add_argument('--'+flag,type=__import__('pathlib').Path,required=True)
    a=p.parse_args();result=build(a.source,a.output,a.receipt,a.work,a.apktool,a.javac,a.d8,a.android_jar);print(json.dumps(result,indent=2))

# Comparing decoded symbolic instructions avoids treating relinked DEX indexes as
# behavioral changes. Only these two assembler encodings are normalized.
def normalize_smali(text):
    import re
    text=re.sub(r'(?m)^(\s*)const-string/jumbo ',r'\1const-string ',text)
    text=re.sub(r'(?m)^(\.field [^\n]+:Z) = false$',r'\1',text)
    text=re.sub(r'(?m)^(\.field [^\n]+:I) = 0x0$',r'\1',text)
    return text

def verify_decoded(before,after):
    from pathlib import Path
    before,after=Path(before),Path(after);changes=[];encodings=[];count=0
    for source in before.rglob('*.smali'):
        rel=source.relative_to(before);target=after/rel
        if not target.exists():raise ValueError('Missing original class '+str(rel))
        old,new=source.read_text(),target.read_text();count+=1
        if str(rel)=='com/android/systemui/blur/domain/interactor/WindowManagerScreenShotProvider.smali':
            if normalize_smali(new)!=normalize_smali(patch_provider(old)):raise ValueError('Capture provider has unexpected changes')
            changes.append(str(rel))
        elif old!=new:
            if normalize_smali(old)!=normalize_smali(new):raise ValueError('Unrelated behavior changed: '+str(rel))
            encodings.append(str(rel))
    added=[str(p.relative_to(after)) for p in after.rglob('*.smali') if not (before/p.relative_to(after)).exists()]
    if not added or any(not x.startswith('m30s/') for x in added):raise ValueError('Unexpected added classes')
    return {'original_class_count':count,'changed_behavior':changes,'encoding_only_differences':encodings,'added_helper_classes':added}

if __name__=='__main__':main()
