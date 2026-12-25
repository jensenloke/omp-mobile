set -eo pipefail
source candidate/usb.sh
until [ -s candidate/jointrole2/tuned.onnx ];do sleep 3;done
sleep 2
command ssh dgx-spark 'cd ~/omp-candidate-v1; sha256sum */{encoder.safetensors,run.json,net.bin}' >candidate/spark.sha256
(cd candidate && shasum -a256 -c spark.sha256)
source candidate/freeze.sh
echo uploaded
