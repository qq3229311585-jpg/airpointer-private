import Foundation
let path=CommandLine.arguments[1]
var d=ClosedCaseDeskTracker()
let text=try! String(contentsOfFile:path,encoding:.utf8)
var rows:[[Double]]=[]
for l in text.split(separator:"\n"){let r=l.split(separator:",").compactMap{Double($0)};if r.count==7{rows.append(r)}}
var x=0.0,y=0.0,i=0,maxBatch=0.0,strokes=0,lifts=0,enters=0
while i<rows.count{
  let b=Array(rows[i..<min(rows.count,i+8)]);i+=8
  d.feed(b)
  for c in d.takeChanges(){if c.contains("stroke"){strokes+=1;if CommandLine.arguments.count>2{print(c)}};if c.contains("lifted"){lifts+=1};if c.contains("desk at"){enters+=1}}
  let m=d.take();x+=m.dx;y+=m.dy;maxBatch=max(maxBatch,hypot(m.dx,m.dy))
}
print(String(format:"进桌面%d 抬起%d 输出%d推 单批最大%.0fpx 终点(%+.0f,%+.0f)",enters,lifts,strokes,maxBatch,x,y))
