"""Open a new Blender window, build a model, and leave the saved scene open."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def find_blender():
    executable = shutil.which("blender")
    if executable:
        return executable
    if os.name == "nt":
        root = Path(os.environ["ProgramFiles"]) / "Blender Foundation"
        candidates = list(root.glob("Blender */blender.exe"))
        def version(path):
            return tuple(int(n) for n in path.parent.name.split()[-1].split(".") if n.isdigit())
        if candidates:
            return str(max(candidates, key=version))
    mac_app = Path("/Applications/Blender.app/Contents/MacOS/Blender")
    if mac_app.is_file():
        return str(mac_app)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--input", type=Path, help="Existing .blend to edit in the new window")
    parser.add_argument("--blender", help="Blender executable")
    parser.add_argument("--asset", type=Path, action="append", default=[], help="glTF/GLB to import before build()")
    args = parser.parse_args()
    blender = args.blender or find_blender()
    if not blender:
        parser.error("Blender was not found. Supply --blender with the executable path.")
    output = args.output.resolve()
    if output.suffix.lower() != ".blend" or output.exists():
        parser.error("--output must be a new .blend file")
    if not args.model.is_file():
        parser.error("Model script does not exist")
    command = [blender, "--factory-startup", "--disable-autoexec"]
    if args.input:
        if not args.input.is_file() or args.input.suffix.lower() != ".blend":
            parser.error("--input must be an existing .blend file")
        command.append(str(args.input.resolve()))
    builder = Path(__file__).resolve().with_name("build_blend.py")
    command.extend(["--python-exit-code", "1", "--python", str(builder), "--",
                    "--model", str(args.model.resolve()), "--output", str(output)])
    for path in args.asset:
        if not path.is_file() or path.suffix.lower() not in (".glb", ".gltf"):
            parser.error(f"Expected a glTF or GLB model: {path}")
        command.extend(["--asset", str(path.resolve())])
    with tempfile.NamedTemporaryFile(prefix="blender-model-", suffix=".log", delete=False) as log:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
    print(f"Blender PID {process.pid}\nBuild log: {log.name}\nRequested output: {output}")


if __name__ == "__main__":
    main()
