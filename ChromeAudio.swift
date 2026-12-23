import AppKit
import ScreenCaptureKit
import AVFoundation
func abortCapture(_ message:String)->Never {
 FileHandle.standardError.write(Data((message+"\n").utf8));exit(1)
}
final class AudioSink:NSObject,SCStreamOutput {
 let file:FileHandle
 var heard=false,first=false
 var last=0.0
 var voiced=0
 init(_ f:FileHandle){file=f}
 func stream(_ stream:SCStream,didOutputSampleBuffer b:CMSampleBuffer,of type:SCStreamOutputType){
  guard type == .audio,let block=b.dataBuffer,let desc=b.formatDescription,let fmt=CMAudioFormatDescriptionGetStreamBasicDescription(desc) else{return}
  let f=fmt.pointee
  guard f.mFormatFlags & kAudioFormatFlagIsFloat != 0,f.mBitsPerChannel==32,f.mChannelsPerFrame==1,f.mSampleRate==48000 else{abortCapture("Unexpected Mac audio format.")}
  let count=CMBlockBufferGetDataLength(block)
  var data=Data(count:count)
  guard count>0,data.withUnsafeMutableBytes({CMBlockBufferCopyDataBytes(block,atOffset:0,dataLength:count,destination:$0.baseAddress!)})==0 else{return}
  if !first{print(Date().timeIntervalSince1970-Double(count)/192000);fflush(stdout);first=true}
  do{try file.write(contentsOf:data)}catch{abortCapture("Cannot store audio.")}
  if data.withUnsafeBytes({$0.bindMemory(to:Float.self).contains(where:{abs($0)>0.003})}){
    heard=true;last=ProcessInfo.processInfo.systemUptime
    voiced+=count/4
  }
 }
}
@main struct ChromeAudio {
 @MainActor static func main() async throws {
  _ = NSApplication.shared
  let args=CommandLine.arguments
  guard args.count==3,args[1].hasPrefix("PhraseRecorder-"),args[1].count==47 else{abortCapture("Missing tab marker.")}
  guard CGPreflightScreenCaptureAccess() else{abortCapture("Allow Screen & System Audio Recording for Phrase Recorder in System Settings, then reopen.")}
  var windows=[SCWindow]()
  for _ in 0..<15 {
   let content=try await SCShareableContent.excludingDesktopWindows(true,onScreenWindowsOnly:true)
   windows=content.windows.filter{$0.owningApplication?.bundleIdentifier=="com.google.Chrome" && $0.windowLayer==0 && ($0.title ?? "").contains(args[1])}
   if windows.count==1{break}
   try await Task.sleep(for:.milliseconds(150))
  }
  guard windows.count==1 else{abortCapture("Keep the selected DeepL tab visible in a regular Chrome window.")}
  let win=windows[0]
  let cfg=SCStreamConfiguration()
  cfg.width=32;cfg.height=32;cfg.capturesAudio=true;cfg.captureMicrophone=false;cfg.channelCount=1;cfg.sampleRate=48000
  let stream=SCStream(filter:SCContentFilter(desktopIndependentWindow:win),configuration:cfg,delegate:nil)
  let sink=AudioSink(try FileHandle(forWritingTo:URL(fileURLWithPath:args[2])))
  try stream.addStreamOutput(sink,type:.audio,sampleHandlerQueue:.main)
  try await stream.startCapture()
  let start=ProcessInfo.processInfo.systemUptime
  while true {
   try await Task.sleep(for:.milliseconds(200))
   let now=ProcessInfo.processInfo.systemUptime
   let speech=sink.voiced>19200
   guard getppid() != 1,now-start<125,speech || now-start<18 else{abortCapture("No Chrome speech or playback timed out. Check the translated speaker.")}
   let infos=CGWindowListCopyWindowInfo(.optionIncludingWindow,win.windowID) as? [[String:Any]]
   guard let title=infos?.first?[kCGWindowName as String] as? String,title.contains(args[1]) else{abortCapture("DeepL tab changed. Recording discarded.")}
   if speech && now-sink.last>4{break}
  }
  try await stream.stopCapture()
  try sink.file.close()
 }
}
