#!/bin/bash
# #63: build ExecuTorch v1.5.1 + the Qualcomm (QNN) python adaptor inside an arm64 Linux container, QAIRT 2.42 host libs.
# The SDK ships aarch64-ubuntu-gcc9.4 host libraries; ExecuTorch looks for lib/x86_64-linux-clang, so a private copy of
# the SDK's lib folder maps that name to the arm64 libraries (the downloaded SDK itself is not changed).
set -ex
export QNN_SDK_ROOT=/work/qnn_sdk
if [ ! -d $QNN_SDK_ROOT ]; then
  mkdir -p $QNN_SDK_ROOT
  for d in /qairt/*; do ln -s $d $QNN_SDK_ROOT/; done
  rm $QNN_SDK_ROOT/lib; mkdir $QNN_SDK_ROOT/lib
  for d in /qairt/lib/*; do ln -s $d $QNN_SDK_ROOT/lib/; done
  rm $QNN_SDK_ROOT/lib/x86_64-linux-clang; ln -s /qairt/lib/aarch64-ubuntu-gcc9.4 $QNN_SDK_ROOT/lib/x86_64-linux-clang
fi
apt-get update -qq && apt-get install -y -qq build-essential cmake ninja-build git python3-dev python3-venv libc++-dev > /dev/null
[ -d /work/venv ] || python3 -m venv /work/venv
. /work/venv/bin/activate
cd /src/executorch
pip install -q --upgrade pip
[ -e /work/req_done ] || { ./install_requirements.sh > /work/install_requirements.log 2>&1 && touch /work/req_done; }
# KleidiAI off: GCC 12 internal compiler error in kleidiai (not needed for the QNN backend)
CMAKE_BUILD_PARALLEL_LEVEL=3 CMAKE_ARGS="-DEXECUTORCH_BUILD_QNN=ON -DQNN_SDK_ROOT=$QNN_SDK_ROOT -DEXECUTORCH_XNNPACK_ENABLE_KLEIDI=OFF" pip install -q . --no-build-isolation > /work/pip_install.log 2>&1
export LD_LIBRARY_PATH=$QNN_SDK_ROOT/lib/x86_64-linux-clang:$LD_LIBRARY_PATH
./backends/qualcomm/scripts/build.sh --skip_aarch64 --release > /work/qnn_build.log 2>&1
python -c "import executorch, executorch.backends.qualcomm; print('executorch ok')"
echo BUILD_DONE
