import os
import subprocess
import sys
import zipfile


def main():
    if len(sys.argv) < 3:
        print("Usage: verify_apk.py <build_tools_dir> <apk_path> [<apk_path> ...]")
        sys.exit(1)
    build_tools = sys.argv[1]
    aapt2 = os.path.join(build_tools, "aapt2")
    apksigner = os.path.join(build_tools, "apksigner")

    for apk in sys.argv[2:]:
        print(f"=== Verifying {apk} ===")
        badging = subprocess.check_output([aapt2, "dump", "badging", apk], text=True)
        assert "package: name='com.apple.android.music'" in badging, "Unexpected package name!"
        assert "application-label:'Karan Music'" in badging, "Unexpected application-label!"

        subprocess.check_call([apksigner, "verify", "--print-certs", apk])

        with zipfile.ZipFile(apk) as zf:
            dex_blob = b"".join(zf.read(n) for n in zf.namelist() if n.endswith(".dex"))
        assert b"300karan-spec/KaranMusic" in dex_blob, "300karan-spec/KaranMusic missing from DEX!"
        assert b"KaranMusic-" in dex_blob, "KaranMusic- prefix missing from DEX!"
        assert b"repos/kushagrasinghx/BitChord/releases" not in dex_blob, "Upstream kushagrasinghx release URL in DEX!"
        assert b"repos/TeamBitChord/BitChord/releases" not in dex_blob, "Upstream TeamBitChord release URL in DEX!"
        print(f"OK: {os.path.basename(apk)}")


if __name__ == "__main__":
    main()
