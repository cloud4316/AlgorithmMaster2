"""Fixed, non-executing command template for the offline synthetic VM pilot.

This module only constructs strings; it never creates files, invokes a shell,
starts a VM, downloads software, or reads private experiment artifacts.
"""
import json

def offline_argv():
    return [
        "qemu-system-x86_64", "-no-user-config", "-nodefaults",
        "-machine", "pc,accel=tcg", "-cpu", "max", "-smp", "2", "-m", "2048",
        "-L", "qemu-portable/share", "-device", "VGA", "-display", "none",
        "-monitor", "none", "-parallel", "none", "-no-reboot",
        "-serial", "file:console.log", "-serial", "file:evidence.log",
        "-kernel", "kernel", "-initrd", "initrd",
        "-append", "root=PARTUUID=VERIFIED_GUEST_ROOT_UUID ro rootwait console=ttyS0,115200n8 systemd.mask=am-pilot.service",
        "-drive", "file=WORKLOAD_NEW.qcow2,if=virtio,format=qcow2,cache=writeback",
        "-drive", "file=seed.iso,media=cdrom,format=raw,readonly=on",
        "-nic", "none",
    ]

def main():
    print(json.dumps({"disclaimer": "Template only. Not a runnable command or security certification.",
                      "argv": offline_argv(), "wall_budget_seconds": 240,
                      "overlay_budget_bytes": 3700000000,
                      "log_budget_bytes_each": 8000000}, indent=2))

if __name__ == "__main__":
    main()
