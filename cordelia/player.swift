// Play a WAV and say when its first sample is heard.
//
// afplay starts when it starts: tens of ms on the speakers, most of a second on
// Bluetooth headphones, and nothing says which. This plays the file from a moment
// fixed ahead of time (LEAD from now, so a Bluetooth link is up by then) and prints
// one line, "heard <ns>": how long from now until the first sample leaves the
// headphones, the output's own delay included. Exits when the last sample has been
// played, 1 if the output goes away meanwhile.
//
// Since 2026-12-07 the file is played by an AVAudioPlayer, as afplay's kind of player
// does it. Until then by an AVAudioEngine (a player node into its main mixer), which
// on a USB output of six channels sounded heavier in the bass than the same file
// through afplay: the worse of the three, twice each, in a blind hearing, though what
// the engine itself put out, rendered offline, was the file sample for sample. The
// delay is the one the engine reported, read from the device itself.

import AVFoundation
import CoreAudio

let LEAD = 1.0      // seconds from now to the file's first sample

func property<T>(_ object: AudioObjectID, _ selector: AudioObjectPropertySelector, _ scope: AudioObjectPropertyScope, _ zero: T) -> T {
    var value = zero
    var size = UInt32(MemoryLayout<T>.size)
    var address = AudioObjectPropertyAddress(mSelector: selector, mScope: scope, mElement: kAudioObjectPropertyElementMain)
    withUnsafeMutablePointer(to: &value) { _ = AudioObjectGetPropertyData(object, &address, 0, nil, &size, $0) }
    return value
}

let system = AudioObjectID(kAudioObjectSystemObject)

func output() -> AudioDeviceID {
    return property(system, kAudioHardwarePropertyDefaultOutputDevice, kAudioObjectPropertyScopeGlobal, AudioDeviceID(0))
}

// From the output's buffer to the ear, as the device reports it: its own latency and its first stream's.
func delay(_ device: AudioDeviceID) -> Double {
    let rate = property(device, kAudioDevicePropertyNominalSampleRate, kAudioObjectPropertyScopeGlobal, Float64(0))
    var frames = property(device, kAudioDevicePropertyLatency, kAudioObjectPropertyScopeOutput, UInt32(0))
    var stream = AudioStreamID(0)
    var size = UInt32(MemoryLayout<AudioStreamID>.size)
    var address = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyStreams, mScope: kAudioObjectPropertyScopeOutput,
                                             mElement: kAudioObjectPropertyElementMain)
    // the first stream is all that is asked for; a device with more answers with an error and that one
    _ = AudioObjectGetPropertyData(device, &address, 0, nil, &size, &stream)
    if stream != 0 {
        frames += property(stream, kAudioStreamPropertyLatency, kAudioObjectPropertyScopeGlobal, UInt32(0))
    }
    return rate > 0 ? Double(frames) / rate : 0
}

final class End: NSObject, AVAudioPlayerDelegate {
    func audioPlayerDidFinishPlaying(_ player: AVAudioPlayer, successfully flag: Bool) { exit(flag ? 0 : 1) }
    func audioPlayerDecodeErrorDidOccur(_ player: AVAudioPlayer, error: Error?) { exit(1) }
}

guard CommandLine.arguments.count == 2,
      let player = try? AVAudioPlayer(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])) else {
    FileHandle.standardError.write("usage: player file.wav\n".data(using: .utf8)!)
    exit(2)
}
let end = End()
player.delegate = end
let device = output()
guard device != 0, player.prepareToPlay() else {
    FileHandle.standardError.write("player: no output to play on\n".data(using: .utf8)!)
    exit(2)
}

// the output goes away (headphones taken off): another becomes the default, or this one dies
var changed = AudioObjectPropertyAddress(mSelector: kAudioHardwarePropertyDefaultOutputDevice, mScope: kAudioObjectPropertyScopeGlobal,
                                         mElement: kAudioObjectPropertyElementMain)
AudioObjectAddPropertyListenerBlock(system, &changed, DispatchQueue.main) { _, _ in if output() != device { exit(1) } }
var alive = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyDeviceIsAlive, mScope: kAudioObjectPropertyScopeGlobal,
                                       mElement: kAudioObjectPropertyElementMain)
AudioObjectAddPropertyListenerBlock(device, &alive, DispatchQueue.main) { _, _ in exit(1) }

let start = player.deviceCurrentTime + LEAD
guard player.play(atTime: start) else {
    FileHandle.standardError.write("player: the output would not start\n".data(using: .utf8)!)
    exit(2)
}
let heard = start - player.deviceCurrentTime + delay(device)
print("heard \(Int(heard * 1e9))")
fflush(stdout)
RunLoop.main.run()
