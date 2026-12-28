import pytest

from scripts import build_folder_readmes as readmes


def _setup(tmp_path, monkeypatch, files):
    (tmp_path / "src" / "thing").mkdir(parents=True)
    for name, text in files.items():
        (tmp_path / "src" / "thing" / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(readmes, "ROOT", tmp_path)
    monkeypatch.setattr(readmes, "tracked_folders", lambda: {"src/thing": sorted(files)})
    return tmp_path / "src" / "thing" / "README.md"


def test_writes_from_the_docstring_then_reports_stale_after_a_change(tmp_path, monkeypatch):
    target = _setup(tmp_path, monkeypatch, {"__init__.py": '"""Title\n=====\nDoes a thing."""\n'})
    assert readmes.main([]) == 0
    text = target.read_text(encoding="utf-8")
    assert "Does a thing." in text and "=====" not in text
    assert readmes.main(["--check"]) == 0
    (target.parent / "__init__.py").write_text('"""Does another."""\n', encoding="utf-8")
    assert readmes.main(["--check"]) == 1


def test_never_overwrites_a_hand_written_readme(tmp_path, monkeypatch):
    target = _setup(tmp_path, monkeypatch, {"README.md": "mine\n"})
    assert readmes.main([]) == 0
    assert target.read_text(encoding="utf-8") == "mine\n"


def test_an_unreadable_readme_exits_non_zero(tmp_path, monkeypatch):
    target = _setup(tmp_path, monkeypatch, {"a.py": "x = 1\n"})
    target.mkdir()
    assert readmes.main([]) == 1


def test_a_failed_write_exits_non_zero(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, {"a.py": "x = 1\n"})

    def full_disk(_self, *_args, **_kwargs):
        raise OSError("no space left on device")

    monkeypatch.setattr(readmes.Path, "write_text", full_disk)
    assert readmes.main([]) == 1


def test_a_failed_git_call_exits_non_zero(monkeypatch):
    def broken():
        raise readmes.subprocess.CalledProcessError(128, "git")

    monkeypatch.setattr(readmes, "tracked_folders", broken)
    assert readmes.main([]) == 1


def test_every_written_purpose_names_a_tracked_folder():
    """An entry for a moved or deleted folder would silently describe nothing."""
    folders = readmes.tracked_folders()
    assert sorted(set(readmes.written_purposes(readmes.PURPOSES)) - set(folders)) == []


def test_a_malformed_purpose_register_is_rejected(tmp_path):
    register = tmp_path / "purposes.yaml"
    register.write_text("- not\n- a mapping\n", encoding="utf-8")
    with pytest.raises(ValueError):
        readmes.written_purposes(register)


def test_an_unreadable_purpose_register_is_named_in_the_error(tmp_path, monkeypatch, capsys):
    register = tmp_path / "purposes.yaml"
    register.write_text("a: [unclosed", encoding="utf-8")
    monkeypatch.setattr(readmes, "PURPOSES", register)
    assert readmes.main(["--check"]) == 1
    assert "purposes.yaml" in capsys.readouterr().err


def test_header_comments_describe_a_folder_only_when_every_file_has_one():
    facts = {
        "A.ts": readmes.FileFacts(summary="A — does one thing"),
        "B.ts": readmes.FileFacts(),
        "index.ts": readmes.FileFacts(),
    }
    assert readmes.from_headers(["A.ts", "index.ts"], facts) == "- A — does one thing"
    assert readmes.from_headers(["A.ts", "B.ts", "index.ts"], facts) == ""
    assert readmes.from_headers(["index.ts"], facts) == ""
