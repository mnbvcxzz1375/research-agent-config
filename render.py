"""Render path-dependent entries to a new directory next to this script."""
import argparse
import sys
from pathlib import Path, PurePosixPath, PureWindowsPath

ROOT = Path(__file__).resolve().parent
BOTS = ("neon", "astra", "astra-persistent", "carbon", "sol", "terra", "qwen", "deepseek")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mac-volume", required=True, type=PurePosixPath)
    parser.add_argument("--windows-vault", required=True, type=PureWindowsPath)
    args = parser.parse_args()
    mac, win = args.mac_volume, args.windows_vault
    if mac.parent != PurePosixPath("/Volumes") or mac.name in ("", ".", ".."):
        parser.error("Expected a single external volume under /Volumes")
    if not win.is_absolute() or len(win.drive) != 2 or ".." in win.parts or win.name != "llm-wiki-lab":
        parser.error("Expected an absolute Windows drive path ending in llm-wiki-lab")
    if any(c in str(mac) + str(win) for c in "\n\r\t`{}"):
        parser.error("Unsafe path characters")
    if sys.platform == "darwin":
        mac = Path(mac)
    if sys.platform == "darwin" and (mac.is_symlink() or not mac.is_mount() or
                                     not ROOT.is_relative_to(mac) or ROOT.stat().st_dev != mac.stat().st_dev):
        parser.error("Keep this checkout on the mounted external volume")
    files = ["codex/macos/AGENTS.md", "codex/windows/AGENTS.md", "orca/Research-Team/AGENTS.md"]
    files += [f"orca/bots/{name}/SOUL.md" for name in BOTS]
    rendered = {}
    for name in files:
        path = ROOT / name
        if path.resolve(strict=True) != path:
            parser.error(f"Linked template refused: {name}")
        body = path.read_text(encoding="utf-8")
        body = body.replace("{{MAC_VOLUME}}", str(mac)).replace("{{WINDOWS_VAULT}}", str(win))
        if "{{" in body or "}}" in body:
            parser.error(f"Unresolved placeholder: {name}")
        rendered[name] = body
    out = ROOT / "rendered"
    if out.exists() or out.is_symlink():
        parser.error("rendered already exists. Review or move it before rendering again.")
    out.mkdir(mode=0o700)
    for name, body in rendered.items():
        dest = out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("x", encoding="utf-8", newline="\n") as f:
            f.write(body)
    print(f"Rendered {len(files)} entries in rendered/. No live configuration changed.")


if __name__ == "__main__":
    main()
