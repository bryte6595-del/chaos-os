#!/usr/bin/env python3
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path


ISO = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)


def screenshot(monitor: Path, destination: Path) -> None:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(5)
        client.connect(str(monitor))
        client.recv(4096)
        client.sendall(f"screendump {destination}\n".encode())
        response = b""
        while b"(qemu)" not in response:
            response += client.recv(4096)


def send_key(monitor: Path, keys: str) -> str:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(5)
        client.connect(str(monitor))
        client.recv(4096)
        client.sendall(f"sendkey {keys}\n".encode())
        response = b""
        while b"(qemu)" not in response:
            response += client.recv(4096)
    return response.decode(errors="replace").strip()


def test_firmware(
    name: str,
    firmware: tuple[Path, Path] | None,
) -> None:
    monitor = OUT / f"{name}.monitor"
    image = OUT / f"{name}.ppm"
    log = OUT / f"{name}.log"
    monitor.unlink(missing_ok=True)
    image.unlink(missing_ok=True)

    command = [
        "qemu-system-x86_64",
        "-machine", "accel=tcg",
        "-cpu", "max",
        "-m", "2048",
        "-smp", "2",
        "-vga", "std",
        "-cdrom", str(ISO),
        "-boot", "order=d",
        "-display", "none",
        "-monitor", f"unix:{monitor},server,nowait",
        "-no-reboot",
        "-no-shutdown",
    ]
    if firmware is not None:
        code, variables = firmware
        variable_store = OUT / f"{name}-vars.fd"
        shutil.copyfile(variables, variable_store)
        command.extend([
            "-drive", f"if=pflash,format=raw,unit=0,readonly=on,file={code}",
            "-drive", f"if=pflash,format=raw,unit=1,file={variable_store}",
        ])

    deadline = time.monotonic() + 300
    with log.open("wb") as logfile:
        process = subprocess.Popen(command, stdout=logfile, stderr=subprocess.STDOUT)
        try:
            text = ""
            booted = False
            next_enter = 0.0
            next_capture = 0.0
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"QEMU exited early ({process.returncode})")
                now = time.monotonic()
                if monitor.exists() and now >= next_capture:
                    try:
                        screenshot(monitor, image)
                        if image.exists() and image.stat().st_size > 10000:
                            result = subprocess.run(
                                ["tesseract", str(image), "stdout", "--psm", "6"],
                                check=True,
                                capture_output=True,
                                text=True,
                            )
                            text = result.stdout
                            if re.search(
                                r"boot menu|press enter to boot|enter\s*:\s*boot",
                                text,
                                re.I,
                            ) and now >= next_enter:
                                if firmware is None:
                                    hotkey_response = send_key(monitor, "l")
                                else:
                                    hotkey_response = ""
                                enter_response = send_key(monitor, "ret 500")
                                if "unknown" in hotkey_response.lower() or "unknown" in enter_response.lower():
                                    raise RuntimeError(
                                        f"{name}: QEMU rejected boot-menu key: "
                                        f"{hotkey_response!r} {enter_response!r}"
                                    )
                                booted = True
                                next_enter = now + 10
                                print(f"{name}: selected live entry with hotkey and Enter")
                            elif booted and re.search(r"applications|chaos home", text, re.I):
                                print(f"{name}: live desktop detected")
                                print(f"{name}: screenshot saved to {image}")
                                return
                    except (OSError, socket.error, subprocess.CalledProcessError):
                        pass
                    next_capture = now + 10
                time.sleep(2)
            raise RuntimeError(
                f"{name}: desktop not detected within 300 seconds; "
                f"boot entry selected={booted}; OCR was {text!r}"
            )
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


firmware_dir = Path("/usr/share/OVMF")
uefi_candidates = [
    (code, code.with_name(code.name.replace("CODE", "VARS", 1)))
    for code in sorted(firmware_dir.glob("OVMF_CODE*.fd"))
    if ".ms." not in code.name and ".secboot." not in code.name
]
uefi_candidates = [pair for pair in uefi_candidates if pair[1].is_file()]
if not uefi_candidates:
    raise SystemExit("A matching OVMF CODE/VARS firmware pair was not found")

test_firmware("bios", None)
test_firmware("uefi", uefi_candidates[0])
