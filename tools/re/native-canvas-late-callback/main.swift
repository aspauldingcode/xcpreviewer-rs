import Foundation
import Darwin
@main struct NativeIngressDebuggerMain {
    static func main() {
        alarm(12)
        require(CommandLine.arguments.count==2,"declared profile")
        let profile=CommandLine.arguments[1]
        let bindings=qualifyServices(profile=="bad-uuid")
        require(profile=="ingress","declared ingress profile")
        let transport=OwnedNativeTransport(bindings)
        transport.send(["ownedKick":Int32(1)])
        let peer=owned_frame_peer_read()!
        require(!(peer["timed_out"] as! NSNumber).boolValue && (peer["dictionaries"] as! Int)==1,"owned bootstrap dictionary receipt")
        require(owned_debug_connect()==1,"owned accepted endpoint")
        owned_debug_ready()
        owned_debug_mark(1)
        require(owned_debug_send()==1 && owned_debug_wait(1)==1,"observed private dictionary entry")
        owned_debug_barrier()
        emit(["event":"dictionary-callback-queue-barrier"])
        owned_debug_mark(2)
        require(owned_debug_cancel_peer()==1 && owned_debug_wait(2)==1,"observed private error entry")
        owned_debug_barrier()
        emit(["event":"error-callback-queue-barrier"])
        owned_debug_mark(3)
        transport.close()
        require(transport.weak.object == nil,"owner zero before direct late callback")
        owned_debug_mark(4)
        require(owned_debug_direct_late()==1,"actual captured Block invoked then released once")
        require(transport.weak.object == nil,"late callback did not revive owner")
        emit(["event":"direct-late-returned","native_object_weak_zero":true,"original_block_copy_calls":1,"original_block_release_calls":1])
        alarm(0)
        emit(["event":"completed","native_receiver_stays_nil":true,"native_receiver_delivery_verified":false,"swiftui_rendering_verified":false])
    }
}
