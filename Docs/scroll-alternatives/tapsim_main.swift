import Foundation
let path=CommandLine.arguments[1],t0=Double(CommandLine.arguments[2])!
ClosedCaseTapDetector.standardProfile=true
var d=ClosedCaseTapDetector();d.direction=SIMD3(Double(CommandLine.arguments[3])!,Double(CommandLine.arguments[4])!,Double(CommandLine.arguments[5])!)
let text=try! String(contentsOfFile:path,encoding:.utf8)
var rows:[[Double]]=[];var hostOf:[Double:Double]=[:]
for line in text.split(separator:"\n"){let r=line.split(separator:",").compactMap{Double($0)};if r.count==7{rows.append(r)}}
var i=0
while i<rows.count{
  let batch=Array(rows[i..<min(rows.count,i+8)]);i+=8
  let host=batch.last![3]-t0
  for e in d.feed(batch){
    switch e{case .tap(let s,let j,_):print(String(format:"%7.2f 正面点击 jolt %.2f",host,j))
    case .backTap:print(String(format:"%7.2f 背面",host))
    case .release:break}
  }
}
