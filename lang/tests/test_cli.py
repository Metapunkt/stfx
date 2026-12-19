"""Tests for the stfx CLI (stfx_lang.cli)."""

import json
import subprocess
import sys

from stfx_lang.cli import main
from test_parser import V1_ADIRE_D3


def test_cli_check_run_log_verify(tmp_path, capsys):
    script_path = tmp_path / "v1_adire_d3.stfx"
    log_path = tmp_path / "v1_adire_d3.stfxl"
    script_path.write_text(V1_ADIRE_D3, encoding="utf-8")

    # 1. check
    rc = main(["check", str(script_path)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "OK:" in out

    # 2. run with --log and --by-name
    rc = main(["run", str(script_path), "--log", str(log_path), "--by-name", "Ayodele Arigbabu"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "C1:" in out
    assert "row=177" in out
    assert "twins of C1" in out
    assert log_path.exists()

    # 3. verify-log with --script
    rc = main(["verify-log", str(log_path), "--script", str(script_path)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "OK:" in out

    # 4. run with --json
    rc = main(["run", str(script_path), "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["closures"]["C1"]["row_index"] == 177
    assert payload["summary"]["fields"][0]["shape"] == [256, 256]
    assert len(payload["twins"]["C1"]["twin_addresses"]) == 4


def test_cli_error_exit_codes(tmp_path, capsys):
    # Invalid script (excluded closure)
    bad_script = tmp_path / "bad.stfx"
    bad_script.write_text(
        """\
stfx 0.1
use lexicon ifa_odu@1
seed V1 : grid<bit>[4,4] = family primary of ifa_odu
field F = expand V1 by xnor_kron@1 depth 1
exclude X1 "no flat rows" : rows of F where constant
close C1 : row F[Ogbe, Oyeku]
""",
        encoding="utf-8",
    )
    assert main(["check", str(bad_script)]) == 1
    assert "X1" in capsys.readouterr().err

    assert main(["run", str(bad_script)]) == 1
    assert "X1" in capsys.readouterr().err

    # Tampered log fails verify-log
    good_script = tmp_path / "good.stfx"
    good_script.write_text(V1_ADIRE_D3, encoding="utf-8")
    log_path = tmp_path / "tampered.stfxl"
    assert main(["run", str(good_script), "--log", str(log_path)]) == 0
    capsys.readouterr()

    tampered = log_path.read_text(encoding="utf-8").replace("Iwori", "Odi", 1)
    log_path.write_text(tampered, encoding="utf-8")
    assert main(["verify-log", str(log_path), "--script", str(good_script)]) == 1
    assert "mismatch" in capsys.readouterr().err.lower()

    # Missing file
    assert main(["check", str(tmp_path / "missing.stfx")]) == 1
    capsys.readouterr()


def test_python_m_stfx_lang_help():
    proc = subprocess.run(
        [sys.executable, "-m", "stfx_lang", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "check" in proc.stdout
    assert "run" in proc.stdout
    assert "verify-log" in proc.stdout
