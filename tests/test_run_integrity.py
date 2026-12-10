from robotics.rmit.run_integrity import verify_checksum_sidecar, write_checksum_sidecar


def test_checksum_sidecar_detects_changes_and_missing_entries(tmp_path):
    data = tmp_path / "data" / "telemetry.csv"
    data.parent.mkdir()
    data.write_text("t,value\n0,1\n", encoding="utf-8")

    write_checksum_sidecar(tmp_path)
    assert verify_checksum_sidecar(tmp_path) == (True, [])

    data.write_text("t,value\n0,2\n", encoding="utf-8")
    valid, errors = verify_checksum_sidecar(tmp_path)
    assert not valid
    assert errors == ["Checksum mismatch: data/telemetry.csv"]
