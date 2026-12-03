// 棘轮式旋钮滚动（速度门控位置控制 + 去程/回程状态机）。无基准、无积分，不会自己滚。
// 输入：每个陀螺样本的拧转增量 step(°)、dt(用 sensor_us 差，不能用到达时间；dt<=0 跳过)
struct RatchetScroll {
  let K=8.0, W0=100.0, W1=300.0          // px/°；速度门控 100→300°/s 线性开到全量
  let ON=60.0, MINANG=10.0, FORGET=3.0   // 笔判定速度、最小笔角、多久不动忘掉方向
  let REV_ABS=250.0, REV_AFTER_RET=1.5, REV_AFTER_GO=1.3
  enum Role { case go, ret, cand }
  var wf=0.0, D=0, prevRole:Role?=nil, prevPk=0.0, goPk=0.0
  var cur=0, ang=0.0, pk=0.0, role:Role = .go, quiet=0.0
  mutating func reset(){ self = RatchetScroll() }           // 进/出滚动模式时调用
  mutating func feed(step:Double, dt:Double, frozen:Bool) -> Double {   // frozen=敲击冻结窗
    guard dt>0 else { return 0 }
    wf += (1-exp(-dt/0.03))*(step/dt - wf)                 // 角速度低通 30ms
    let sg = abs(wf)>ON ? (wf>0 ? 1:-1) : 0
    quiet = sg==0 ? quiet+dt : 0
    if quiet>FORGET { D=0; prevRole=nil }
    if sg != cur {                                           // 一笔结束/开始
      if cur != 0 && abs(ang)>=MINANG {
        prevRole = (role == .cand) ? .ret : role; prevPk = pk
        if role == .go { goPk = pk }
      }
      cur=sg; ang=0; pk=0
      if sg != 0 {
        if D==0 || sg==D { role = .go }
        else if prevRole == .ret { role = .cand }            // 逆D连续第二笔：可能是反向
        else { role = .ret }                                 // 紧跟去程的逆向笔：回程
      }
    }
    guard cur != 0 else { return 0 }
    ang += step; pk = max(pk, abs(wf))
    if role == .cand && abs(wf) >= max(REV_ABS, REV_AFTER_RET*prevPk) { role = .go }
    if role == .ret  && abs(wf) >= max(REV_ABS, REV_AFTER_GO*goPk)   { role = .go }
    guard role == .go else { return 0 }
    if abs(ang)>=MINANG && pk>=0.6*W1 { D=cur }               // 只有够快够大的笔才定方向
    if frozen || step*Double(cur) <= 0 { return 0 }
    let g = min(1, max(0, (abs(wf)-W0)/(W1-W0)))
    return K*step*g                                          // 本帧像素（正负=方向，按需乘-1）
  }
}
