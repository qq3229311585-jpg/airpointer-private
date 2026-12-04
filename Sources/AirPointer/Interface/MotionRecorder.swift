// Copyright (c) 2026 qq3229311585-jpg (https://github.com/qq3229311585-jpg). SPDX-License-Identifier: GPL-3.0-or-later — keep this notice when reusing.
import AppKit

// 动作录制（2026-12-04 用户要求）：开始/结束录一段原始运动数据，填上动作名称和说明，导出到共享文件夹给 Claude 分析。
// 打开窗口或点“开始录制”时，如果还没连上耳机会自动连接。窗口开着时盒子不控制光标、敲击也不点击（用户要求用 Mac 自己的触控板/鼠标点按钮），
// 运动数据照常进来并录制；关窗后恢复指向。
// 导出内容：motion-rows.csv（与会话记录同格式）、info.json（名称、说明、起止时间、行数）、当时的握持校准和敲击方向、会话日志。
final class MotionRecorderWindow:NSObject,NSWindowDelegate {
    static let exportRoot=FileManager.default.homeDirectoryForCurrentUser
        .appendingPathComponent("Documents/资料/AI产出/AI-Shared/airpointer-录制",isDirectory:true)
    private let panel:NSPanel
    private let nameField=NSTextField(),noteField=NSTextField()
    private let stateLabel=NSTextField(labelWithString:""),recordLabel=NSTextField(labelWithString:"")
    private let recordButton=NSButton(title:"开始录制",target:nil,action:nil)
    private let session:()->ClosedCaseSession?,connect:()->Void
    private var file:FileHandle?,folder:URL?,startedAt:Date?,startUptime=0.0
    private var recordedRows=0,arrivedRows=0,rateRows=0,rateSince=ProcessInfo.processInfo.systemUptime,rate=0.0
    private var timer:Timer?,lastExport:URL?,pausedByRecorder=false

    init(session:@escaping()->ClosedCaseSession?,connect:@escaping()->Void){
        self.session=session;self.connect=connect
        panel=NSPanel(contentRect:NSRect(x:0,y:0,width:480,height:230),styleMask:[.titled,.closable,.utilityWindow],backing:.buffered,defer:false)
        super.init()
        panel.title="动作录制";panel.isFloatingPanel=true;panel.hidesOnDeactivate=false;panel.delegate=self;panel.isReleasedWhenClosed=false
        let content=NSView(frame:panel.contentRect(forFrameRect:panel.frame))
        func label(_ text:String)->NSTextField{let l=NSTextField(labelWithString:text);l.alignment = .right;return l}
        nameField.placeholderString="例如：快速往下挥、敲背面两下、躺着指向"
        noteField.placeholderString="补充说明（可不填）：姿势、手法、哪里不对劲"
        recordButton.target=self;recordButton.action=#selector(toggle);recordButton.bezelStyle = .rounded;recordButton.keyEquivalent="\r"
        let open=NSButton(title:"打开导出文件夹",target:self,action:#selector(openFolder));open.bezelStyle = .rounded
        stateLabel.textColor = .secondaryLabelColor;recordLabel.font = .monospacedDigitSystemFont(ofSize:13,weight:.medium)
        let grid=NSGridView(views:[[label("动作名称"),nameField],[label("说明"),noteField],[label("耳机"),stateLabel],[label("录制"),recordLabel]])
        grid.column(at:0).width=64;grid.rowSpacing=10;grid.columnSpacing=10
        let buttons=NSStackView(views:[open,NSView(),recordButton]);buttons.orientation = .horizontal
        let stack=NSStackView(views:[grid,buttons]);stack.orientation = .vertical;stack.alignment = .leading;stack.spacing=16
        stack.edgeInsets=NSEdgeInsets(top:18,left:18,bottom:18,right:18);stack.translatesAutoresizingMaskIntoConstraints=false
        content.addSubview(stack)
        NSLayoutConstraint.activate([stack.leadingAnchor.constraint(equalTo:content.leadingAnchor),stack.trailingAnchor.constraint(equalTo:content.trailingAnchor),
            stack.topAnchor.constraint(equalTo:content.topAnchor),buttons.widthAnchor.constraint(equalTo:grid.widthAnchor),
            nameField.widthAnchor.constraint(equalToConstant:350)])
        panel.contentView=content
        ClosedCaseSession.rowSink={[weak self] data in self?.received(data)}
        refresh()
    }

    func show(){
        panel.center();panel.makeKeyAndOrderFront(nil);NSApp.activate()
        ensureConnected()
        timer?.invalidate();timer=Timer.scheduledTimer(withTimeInterval:0.2,repeats:true){[weak self] _ in self?.refresh()}
        refresh()
    }
    func windowWillClose(_ notification:Notification){
        if file != nil{stop()}
        timer?.invalidate();timer=nil
        if pausedByRecorder,let session=session(),session.stage == .ready{session.resumeCursor()}
        pausedByRecorder=false
    }

    private func ensureConnected(){if session()?.isActive != true{connect()}}

    // 运动数据原样到达时调用（读取线程即主线程）。
    private func received(_ data:Data){
        let lines=data.reduce(0){$0+($1==10 ? 1:0)}
        arrivedRows+=lines;rateRows+=lines
        if let file{try? file.write(contentsOf:data);recordedRows+=lines}
    }

    @objc private func toggle(){file==nil ? start():stop()}

    private func start(){
        ensureConnected()
        let stamp=DateFormatter();stamp.dateFormat="yyyyMMdd-HHmmss"
        let name=nameField.stringValue.trimmingCharacters(in:.whitespacesAndNewlines)
        let safe=String((name.isEmpty ? "未命名":name).map{"/:\\\n".contains($0) ? "-":$0}.prefix(40))
        let target=Self.exportRoot.appendingPathComponent("\(stamp.string(from:Date()))_\(safe)",isDirectory:true)
        do{
            try FileManager.default.createDirectory(at:target,withIntermediateDirectories:true)
            let path=target.appendingPathComponent("motion-rows.csv")
            FileManager.default.createFile(atPath:path.path,contents:nil)
            file=try FileHandle(forWritingTo:path)
        }catch{recordLabel.stringValue="无法创建导出文件夹：\(error.localizedDescription)";return}
        folder=target;startedAt=Date();startUptime=ProcessInfo.processInfo.systemUptime;recordedRows=0
        NSSound(named:"Glass")?.play()
        refresh()
    }

    private func stop(){
        guard let file,let folder,let startedAt else{return}
        try? file.close();self.file=nil
        let end=Date(),fm=FileManager.default
        let support=FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/AirPointer",isDirectory:true)
        for name in ["closed-case-grip.json","closed-case-sensor-calibration.json"]{
            try? fm.copyItem(at:support.appendingPathComponent(name),to:folder.appendingPathComponent(name))
        }
        if let sessionFolder=ClosedCaseSession.currentFolder{
            try? fm.copyItem(at:sessionFolder.appendingPathComponent("native.log"),to:folder.appendingPathComponent("native.log"))
        }
        let iso=ISO8601DateFormatter()
        let info:[String:Any]=[
            "动作名称":nameField.stringValue,"说明":noteField.stringValue,
            "开始":iso.string(from:startedAt),"结束":iso.string(from:end),"时长秒":String(format:"%.1f",end.timeIntervalSince(startedAt)),
            "开始uptime":startUptime,"结束uptime":ProcessInfo.processInfo.systemUptime,"行数":recordedRows,
            "会话":ClosedCaseSession.currentFolder?.lastPathComponent ?? "","连接状态":stateLabel.stringValue,
            "敲击方向":UserDefaults.standard.array(forKey:"tapDirection") ?? [],
            "列说明":"motion-rows.csv: seq,service(11加速度g/12陀螺°/s,普通款已重映射),sensor_us,host_uptime,x,y,z(单位1e-5)"]
        if let json=try? JSONSerialization.data(withJSONObject:info,options:[.prettyPrinted,.sortedKeys]){
            try? json.write(to:folder.appendingPathComponent("info.json"))
        }
        lastExport=folder;self.startedAt=nil
        NSSound(named:"Bottle")?.play()
        NSWorkspace.shared.activateFileViewerSelecting([folder])
        refresh()
    }

    @objc private func openFolder(){
        try? FileManager.default.createDirectory(at:Self.exportRoot,withIntermediateDirectories:true)
        NSWorkspace.shared.activateFileViewerSelecting([lastExport ?? Self.exportRoot])
    }

    private func refresh(){
        let now=ProcessInfo.processInfo.systemUptime
        if now-rateSince>=1{rate=Double(rateRows)/(now-rateSince);rateRows=0;rateSince=now}
        // 窗口开着时不让盒子控制光标。
        if panel.isVisible,let current=session(),current.stage == .pointing{current.pause("动作录制中");pausedByRecorder=true}
        let stage=session()?.stage ?? .off
        let words:String
        switch stage{
        case .off:words="未连接（正在尝试连接…打开盒盖再合上）"
        case .openLid:words="请打开盒盖"
        case .connecting:words="连接中…"
        case .closeLid:words="请合上盒盖"
        case .settling,.holding:words="请拿稳盒子"
        case .calibrating:words="需要校准"
        case .ready:words="已连接（盒子暂不控制光标）"
        case .pointing:words="已连接"
        }
        stateLabel.stringValue=words+(rate>1 ? String(format:"，数据 %.0f 行/秒",rate):"，暂无数据")
        if file != nil,let startedAt{
            recordLabel.stringValue=String(format:"● 录制中 %.1f 秒，%d 行",Date().timeIntervalSince(startedAt),recordedRows)
            recordLabel.textColor = .systemRed;recordButton.title="结束并导出"
        }else{
            recordLabel.stringValue=lastExport.map{"已导出：\($0.lastPathComponent)"} ?? "未录制"
            recordLabel.textColor = .labelColor;recordButton.title="开始录制"
        }
    }
}
