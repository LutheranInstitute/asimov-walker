import json,math,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
IDLE={"left_elbow_joint":0.22,"right_elbow_joint":-0.22,"left_shoulder_roll_joint":-0.06,"right_shoulder_roll_joint":0.06}
def P(**k):
    d=dict(IDLE); d.update(k); return d
J=[]
N=10
for i in range(N):
    ph=i/N; s=math.sin(2*math.pi*ph); c=math.cos(2*math.pi*ph)
    fL=0.42*s; fR=-0.42*s
    bL=0.12+0.95*max(0,c)**1.3; bR=0.12+0.95*max(0,-c)**1.3
    pose={"left_hip_pitch_joint":-fL,"right_hip_pitch_joint":fR,
          "left_knee_joint":bL,"right_knee_joint":-bR,
          "left_ankle_pitch_joint":max(-.35,min(.35,fL-bL)),"right_ankle_pitch_joint":-max(-.35,min(.35,fR-bR)),
          "left_shoulder_pitch_joint":-0.85*fR,"right_shoulder_pitch_joint":0.85*fL,
          "left_elbow_joint":0.4,"right_elbow_joint":-0.4,"neck_pitch_joint":0.06}
    J.append([f"walk{i}",pose,90,6])
# idle front (breathing)
J.append(["idle0",P(),0,6])
J.append(["idle1",P(neck_pitch_joint=0.05,left_shoulder_roll_joint=-0.1,right_shoulder_roll_joint=0.1,left_elbow_joint=0.3,right_elbow_joint=-0.3),0,6])
J.append(["idle2",P(neck_pitch_joint=-0.04,neck_yaw_joint=0.12),0,6])
# turn (3/4)
J.append(["turn0",P(),60,6]); J.append(["turn1",P(),30,6])
# point (forward = to the right in the image; mirror for left)
J.append(["point_up",P(right_shoulder_pitch_joint=2.35,right_elbow_joint=0,neck_pitch_joint=-0.3),70,6])
J.append(["point_fwd",P(right_shoulder_pitch_joint=1.6,right_elbow_joint=0,neck_pitch_joint=0.0),70,6])
J.append(["point_down",P(right_shoulder_pitch_joint=0.8,right_elbow_joint=0,neck_pitch_joint=0.35),70,6])
# wave (front-ish)
UP=dict(right_shoulder_pitch_joint=0.1,right_shoulder_roll_joint=1.4,right_shoulder_yaw_joint=1.5)
for i,(e,y) in enumerate([(-1.2,1.4),(-1.6,1.5),(-2.0,1.6),(-1.6,1.5)]):
    d=P(**UP); d["right_elbow_joint"]=e; d["right_shoulder_yaw_joint"]=y; d["neck_yaw_joint"]=0.1
    J.append([f"wave{i}",d,15,6])
# nod
J.append(["nod0",P(neck_pitch_joint=0.32),15,6]); J.append(["nod1",P(neck_pitch_joint=-0.12),15,6])
json.dump(J,open("jobs.json","w")); print(len(J))
