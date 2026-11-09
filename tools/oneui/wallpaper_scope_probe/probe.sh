#!/system/bin/sh
set -eu
root=/data/local/tmp/pam-object-scope-probe-20261109
CLASSPATH="$root/classes.dex" app_process /system/bin PamPathProbe /system/lib64/libobjectcapture_jni.arcsoft.so
CLASSPATH="$root/classes.dex" app_process /system/bin PamPathProbe /system/lib64/libobjectcapture.arcsoft.so
sha256sum /system/lib64/libobjectcapture.arcsoft.so /system/lib64/libmpbase.so /system/lib64/libandroid_runtime.so /system/lib64/libstagefright.so
