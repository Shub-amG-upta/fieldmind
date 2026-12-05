#!/bin/zsh
# Fetch the LiteRT NPU files for M9-S117 (or M9-S101) onto a laptop, each from its official source, each sha-checked.
# Layout = what results/nd/run_m9_s117.sh expects under $ND_LITERT_DIR (default ~/nd-litert-npu). Idempotent; deletes nothing.
#   zsh results/nd/setup_litert_s117.sh [sm8650|sm8750|both]      (the Gemma model is gated: `hf auth login` first, licence accepted)
set -u
cd "${0:A:h}/../.."
WHICH=${1:-both}; LD=${ND_LITERT_DIR:-$HOME/nd-litert-npu}; DL=$LD/downloads
mkdir -p $LD/jrunner/lib $LD/dispatch $LD/qnn250 $LD/qnn250_v79 $LD/sm8750 $DL
die() { echo "SETUP STOP: $*"; exit 1; }
s256() { shasum -a 256 $1 | cut -d' ' -f1; }
s1() { shasum -a 1 $1 | cut -d' ' -f1; }
fetch_aar() {   # url sha1 file
  [ -s $DL/$3 ] && [[ $(s1 $DL/$3) == $2 ]] && return 0
  curl -sL -m 900 -o $DL/$3 $1 || die "download $1"; [[ $(s1 $DL/$3) == $2 ]] || die "$3 sha1 differs from Maven's"; }
pull_so() {     # aar so-name dest sha256
  [ -s $3 ] && [[ $(s256 $3) == $4 ]] && return 0
  unzip -p $DL/$1 "jni/arm64-v8a/$2" > $3 2>/dev/null; [[ $(s256 $3) == $4 ]] || die "$2 from $1: sha256 differs"; }
# 1. runner (built from device/litert_jrunner/NdLiteRtNpu.java; jar in the repo)
cp device/litert_jrunner/runner.jar $LD/jrunner/runner.jar
[[ $(s256 $LD/jrunner/runner.jar) == cf23e870202200a352ade3a2c53258e93a800ad300df0ca530980f328b2bd678 ]] || die "runner.jar sha256"
# 2. JNI library: Google Maven litertlm-android 0.17.1
fetch_aar https://dl.google.com/android/maven2/com/google/ai/edge/litertlm/litertlm-android/0.17.1/litertlm-android-0.17.1.aar \
  9c8ab948b4a010ccd783dfbf82affc541246d3e6 litertlm-android-0.17.1.aar
pull_so litertlm-android-0.17.1.aar liblitertlm_jni.so $LD/jrunner/lib/liblitertlm_jni.so 44f900f3ea6c5224f3395c1548dfa7e825f4412ba3833f994c5c306831a57086
# 3. dispatch library: Google Maven litert-npu-runtime-qualcomm 2.3.2
fetch_aar https://dl.google.com/android/maven2/com/google/ai/edge/litert/litert-npu-runtime-qualcomm/2.3.2/litert-npu-runtime-qualcomm-2.3.2.aar \
  b9a431020542639b4c4ed36e164e9a42d869f066 litert-npu-runtime-qualcomm-2.3.2.aar
pull_so litert-npu-runtime-qualcomm-2.3.2.aar libLiteRtDispatch_Qualcomm.so $LD/dispatch/libLiteRtDispatch_Qualcomm.so 22e2d581555617c4a4dabc46ed74833829816e9cd13a0eea27dd4d2178049751
# 4. QNN runtime 2.50.0: Maven Central
fetch_aar https://repo1.maven.org/maven2/com/qualcomm/qti/qnn-runtime/2.50.0/qnn-runtime-2.50.0.aar d97fcc57fcdaee76dd2ddec4de2ab2b1d83667cb qnn-runtime-2.50.0.aar
typeset -A Q; Q=(libQnnHtp.so 30e2981965e687d71626c91397867da81247c639e598f49fa5d139cbb21255d0
  libQnnHtpPrepare.so 9290ee987dbc8f6924574dd23fff1f109f2f153889035af7b34e41acfdd7e0b8
  libQnnSystem.so ca9e5429c77380e1c3f5a401f00288915ec2f6cc478979bafd57c665391d432f)
for d in qnn250 qnn250_v79; do for f in ${(k)Q}; do pull_so qnn-runtime-2.50.0.aar $f $LD/$d/$f $Q[$f]; done; done
pull_so qnn-runtime-2.50.0.aar libQnnHtpV75Skel.so $LD/qnn250/libQnnHtpV75Skel.so 3e9774b74769915b4f54364f8fc25887b3439561a970dca57c9f4dc9612b38af
pull_so qnn-runtime-2.50.0.aar libQnnHtpV75Stub.so $LD/qnn250/libQnnHtpV75Stub.so eca06fdf5bba9d9a291eae6d53ca46c7432e57be6c8e0565a628f2acc353b0a1
pull_so qnn-runtime-2.50.0.aar libQnnHtpV79Skel.so $LD/qnn250_v79/libQnnHtpV79Skel.so 860c9d2e7c937c9fb8f8f18daa9a79cab6c566066a2d36f235f6c8708fdc75bd
pull_so qnn-runtime-2.50.0.aar libQnnHtpV79Stub.so $LD/qnn250_v79/libQnnHtpV79Stub.so d9f5eca67297125c572995526fc97b1c04cf6b8eb14c81eb0cef5115f58aa766
# 5. model(s): Hugging Face litert-community/Gemma3-1B-IT (gated; revision a9bd8564)
model() {   # file dest sha256
  [ -s $2 ] && [[ $(s256 $2) == $3 ]] && return 0
  env -u PYTHONPATH .venv/bin/python -c "from huggingface_hub import hf_hub_download; import sys; hf_hub_download('litert-community/Gemma3-1B-IT', sys.argv[1], revision='a9bd85643f05cdb1e5cd5af7ba4e74b0e8210ca0', local_dir=sys.argv[2])" $1 ${2:h} \
    || die "model download (log in with 'hf auth login' and accept the Gemma licence)"
  [[ $(s256 $2) == $3 ]] || die "$1 sha256 differs"; }
[[ $WHICH == sm8650 || $WHICH == both ]] && model Gemma3-1B-IT_q4_ekv1280_sm8650.litertlm $LD/Gemma3-1B-IT_q4_ekv1280_sm8650.litertlm 85d2ea5199802f913818d53897b3a304bcf983abb993393e6b1749fbdb005552
[[ $WHICH == sm8750 || $WHICH == both ]] && model Gemma3-1B-IT_q4_ekv1280_sm8750.litertlm $LD/sm8750/Gemma3-1B-IT_q4_ekv1280_sm8750.litertlm 1904ceff9591e7a140df3a672c800e8e7bee8337526484b00f69ccef4fa2d60a
echo "SETUP OK: $LD ($WHICH)"
