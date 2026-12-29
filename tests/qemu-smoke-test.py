#!/usr/bin/env python3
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


def monitor_command(monitor: Path, command: str) -> str:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(10)
        client.connect(str(monitor))
        response = b""
        while b"(qemu)" not in response:
            chunk = client.recv(4096)
            if not chunk:
                raise RuntimeError("QEMU monitor closed before its prompt")
            response += chunk
        client.sendall(f"{command}\n".encode())
        response = b""
        while b"(qemu)" not in response:
            chunk = client.recv(4096)
            if not chunk:
                break
            response += chunk
    return response.decode(errors="replace").strip()


def screenshot(monitor: Path, destination: Path) -> None:
    response = monitor_command(monitor, f"screendump {destination}")
    if not destination.is_file() or destination.stat().st_size < 10000:
        raise RuntimeError(
            f"QEMU did not create a usable screenshot: {destination}; "
            f"monitor response={response!r}"
        )


def send_key(monitor: Path, keys: str) -> str:
    return monitor_command(monitor, f"sendkey {keys}")


def read_screen(image: Path) -> str:
    primary = subprocess.run(
        ["tesseract", str(image), "stdout", "--psm", "6"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if re.search(r"applications|chaos\s+home|file\s+manager|terminal", primary, re.I):
        return primary

    # Firmware paths can produce different framebuffer layouts. Try
    # multiple Tesseract segmentation modes before declaring a boot failure.
    alternate = []
    for mode in ("3", "11", "12"):
        result = subprocess.run(
            ["tesseract", str(image), "stdout", "--psm", mode],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        if result:
            alternate.append(result)
        if re.search(
            r"applications|chaos\\s+home|file\\s+manager|terminal",
            result,
            re.I,
        ):
            break
    return "\n".join(dict.fromkeys(part for part in (primary, *alternate) if part))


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

    deadline = time.monotonic() + 600
    with log.open("wb") as logfile:
        process = subprocess.Popen(command, stdout=logfile, stderr=subprocess.STDOUT)
        try:
            screen_text = ""
            boot_entry_selected = False
            selected_at = None
            next_capture = 0.0

            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError(f"QEMU exited early ({process.returncode})")

                now = time.monotonic()
                if monitor.exists() and now >= next_capture:
                    try:
                        screenshot(monitor, image)
                        screen_text = read_screen(image)
                        print(
                            f"{name}: screen captured ({image.stat().st_size} bytes); "
                            f"OCR={screen_text[:500]!r}"
                        )

                        if re.search(
                            r"boot menu|press enter to boot|enter\s*:\s*boot",
                            screen_text,
                            re.I,
                        ) and not boot_entry_selected:
                            if firmware is None:
                                hotkey_response = send_key(monitor, "l")
                                if "unknown" in hotkey_response.lower():
                                    raise RuntimeError(
                                        f"{name}: QEMU rejected live-entry hotkey: "
                                        f"{hotkey_response!r}"
                                    )
                            enter_response = send_key(monitor, "ret")
                            if "unknown" in enter_response.lower():
                                raise RuntimeError(
                                    f"{name}: QEMU rejected Enter key: {enter_response!r}"
                                )
                            boot_entry_selected = True
                            selected_at = now
                            print(f"{name}: sent boot selection keys once; waiting for Linux")

                        if re.search(
                            r"applications|chaos\s+home|file\s+manager|terminal",
                            screen_text,
                            re.I,
                        ):
                            print(f"{name}: live desktop detected")
                            print(f"{name}: screenshot saved to {image}")
                            return

                        if (
                            boot_entry_selected
                            and selected_at is not None
                            and now - selected_at > 60
                            and re.search(
                                r"boot menu|press enter to boot|enter\s*:\s*boot",
                                screen_text,
                                re.I,
                            )
                        ):
                            print(
                                f"{name}: boot menu is still visible 60 seconds "
                                "after the selection; not sending repeated keys"
                            )
                    except (OSError, socket.error, subprocess.CalledProcessError) as exc:
                        print(f"{name}: screen capture/OCR error: {exc}")

                    next_capture = now + 10
                time.sleep(2)

            raise RuntimeError(
                f"{name}: live desktop not detected within 600 seconds; "
                f"boot entry selected={boot_entry_selected}; "
                f"last OCR={screen_text!r}; last screenshot={image}"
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
