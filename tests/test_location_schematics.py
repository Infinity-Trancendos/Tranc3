from scripts import build_location_schematics as schematics
from src.entities.platform import PLATFORM_ENTITIES


def test_there_is_a_page_for_every_location_and_one_for_arcstream():
    pages = schematics.build()
    wanted = {f"{entity.pid}.md" for entity in PLATFORM_ENTITIES.values()}
    assert set(pages) == wanted | {"PID-AST.md", "README.md"}


def test_a_folder_loaded_by_name_still_counts_as_tested():
    sources = ['import_worker("made-up")', 'import_worker("made-up-more")']
    assert schematics.tests_naming("workers/made-up", sources) == 1
    assert schematics.tests_naming("workers/made", sources) == 0


def test_a_failed_write_exits_non_zero(tmp_path, monkeypatch, capsys):
    blocker = tmp_path / "file"
    blocker.write_text("not a folder", encoding="utf-8")
    monkeypatch.setattr(schematics, "OUT", blocker / "schematics")
    assert schematics.main([]) == 1
    assert "cannot build the schematics" in capsys.readouterr().err
