import AppKit
import ScreenCaptureKit
import AVFoundation
import ApplicationServices

func fail(_ s:String)->Never { FileHandle.standardError.write(Data((s+"\n").utf8)); exit(1) }
func attr(_ e:AXUIElement,_ key:String)->CFTypeRef? {
 var v:CFTypeRef?
 guard AXUIElementCopyAttributeValue(e,key as CFString,&v) == .success else{return nil}
 return v
}
func element(_ pid:pid_t,_ point:CGPoint,_ isField:Bool,_ output:Bool=false)->AXUIElement {
 var result:AXUIElement?
 guard AXUIElementCopyElementAtPosition(AXUIElementCreateApplication(pid),Float(point.x),Float(point.y),&result) == .success,var e=result else {fail("Cannot locate the taught control. Check Accessibility permissions.")}
 for _ in 0..<5 {
   let role=attr(e,"AXRole") as? String ?? ""
   if output ? ["AXStaticText","AXTextArea","AXTextField"].contains(role) : (isField ? ["AXTextField","AXTextArea","AXComboBox"].contains(role) : role=="AXButton") {
     if (attr(e,"AXSubrole") as? String)=="AXSecureTextField" {fail("Secure fields are unsupported.")}
     return e
   }
   guard let parent=attr(e,"AXParent") else{break}
   e=parent as! AXUIElement
 }
 fail("Unsupported control. Choose a standard editable field or Play button.")
}
final class Monitor:NSObject,SCStreamOutput,SCRecordingOutputDelegate {
 var started=false,done=false,heard=false
 var last=0.0
 func recordingOutputDidStartRecording(_ output:SCRecordingOutput){started=true}
 func recordingOutputDidFinishRecording(_ output:SCRecordingOutput){done=true}
 func recordingOutput(_ output:SCRecordingOutput,didFailWithError error:Error){fail("Recording failed. Check permissions and storage.")}
 func stream(_ stream:SCStream,didOutputSampleBuffer b:CMSampleBuffer,of type:SCStreamOutputType){
  guard type == .audio, let block=b.dataBuffer,let desc=b.formatDescription,let fmt=CMAudioFormatDescriptionGetStreamBasicDescription(desc),fmt.pointee.mFormatFlags & kAudioFormatFlagIsFloat != 0,fmt.pointee.mBitsPerChannel==32 else{return}
  let count=CMBlockBufferGetDataLength(block)
  var values=[Float](repeating:0,count:count/4)
  guard count>0,count%4==0,values.withUnsafeMutableBytes({CMBlockBufferCopyDataBytes(block,atOffset:0,dataLength:count,destination:$0.baseAddress!)})==0 else{return}
  if values.contains(where:{abs($0)>0.003}){last=ProcessInfo.processInfo.systemUptime;heard=true}
 }
}
@main struct Native {
 @MainActor static func main() async throws {
  let args=CommandLine.arguments
  if args.count<2 {fail("Select a target.")}
  if args[1]=="list" {
   for app in NSWorkspace.shared.runningApplications where app.activationPolicy == .regular {
    if let id=app.bundleIdentifier,let name=app.localizedName,!id.contains("phraserecorder"),id != "org.python.python" {print("\(name)\t\(id)")}
   };return
  }
  if args[1]=="probe" {print("Window-only recording helper ready");return}
  guard args.count>=3,let app=NSRunningApplication.runningApplications(withBundleIdentifier:args[2]).first else{fail("Open the selected application first.")}
  guard AXIsProcessTrusted(),CGPreflightScreenCaptureAccess() else{
    if args[1]=="teach" || args[1]=="discover" {
     _=AXIsProcessTrustedWithOptions(["AXTrustedCheckOptionPrompt":true] as CFDictionary)
     _=CGRequestScreenCaptureAccess()
    }
    fail("In System Settings → Privacy & Security, allow Accessibility and Screen & System Audio Recording for the recorder or helper shown by macOS. Quit and reopen. No microphone permission is needed.")
  }
  let content=try await SCShareableContent.excludingDesktopWindows(true,onScreenWindowsOnly:true)
  let windows=content.windows.filter{$0.owningApplication?.processID==app.processIdentifier && $0.windowLayer==0 && $0.frame.width>120 && $0.frame.height>100}
  guard windows.count==1,let win=windows.first else{fail("Keep exactly one visible target window. Close extra windows and dialogs, then retry.")}
  let rect=win.frame
  app.activate(options:[])
  if args[1]=="discover" {
   let ax=AXUIElementCreateApplication(app.processIdentifier)
   guard let value=attr(ax,"AXFocusedWindow") else{return}
   var queue=[value as! AXUIElement],fields=[String](),buttons=[String]()
   var visited=0
   while !queue.isEmpty && visited<350 {
    let e=queue.removeFirst();visited+=1
    if let children=attr(e,"AXChildren") as? [AXUIElement]{queue.append(contentsOf:children)}
    let role=attr(e,"AXRole") as? String ?? ""
    let label=["AXDescription","AXTitle","AXHelp","AXIdentifier"].compactMap{attr(e,$0) as? String}.joined(separator:" ").lowercased()
    let field=["AXTextField","AXTextArea"].contains(role) && (attr(e,"AXSubrole") as? String) != "AXSecureTextField" && !label.contains("search")
    let button=role=="AXButton" && ["play","listen","read aloud","speak"].contains(where:{label.contains($0)}) && !["source","original","input","stop"].contains(where:{label.contains($0)})
    guard field || button,let pos=attr(e,"AXPosition"),let size=attr(e,"AXSize") else{continue}
    var origin=CGPoint.zero,dim=CGSize.zero
    guard AXValueGetValue(pos as! AXValue,.cgPoint,&origin),AXValueGetValue(size as! AXValue,.cgSize,&dim) else{continue}
    let mid=CGPoint(x:origin.x+dim.width/2,y:origin.y+dim.height/2)
    guard rect.contains(mid) else{continue}
    let coordinates="\(mid.x-rect.minX) \(mid.y-rect.minY) \(rect.width) \(rect.height)"
    if field{fields.append(coordinates)}else{buttons.append(coordinates)}
   }
   if queue.isEmpty && fields.count==1 && buttons.count==1{print(fields[0]);print(buttons[0])}
   return
  }
  if args[1]=="teach" {
   try await Task.sleep(for:.seconds(5))
   guard let point=CGEvent(source:nil)?.location,rect.contains(point),app.isActive else {fail("Keep the pointer inside the selected app.")}
   _=element(app.processIdentifier,point,args[3]=="field",args[3]=="displayed output text")
   print("\(point.x-rect.minX) \(point.y-rect.minY) \(rect.width) \(rect.height)");return
  }
  guard args[1]=="record",args.count==7 else{fail("Invalid recording request.")}
  func locate(_ raw:String,_ field:Bool,_ output:Bool=false)->AXUIElement {
   let v=raw.split(separator:" ").compactMap{Double($0)}
   guard v.count==4,v[2]==rect.width,v[3]==rect.height else{fail("Window size changed. Teach controls again.")}
   let point=CGPoint(x:rect.minX+v[0],y:rect.minY+v[1])
   guard rect.contains(point) else{fail("Control outside the target window.")}
   return element(app.processIdentifier,point,field,output)
  }
  let text=String(decoding:FileHandle.standardInput.readDataToEndOfFile(),as:UTF8.self)
  func readOutput()->String { (attr(locate(args[5],false,true),"AXValue") as? String) ?? "" }
  let before=readOutput()
  let entry=locate(args[3],true)
  guard AXUIElementSetAttributeValue(entry,"AXValue" as CFString,text as CFString) == .success else{fail("This app does not support accessible text entry.")}
  try await Task.sleep(for:.seconds(2))
  guard attr(entry,"AXValue") as? String == text else{fail("Could not verify phrase entry.")}
  var visible=""
  for _ in 0..<40 {
   let candidate=readOutput()
   if candidate != before && !candidate.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty {
     try await Task.sleep(for:.seconds(1))
     if readOutput()==candidate {visible=candidate;break}
   }
   try await Task.sleep(for:.milliseconds(300))
  }
  guard !visible.isEmpty else{fail("Output missing or unchanged. Check the taught output text.")}
  let button=locate(args[4],false)
  let filter=SCContentFilter(desktopIndependentWindow:win)
  let cfg=SCStreamConfiguration()
  cfg.width=Int(rect.width)*2;cfg.height=Int(rect.height)*2
  cfg.capturesAudio=true;cfg.captureMicrophone=false;cfg.showsCursor=false
  cfg.minimumFrameInterval=CMTime(value:1,timescale:30)
  let stream=SCStream(filter:filter,configuration:cfg,delegate:nil)
  let monitor=Monitor()
  try stream.addStreamOutput(monitor,type:.audio,sampleHandlerQueue:.main)
  let config=SCRecordingOutputConfiguration()
  config.outputURL=URL(fileURLWithPath:args[6])
  let output=SCRecordingOutput(configuration:config,delegate:monitor)
  try stream.addRecordingOutput(output)
  try await stream.startCapture()
  for _ in 0..<100 where !monitor.started {try await Task.sleep(for:.milliseconds(100))}
  try await Task.sleep(for:.milliseconds(500))
  guard monitor.started,!monitor.heard,app.isActive,CFEqual(button,locate(args[4],false)),AXUIElementPerformAction(button,"AXPress" as CFString) == .success else{fail("Recording not ready, unexpected sound, or Play unavailable.")}
  let start=ProcessInfo.processInfo.systemUptime
  while true {
   try await Task.sleep(for:.milliseconds(100))
   let now=ProcessInfo.processInfo.systemUptime
   if now-start>120 || (!monitor.heard && now-start>15){fail("No usable app audio or playback timed out.")}
   if monitor.heard && now-monitor.last>4 {break}
  }
  try await stream.stopCapture()
  for _ in 0..<100 where !monitor.done {try await Task.sleep(for:.milliseconds(100))}
  if !monitor.done {fail("Recording did not finalize.")}
  guard readOutput()==visible else{fail("Output changed during recording.")}
  print(Data(visible.utf8).base64EncodedString())
 }
}
