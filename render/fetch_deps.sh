#!/usr/bin/env sh
# fetch_deps.sh: download the render-time dependencies (NOT committed to this repo)
#  - Asimov 1 (25-DOF) URDF + STL meshes from Menlo Research -> m/   (~49 MB, CERN-OHL-S-2.0)
#  - three.js r160 + urdf-loader 0.13.1 ES modules -> lib/
set -e
cd "$(dirname "$0")"
BASE=https://raw.githubusercontent.com/menloresearch/asimov-1/main/sim-model/asimov_1_25dof
mkdir -p m/urdf m/meshes
curl -fsSL "$BASE/urdf/asimov_1_25dof.urdf" -o m/urdf/asimov_1_25dof.urdf
for p in pelvis waist_yaw neck_yaw neck_pitch \
  left_hip_pitch left_hip_roll left_hip_yaw left_knee left_ankle_pitch left_ankle_roll \
  right_hip_pitch right_hip_roll right_hip_yaw right_knee right_ankle_pitch right_ankle_roll \
  left_shoulder_pitch left_shoulder_roll left_shoulder_yaw left_elbow left_wrist_yaw \
  right_shoulder_pitch right_shoulder_roll right_shoulder_yaw right_elbow right_wrist_yaw; do
  curl -fsSL "$BASE/meshes/${p}_link.STL" -o "m/meshes/${p}_link.STL"
done
CDN=https://cdn.jsdelivr.net/npm
mkdir -p lib/three/examples/jsm/loaders
curl -fsSL $CDN/three@0.160.0/build/three.module.js -o lib/three.module.js
for f in STLLoader ColladaLoader TGALoader; do
  curl -fsSL $CDN/three@0.160.0/examples/jsm/loaders/$f.js -o lib/three/examples/jsm/loaders/$f.js
done
cp lib/three/examples/jsm/loaders/STLLoader.js lib/STLLoader.js
curl -fsSL $CDN/urdf-loader@0.13.1/src/URDFLoader.js -o lib/URDFLoader.js
curl -fsSL $CDN/urdf-loader@0.13.1/src/URDFClasses.js -o lib/URDFClasses.js
echo "ok: m/ and lib/ ready"
