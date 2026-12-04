// Copyright (c) 2026 qq3229311585-jpg (https://github.com/qq3229311585-jpg). SPDX-License-Identifier: GPL-3.0-or-later — keep this notice when reusing.
import Foundation
import CoreGraphics
import simd

// 桌面模式（2026-12-04 第二版，“推一下、停一下”）：盒子平放在桌上像鼠标一样推。
// 第一版在实际使用中乱飘：连续推时等不到静止，停下时“残余速度×时长/2”的回溯修正一次甩出几十万像素；
// 陀螺水平转动路程累计 8° 就判抬起，推得晃时一次会话误判 40 次左右。（Opus 用两次实际会话回放查出，Docs/desk-mode/README.md）
// 这一版（Opus 设计，录制回放验证）：
// - 推的过程中光标不动；停下（静止）那一刻用零速归零 + 线性去漂移算出这一推的位移，在 100 ms 内平滑移过去。
// - 推了 1 秒还没停的整段丢掉：连续推只会“不动”，不会“飞”。只靠 IMU 无法像真鼠标那样连续跟随（测不到匀速移动）。
// - 推的过程中用陀螺同时转动重力和桌面两个方向，扣掉重力后投影到桌面。
// - 抬起只认绝对证据：重力方向偏离超过 12°、竖直速度超过 0.15 m/s、或 |a| < 0.75 g；抬起前稍停的那一推仍会算上。
// - 盒子平放在桌上时永远不回空中模式；抬起后朝向偏离平放超过 25° 持续 0.3 秒才回空中。
struct ClosedCaseDeskTracker {
    enum Mode:String{case air,desk,lifted}
    static var enabled:Bool{UserDefaults.standard.object(forKey:"deskMode") as? Bool ?? false}  // 12-04 暂停：默认关闭，只用空中模式
    // 录制时盒子平放的重力方向（盒子坐标）。换一面朝上放时需要重新录。
    static let deskGravity:SIMD3<Double>=normalize(SIMD3(0.92,-0.005,0.39))
    // 桌面上“往右推”“往后拉（屏幕往下）”在盒子坐标里的方向：右 = 平面角 -75°；前推 = +12°，屏幕往下取 -165°。
    // 前后这条轴的方向还有一点不确定（顺时针画圈支持现在这样）；如果用起来上下反了，把 -165 改成 +12。
    static let (right0,down0):(SIMD3<Double>,SIMD3<Double>)={
        let g=deskGravity,e1=normalize(cross(g,SIMD3(0,1,0))),e2=cross(g,e1)
        func at(_ deg:Double)->SIMD3<Double>{let r=deg * .pi/180;return cos(r)*e1+sin(r)*e2}
        return (at(-75),at(-165))
    }()
    // 像素/真实厘米（算出的距离偏小约 40%，这里补回：150/0.6）。
    static var pixelsPerCentimeter=250.0
    static let maximumStroke=1.0,minimumCentimeters=0.6,animationSteps=20

    private(set) var mode=Mode.air
    private var changes:[String]=[]
    private var pending=CGVector.zero,animation:[CGVector]=[]
    private var hist:[SIMD3<Double>]=[]
    private var w=SIMD3<Double>(0,0,0),previous:Double?
    private var gref:SIMD3<Double>?,offTime=0.0
    // 一推的状态
    private var inStroke=false,strokeTime=0.0,p=SIMD2<Double>(0,0),v=SIMD2<Double>(0,0),vz=0.0
    private var strokeHistory:[(t:Double,p:SIMD2<Double>,v:SIMD2<Double>)]=[]
    private var gb=SIMD3<Double>(0,0,1),r=SIMD3<Double>(1,0,0),d=SIMD3<Double>(0,1,0)

    // 取走自上次以来的光标位移（屏幕像素，x 向右、y 向下）。
    mutating func take()->CGVector{let m=pending;pending = .zero;return m}
    mutating func takeChanges()->[String]{let c=changes;changes=[];return c}

    mutating func feed(_ rows:[[Double]]){
        for row in rows.filter({$0.count==7}).sorted(by:{$0[2]<$1[2]}){
            let t=row[2]*1e-6,x=SIMD3(row[4],row[5],row[6])*1e-5
            guard t.isFinite,x.x.isFinite,x.y.isFinite,x.z.isFinite else{continue}
            if Int(row[1])==12{w=x;continue}
            if Int(row[1])==11{step(t,x)}
        }
    }

    private func angle(_ a:SIMD3<Double>,_ b:SIMD3<Double>)->Double{
        acos(max(-1,min(1,dot(normalize(a),normalize(b)))))*180 / .pi
    }
    private func mean(_ s:ArraySlice<SIMD3<Double>>)->SIMD3<Double>{s.reduce(SIMD3<Double>(0,0,0),+)/Double(max(1,s.count))}
    private func spread(_ s:ArraySlice<SIMD3<Double>>)->Double{
        let m=mean(s);return (s.reduce(0.0){$0+length_squared($1-m)}/Double(max(1,s.count))).squareRoot()
    }
    private mutating func set(_ m:Mode,_ t:Double){mode=m;changes.append(String(format:"desk: %@ at %.2f",m.rawValue,t))}
    private mutating func resetStroke(){
        inStroke=false;strokeTime=0;strokeHistory=[];p = .zero;v = .zero;vz=0
        if let gref{gb=gref;r=Self.right0;d=Self.down0}
    }
    private mutating func emit(_ cm:SIMD2<Double>,_ t:Double){
        guard length(cm)>=Self.minimumCentimeters else{return}
        let px=cm*Self.pixelsPerCentimeter/Double(Self.animationSteps)
        animation+=Array(repeating:CGVector(dx:px.x,dy:px.y),count:Self.animationSteps)
        changes.append(String(format:"desk: stroke at %.2f (%+.0f,%+.0f)px",t,cm.x*Self.pixelsPerCentimeter,cm.y*Self.pixelsPerCentimeter))
    }

    private mutating func step(_ t:Double,_ x:SIMD3<Double>){
        let dt=previous.map{min(0.02,max(0,t-$0))} ?? 0;previous=t
        hist.append(x);if hist.count>70{hist.removeFirst(hist.count-70)}
        let recent=hist.suffix(15),quiet=hist.count>=15 && spread(recent)<0.015 && length(w)<8
        // 平滑动画：每个加速度样本吐出一份（约 200 Hz，20 份 = 100 ms）。
        if !animation.isEmpty{let a=animation.removeFirst();pending.dx+=a.dx;pending.dy+=a.dy}

        guard Self.enabled else{if mode != .air{set(.air,t);animation=[]};return}
        if mode != .desk{
            let m8=mean(hist.suffix(8))
            if mode == .lifted,let gref{
                if angle(m8,gref)<6 && quiet{set(.desk,t);resetStroke()}
                else{
                    offTime=angle(m8,Self.deskGravity)>25 ? offTime+dt:0
                    if offTime>0.3{set(.air,t)}
                }
            }else if mode == .air,hist.count>=70,angle(mean(hist[...]),Self.deskGravity)<10,spread(hist[...])<0.006{
                gref=mean(hist[...]);set(.desk,t);resetStroke()
            }
            return
        }
        guard let reference=gref else{set(.air,t);return}
        if quiet{
            // 停下：速度应为 0，按残余速度线性去漂移：真实位移 = p - v·T/2。
            if inStroke,strokeTime<=Self.maximumStroke{emit((p-v*strokeTime/2)*100,t)}
            gref=reference+(x-reference)*min(1,dt/0.3);resetStroke();return
        }
        inStroke=true
        let wr=w * .pi/180
        gb+=cross(gb,wr)*dt;r+=cross(r,wr)*dt;d+=cross(d,wr)*dt
        gb*=length(reference)/max(1e-9,length(gb));r=normalize(r);d=normalize(d)
        let lin=(x-gb)*9.81,gu=normalize(gb)
        strokeTime+=dt
        v+=SIMD2(dot(lin,r),dot(lin,d))*dt;p+=v*dt;vz+=dot(lin,gu)*dt
        strokeHistory.append((strokeTime,p,v))
        let an=length(mean(hist.suffix(10)))
        if angle(gb,reference)>12 || abs(vz)>0.15 || an<0.75{
            // 推完直接抬起：在抬起前 0.05~0.4 秒里找水平速度最小的时刻当作“停下”。
            if strokeTime<=Self.maximumStroke+0.4,
               let k=strokeHistory.filter({$0.t>=strokeTime-0.4 && $0.t<=strokeTime-0.05 && $0.t<=Self.maximumStroke}).min(by:{length($0.v)<length($1.v)}),
               length(k.v)<0.08{
                emit((k.p-k.v*k.t/2)*100,t)
            }
            set(.lifted,t);resetStroke()
        }
    }
}
