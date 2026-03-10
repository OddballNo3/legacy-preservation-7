import argparse
import copy
import io
import json
import os


V1_TYPES = {"plugin", "library", "colortheme"}

V1_DOWN_CONVERT = {
    "fab": {"type": "plugin", "category": "fab"},
}


def load_json_file(file_name: str) -> dict:
    with io.open(file_name, encoding="utf-8") as f:
        return json.load(f)


def extract_version(version: dict) -> tuple:
    epoch = version.get("version_epoch", 0)
    version_parts = version["version"].split(".")
    major = version_parts[0]
    minor = version_parts[1] if len(version_parts) > 1 else 0
    patch = version_parts[2] if len(version_parts) > 2 else 0
    return (epoch, int(major), int(minor), int(patch))


def down_convert_v1(pkg):
    """Transform a v2 package into a v1-compatible representation.

    Returns the transformed package, or None if no down-conversion exists.
    """
    pkg_type = pkg.get("type")

    if pkg_type in V1_TYPES:
        return pkg

    if pkg_type in V1_DOWN_CONVERT:
        converted = copy.deepcopy(pkg)
        converted.update(V1_DOWN_CONVERT[pkg_type])
        return converted

    return None


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="KiCad repository packages.json builder")

    parser.add_argument("metadata", help="Metadata repo location")

    args = parser.parse_args()

    _, package_dirs, _ = next(os.walk(os.path.join(args.metadata, "packages")))

    packages: list = load_json_file("packages.json")["packages"]
    new_packages = {}

    for package in package_dirs:
        pkg_metadata = load_json_file(
            os.path.join(args.metadata, "packages", package, "metadata.json"))
        new_packages[pkg_metadata["identifier"]] = pkg_metadata

    # remove packages no longer in metadata repo
    packages = [p for p in packages if p["identifier"] in new_packages]

    # pull in updates
    for idx, pkg in enumerate(packages):
        id = pkg["identifier"]
        packages[idx] = new_packages[id]
        del new_packages[id]

    # append new packages to the end
    for pkg in new_packages.values():
        packages.append(pkg)

    for pkg in packages:
        pkg["versions"] = sorted(pkg["versions"], key=extract_version, reverse=True)

    # v2 output contains all packages
    with io.open("artifacts/packages.json", "w", encoding="utf-8") as f:
        json.dump({"packages": packages}, f, indent=4, sort_keys=True)
        print(file=f)

    # v1 output excludes packages that can't be down-converted
    v1_packages = []

    for pkg in packages:
        v1_pkg = down_convert_v1(pkg)

        if v1_pkg is not None:
            v1_packages.append(v1_pkg)

    with io.open("artifacts/packages-v1.json", "w", encoding="utf-8") as f:
        json.dump({"packages": v1_packages}, f, indent=4, sort_keys=True)
        print(file=f)
